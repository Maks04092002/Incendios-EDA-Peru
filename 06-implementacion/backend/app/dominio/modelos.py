"""Reglas puras del dominio: sin dependencias de FastAPI, SQL ni mensajería."""
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json
import math

DETECTADO = 'PuntoCalorDetectado'
EVALUADO = 'EvaluacionRiesgoCalculada'
ALERTA = 'AlertaGenerada'
AVISO = 'Evaluación experimental; un punto de calor no confirma un incendio.'
AVISO_TERMICO = 'Foco de calor reportado por SERFOR. Verifica la ubicación con la autoridad competente.'


def identidad(*partes):
    return sha256(json.dumps(partes, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def ahora():
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class Observacion:
    id: str
    latitud: float
    longitud: float
    fecha: str
    fuente: str
    producto: str
    confianza: str | None
    brillo: float | None
    frp: float | None
    original: dict

    @classmethod
    def normalizar(cls, fila, fuente, producto):
        if not fuente or not producto:
            raise ValueError('Fuente y producto obligatorios')
        lat, lon = float(fila['latitude']), float(fila['longitude'])
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError('Coordenadas fuera de rango')
        # FIRMS expresa acq_date y acq_time en UTC, con hora HHMM.
        hora = str(fila['acq_time']).strip()
        if not hora.isdigit() or len(hora) > 4:
            raise ValueError('Hora de adquisición inválida')
        fecha = datetime.strptime(f"{fila['acq_date']} {hora.zfill(4)}", '%Y-%m-%d %H%M').replace(tzinfo=timezone.utc).isoformat()
        def numero(campo):
            raw = fila.get(campo)
            if raw is None or raw == '': return None
            n = float(raw)
            if not math.isfinite(n) or n < 0: raise ValueError(f'{campo} inválido')
            return n
        confianza = fila.get('confidence')
        partes = [fuente, producto, fila.get('satellite'), fila.get('instrument'), fecha, lat, lon]
        if fuente == 'SERFOR':
            # OBJECTID puede cambiar al actualizar la capa; la hora publicada
            # distingue sobrevuelos del mismo sensor sobre las mismas coordenadas.
            partes.append(fila.get('hora_fuente'))
        return cls(identidad(*partes), lat, lon, fecha, fuente, producto, str(confianza) if confianza not in (None, '') else None, numero('bright_ti4'), numero('frp'), dict(fila))

    def datos(self):
        return asdict(self)


@dataclass(frozen=True)
class Evento:
    id: str
    tipo: str
    version: int
    correlacion_id: str
    ocurrido_en: str
    datos: dict

    @classmethod
    def crear(cls, tipo, correlacion, datos):
        return cls(identidad(tipo, datos['id']), tipo, 1, correlacion, ahora(), datos)

    @classmethod
    def desde_dict(cls, raw):
        e = cls(**raw)
        if e.tipo not in (DETECTADO, EVALUADO, ALERTA) or type(e.version) is not int or e.version != 1:
            raise ValueError('Tipo o versión de evento no admitidos')
        if not isinstance(e.datos, dict) or not isinstance(e.datos.get('id'), str):
            raise ValueError('Identidad del evento ausente')
        if e.id != identidad(e.tipo, e.datos['id']):
            raise ValueError('Identidad de evento inconsistente')
        if e.correlacion_id != (e.datos['id'] if e.tipo == DETECTADO else e.datos.get('punto_id')):
            raise ValueError('Correlación inconsistente')
        if datetime.fromisoformat(e.ocurrido_en).tzinfo is None:
            raise ValueError('El instante del evento requiere zona horaria')
        p = e.datos
        comunes = {'id', 'latitud', 'longitud', 'fecha'}
        adicionales = {DETECTADO: {'fuente','producto','confianza','brillo','frp','original'}, EVALUADO: {'punto_id','version_regla','estado','nivel','solicitar_alerta','contexto','advertencia'}, ALERTA: {'punto_id','evaluacion_id','nivel','advertencia','estado','canal'}}
        if not (comunes | adicionales[e.tipo]).issubset(p): raise ValueError('Payload incompleto')
        if type(p['latitud']) not in (float,int) or type(p['longitud']) not in (float,int) or not (-90 <= p['latitud'] <= 90 and -180 <= p['longitud'] <= 180): raise ValueError('Coordenadas inválidas')
        if datetime.fromisoformat(p['fecha']).tzinfo is None: raise ValueError('Fecha sin zona horaria')
        if e.tipo == DETECTADO and (not p['fuente'] or not p['producto'] or not isinstance(p['original'],dict)): raise ValueError('Fuente inválida')
        if e.tipo == EVALUADO and (p['estado'] not in ('EXPERIMENTAL','NO_EVALUADO') or p['nivel'] not in (None,'BAJO','MEDIO','ALTO') or type(p['solicitar_alerta']) is not bool): raise ValueError('Evaluación inválida')
        if e.tipo == ALERTA and (p['canal'], p['nivel'], p['estado']) not in (
            ('SIMULADO', 'ALTO', 'PENDIENTE'), ('PANEL', 'REVISAR', 'PUBLICADA')
        ):
            raise ValueError('Canal, prioridad o estado de alerta inválido')
        return e
