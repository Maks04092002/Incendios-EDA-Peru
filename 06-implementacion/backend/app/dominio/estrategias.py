from typing import Protocol
from .modelos import AVISO, identidad

class IEstrategiaEvaluacionRiesgo(Protocol):
    def evaluar(self, punto: dict, alertas_demo: bool) -> dict: ...

class EstrategiaExperimental:
    """Regla de ensayo: sólo datos sintéticos; no es un umbral científico."""
    version = 'demo-1'
    def evaluar(self, punto, alertas_demo):
        es_demo = punto['fuente'] == 'FIXTURE_DEMO'
        confianza = punto.get('confianza')
        aplicable = es_demo and confianza in ('l', 'n', 'h')
        nivel = {'l':'BAJO', 'n':'MEDIO', 'h':'ALTO'}.get(confianza) if aplicable else None
        return {'id': identidad(punto['id'], self.version, bool(alertas_demo)), 'punto_id': punto['id'], 'version_regla': self.version, 'estado': 'EXPERIMENTAL' if aplicable else 'NO_EVALUADO', 'nivel': nivel, 'solicitar_alerta': bool(aplicable and nivel == 'ALTO' and alertas_demo), 'contexto': {'disponible': False, 'motivo': 'Capas territoriales aún no integradas'}, 'advertencia': AVISO, 'latitud': punto['latitud'], 'longitud': punto['longitud'], 'fecha': punto['fecha']}
