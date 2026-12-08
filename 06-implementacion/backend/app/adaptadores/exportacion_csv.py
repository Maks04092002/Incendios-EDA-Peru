"""Normalización de focos para la descarga CSV legible en Excel."""

import csv
import io
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


try:
    PERU = ZoneInfo('America/Lima')
except ZoneInfoNotFoundError:
    # Los focos operacionales son actuales; Lima utiliza UTC-5.
    PERU = timezone(timedelta(hours=-5), name='America/Lima')
CINCO = Decimal('0.00001')
CUATRO = Decimal('0.0001')
CAMPOS = ('id', 'latitud', 'longitud', 'fecha_local', 'hora_local',
          'fuente', 'producto', 'confianza', 'brillo', 'frp')
CONFIANZA = {'l': 'Baja', 'n': 'Nominal', 'h': 'Alta'}


def _coordenada(valor):
    try:
        numero = Decimal(str(valor))
        if not numero.is_finite():
            raise ValueError('Coordenada no finita')
        return numero.quantize(CINCO, rounding=ROUND_HALF_UP)
    except (InvalidOperation, TypeError) as exc:
        raise ValueError(f'Coordenada inválida: {valor!r}') from exc


def _fecha(valor):
    fecha = datetime.fromisoformat(str(valor).replace('Z', '+00:00'))
    if fecha.tzinfo is None:
        raise ValueError('La fecha del foco debe incluir zona horaria')
    return fecha.astimezone(PERU)


def _texto_seguro(valor):
    """Evita que datos externos se ejecuten como fórmulas al abrir el CSV."""
    texto = '' if valor is None else str(valor)
    if texto.startswith(('\t', '\r', '\n')) or texto.lstrip().startswith(('=', '+', '-', '@')):
        return "'" + texto
    return texto


def _metrica(valor):
    if valor is None or str(valor).strip() == '':
        return 'N/A'
    try:
        return str(valor) if Decimal(str(valor)).is_finite() else 'N/A'
    except InvalidOperation:
        return 'N/A'


def limpiar_focos(filas):
    """Normaliza y ordena; elimina SERFOR si NASA informa el mismo lugar y día."""
    if isinstance(filas, bytes):
        filas = filas.decode('utf-8-sig')
    if isinstance(filas, str):
        filas = csv.DictReader(io.StringIO(filas.lstrip('\ufeff')))
    normalizadas = []
    for fila in filas:
        lat = _coordenada(fila['latitud'])
        lon = _coordenada(fila['longitud'])
        fecha = _fecha(fila['fecha'])
        fuente = str(fila.get('fuente') or '')
        confianza = str(fila.get('confianza') or '').strip()
        sin_hora = (fuente == 'SERFOR' and fecha.time().isoformat() == '00:00:00'
                    and fecha.astimezone(timezone.utc).time().isoformat() == '05:00:00')
        salida = {
            'id': _texto_seguro(fila.get('id')),
            'latitud': f'{lat:.5f}',
            'longitud': f'{lon:.5f}',
            'fecha_local': fecha.strftime('%Y-%m-%d'),
            'hora_local': 'No especificada' if sin_hora else fecha.strftime('%H:%M:%S'),
            'fuente': _texto_seguro(fuente),
            'producto': _texto_seguro(fila.get('producto')),
            'confianza': _texto_seguro(CONFIANZA.get(confianza.lower(),
                                                   confianza or 'Sin dato (SERFOR)')),
            'brillo': _metrica(fila.get('brillo')),
            'frp': _metrica(fila.get('frp')),
        }
        normalizadas.append((salida, lat, lon, fuente))

    nasa = {(fila['fecha_local'], lat.quantize(precision, rounding=ROUND_HALF_UP),
             lon.quantize(precision, rounding=ROUND_HALF_UP))
            for fila, lat, lon, fuente in normalizadas if fuente == 'NASA_FIRMS'
            for precision in (CINCO, CUATRO)}
    resultado = []
    ids = set()
    for fila, lat, lon, fuente in normalizadas:
        if fuente == 'SERFOR' and any(
            (fila['fecha_local'], lat.quantize(precision, rounding=ROUND_HALF_UP),
             lon.quantize(precision, rounding=ROUND_HALF_UP)) in nasa
            for precision in (CINCO, CUATRO)
        ):
            continue
        if fila['id'] in ids:
            continue
        ids.add(fila['id'])
        resultado.append(fila)

    def orden(fila):
        try:
            frp = Decimal(fila['frp'])
            if not frp.is_finite():
                frp = Decimal('-Infinity')
        except InvalidOperation:
            frp = Decimal('-Infinity')
        return fila['fecha_local'], frp, fila['hora_local'], fila['id']

    resultado.sort(key=orden, reverse=True)
    return resultado


def generar_csv(filas, *, excel=True):
    """Devuelve CSV UTF-8; Excel recibe BOM y separador explícito para Perú."""
    salida = io.StringIO(newline='')
    if excel:
        salida.write('sep=;\r\n')
    escritor = csv.DictWriter(salida, fieldnames=CAMPOS,
                              delimiter=';' if excel else ',', lineterminator='\r\n')
    escritor.writeheader()
    escritor.writerows(limpiar_focos(filas))
    return ('\ufeff' if excel else '') + salida.getvalue()
