import concurrent.futures
import pytest

from app.tests.test_sistema import sistema_pg
from app.adaptadores.fuentes import FixtureSatelitalAdapter
from app.dominio.modelos import ALERTA, DETECTADO, EVALUADO, Evento, Observacion
from app.infraestructura.outbox import DecisionOutbox


def entrada_alta():
    fila = FixtureSatelitalAdapter().obtener(1)[0]
    obs = Observacion.normalizar(fila, 'FIXTURE_DEMO', 'VIIRS_DEMO')
    return Evento.crear(DETECTADO, obs.id, obs.datos())


def test_reintento_alerta_usa_decision_original(sistema_pg):
    s = sistema_pg
    entrada = entrada_alta()
    s.repo.actualizar_config('prueba', True)
    enviados = []

    class Publicador:
        def publicar(self, evento):
            if evento.tipo == ALERTA and not hasattr(self, 'cambio'):
                self.cambio = True
                s.repo.actualizar_config('prueba', False)
                raise RuntimeError('interrupción entre evaluación y alerta')
            enviados.append(evento)

    out = DecisionOutbox(s.repo, s.outbox.evaluador, Publicador())
    original = out.aceptar(entrada)
    assert out.publicar_uno() and out.publicar_uno()
    assert out.aceptar(entrada) == original
    with s.repo.conexion() as db:
        assert db.execute('SELECT count(*) AS n FROM decisiones_eda').fetchone()['n'] == 1
        db.execute('UPDATE outbox_eda SET disponible_en=clock_timestamp() WHERE publicado_en IS NULL')
    assert out.publicar_uno()
    assert [e.tipo for e in enviados] == [EVALUADO, ALERTA]
    assert enviados[1].datos['evaluacion_id'] == original
    with s.repo.conexion() as db:
        decision = db.execute('SELECT configuracion,resultado FROM decisiones_eda').fetchone()
        assert decision['configuracion']['alertas_demo'] is True
        assert decision['resultado']['solicitar_alerta'] is True
        assert db.execute('SELECT max(intentos) AS n FROM outbox_eda').fetchone()['n'] == 2


def test_reevaluacion_explicita_y_concurrencia(sistema_pg):
    s = sistema_pg
    entrada = entrada_alta()
    s.repo.guardar_evento(entrada)
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        ids = list(executor.map(s.outbox.aceptar, (entrada, entrada)))
    assert ids[0] == ids[1]
    s.repo.actualizar_config('prueba', True)
    intencional = s.outbox.reevaluar(entrada.correlacion_id, 'revision-1', 'prueba', 'Revisión deliberada')
    assert intencional != ids[0]
    assert s.outbox.reevaluar(entrada.correlacion_id, 'revision-1', 'prueba', 'Revisión deliberada') == intencional
    with pytest.raises(ValueError):
        s.outbox.reevaluar(entrada.correlacion_id, 'automatica', 'prueba', 'Revisión deliberada')
    with s.repo.conexion() as db:
        assert db.execute('SELECT count(*) AS n FROM decisiones_eda').fetchone()['n'] == 2


def test_replay_historico_conserva_proyeccion(sistema_pg):
    s = sistema_pg
    entrada = entrada_alta()
    legado = s.outbox.evaluador.eventos(entrada, True)[0]
    s.repo.guardar_evento(legado)
    assert s.outbox.aceptar(entrada) is None
    with s.repo.conexion() as db:
        assert db.execute('SELECT referencias_historicas FROM decisiones_eda').fetchone()['referencias_historicas'] == [legado.datos['id']]
        assert db.execute('SELECT count(*) AS n FROM outbox_eda').fetchone()['n'] == 0
    assert s.outbox.reconciliar()['historicas_por_revisar'] == 1




def test_reconciliar_cola_sql_reaplica_proyeccion(sistema_pg):
    s = sistema_pg
    event = entrada_alta()
    s.outbox.aceptar(event)
    with s.repo.conexion() as db:
        e = db.execute(
            "UPDATE outbox_eda SET publicado_en=clock_timestamp()-interval '1 minute' RETURNING evento_id"
        ).fetchone()
        db.execute("UPDATE entregas SET estado='FALLIDO' WHERE evento_id=%s", (e['evento_id'],))
    informe = s.outbox.reconciliar(republish=True, evento_id=e['evento_id'])
    assert len(informe['proyecciones_pendientes']) == 1
    assert s.broker.procesar_uno(s.handlers)
    assert len(s.repo.consultar(EVALUADO, {})) == 1
    with s.repo.conexion() as db:
        assert db.execute('SELECT publicado_en IS NOT NULL AS recuperado FROM outbox_eda').fetchone()['recuperado']
