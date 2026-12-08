"""SMTP para solicitudes de prueba. Aceptación SMTP y recepción son estados distintos."""
from dataclasses import dataclass, field
from email import policy
from email.message import EmailMessage
import os
import re
import smtplib
import ssl

from app.dominio.modelos import AVISO

DIRECCION = re.compile(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,63}")


def direccion(valor):
    valor = valor.strip()
    if not DIRECCION.fullmatch(valor) or len(valor) > 254:
        raise ValueError('Dirección SMTP inválida')
    local, dominio = valor.rsplit('@', 1)
    return local + '@' + dominio.lower()


@dataclass(frozen=True)
class ConfigCorreo:
    host: str
    puerto: int
    modo: str
    remitente: str
    destinos: tuple[str, ...]
    usuario: str | None = None
    password: str | None = field(default=None, repr=False)

    @classmethod
    def desde_entorno(cls):
        modo = os.getenv('CORREO_MODO', 'desactivado')
        if modo == 'desactivado':
            return None
        if modo not in ('captura_local', 'starttls_prueba'):
            raise ValueError('Modo de correo desconocido')
        host = os.getenv('CORREO_HOST', '').strip()
        puerto = int(os.getenv('CORREO_PUERTO', '587'))
        if not host or not 1 <= puerto <= 65535:
            raise ValueError('Configura el host y puerto SMTP')
        destinos = tuple(dict.fromkeys(direccion(item) for item in os.getenv('CORREO_DESTINOS', '').split(',')))
        if not 1 <= len(destinos) <= 5:
            raise ValueError('Configura de uno a cinco destinatarios de prueba autorizados')
        remitente = direccion(os.getenv('CORREO_REMITENTE', ''))
        if modo == 'captura_local':
            if host != '127.0.0.1' or not all(x.endswith('.test') for x in (*destinos, remitente)):
                raise ValueError('Captura SMTP solo admite loopback y direcciones .test')
            return cls(host, puerto, modo, remitente, destinos)
        usuario, password = os.getenv('CORREO_USUARIO'), os.getenv('CORREO_PASSWORD')
        if os.getenv('CORREO_PRUEBA_AUTORIZADA') != '1' or not usuario or not password:
            raise ValueError('StartTLS exige autorización explícita y credenciales privadas')
        return cls(host, puerto, modo, remitente, destinos, usuario, password)


@dataclass(frozen=True)
class ResultadoSMTP:
    estado: str
    codigo: str


def respuesta(codigo, en_data=False):
    if en_data and codigo == 250:
        return ResultadoSMTP('ACEPTADO_PROVEEDOR', str(codigo))
    if 400 <= codigo < 500:
        return ResultadoSMTP('REINTENTAR', str(codigo))
    if 500 <= codigo < 600:
        return ResultadoSMTP('FALLIDO', str(codigo))
    return ResultadoSMTP('INCIERTO', str(codigo))


class TransporteSMTP:
    def __init__(self, config):
        self.config = config

    def enviar(self, alerta, destino, clave):
        if destino not in self.config.destinos:
            return ResultadoSMTP('FALLIDO', 'DESTINO_NO_AUTORIZADO')
        origen = self.config.remitente
        mensaje = EmailMessage(policy=policy.SMTP)
        mensaje['Subject'] = '[PRUEBA] Incendios EDA Perú · aviso experimental'
        mensaje['From'], mensaje['To'] = origen, destino
        mensaje['Message-ID'] = f'<rc4-{clave}@{origen.rsplit("@",1)[1]}>'
        mensaje.set_content(
            f"Prueba autorizada. Observación sintética.\n"
            f"Fecha (UTC): {alerta['fecha']}\n"
            f"Coordenadas (latitud, longitud): {alerta['latitud']}, {alerta['longitud']}\n"
            f"Nivel experimental: {alerta['nivel']}\n"
            f"Alerta: {alerta['id']}\nObservación: {alerta['punto_id']}\nEvaluación: {alerta['evaluacion_id']}\n"
            f"{AVISO}\n"
        )
        payload = mensaje.as_bytes()
        smtp = None
        en_data = False
        try:
            smtp = smtplib.SMTP(self.config.host, self.config.puerto, timeout=5)
            smtp.ehlo_or_helo_if_needed()
            if self.config.modo == 'starttls_prueba':
                smtp.starttls(context=ssl.create_default_context())
                smtp.ehlo()
                smtp.login(self.config.usuario, self.config.password)
            codigo, _ = smtp.mail(origen)
            if codigo != 250:
                return respuesta(codigo)
            codigo, _ = smtp.rcpt(destino)
            if codigo not in (250, 251):
                return respuesta(codigo)
            en_data = True
            codigo, _ = smtp.data(payload)
            return respuesta(codigo, en_data=True)
        except smtplib.SMTPResponseException as error:
            return respuesta(error.smtp_code)
        except (ssl.SSLError, smtplib.SMTPNotSupportedError):
            return ResultadoSMTP('INCIERTO' if en_data else 'FALLIDO', 'SEGURIDAD_SMTP')
        except OSError:
            if en_data:
                return ResultadoSMTP('INCIERTO', 'RESPUESTA_DATA_NO_CONFIRMADA')
            return ResultadoSMTP('REINTENTAR', 'CONEXION_SMTP')
        finally:
            if smtp is not None:
                smtp.close()
