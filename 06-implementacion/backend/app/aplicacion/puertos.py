"""Interfaces pequeñas; los casos de uso dependen de contratos, no de adaptadores."""
from dataclasses import dataclass
from typing import Protocol, Iterable
from app.dominio.modelos import Evento

@dataclass(frozen=True)
class FilaRechazada:
    motivo: str

class IFuenteSatelital(Protocol):
    fuente: str
    producto: str
    def obtener(self, dias: int) -> Iterable[dict | FilaRechazada]: ...

class IEventPublisher(Protocol):
    def publicar(self, evento: Evento) -> None: ...

class IPuntoCalorRepository(Protocol):
    def guardar_evento(self, evento: Evento) -> None: ...

class IPuntoCalorConsulta(Protocol):
    def consultar(self, tipo: str, filtros: dict, limite: int, offset: int) -> list[dict]: ...
    def obtener(self, tipo: str, id: str) -> dict | None: ...

class IContextoTerritorial(Protocol):
    def consultar(self, latitud: float, longitud: float) -> dict: ...

class INotificador(Protocol):
    def notificar(self, alerta: dict) -> str | None: ...

class IConfiguracion(Protocol):
    def configuracion(self) -> dict: ...

class UsuarioExistente(Exception):
    """Conflicto de identidad de usuario, independiente del motor de datos."""
