"""Contraseñas locales y política de sesiones JWT."""
import hashlib
import hmac
import json
import os
import re
import secrets
from datetime import datetime, timedelta, timezone
from ipaddress import ip_address, ip_network

import jwt

ITERACIONES = 600_000
HASH_FICTICIO = '0' * 32 + ':' + '0' * 64


def hash_password(password):
    sal = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac('sha256', password.encode(), sal, ITERACIONES)
    return f'{sal.hex()}:{digest.hex()}'


def verificar_password(password, stored):
    try:
        sal, digest = stored.split(':')
        calculado = hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(sal), ITERACIONES).hex()
        return hmac.compare_digest(calculado, digest)
    except (ValueError, TypeError):
        return False


def _identificador_clave(kid):
    return isinstance(kid, str) and re.fullmatch(r'[a-zA-Z0-9_-]{1,48}', kid)


class JWTService:
    def __init__(self, clave, claves=None, activa='local', ttl=1800, emitido_desde=0, operacional=False):
        self.claves = {'local': clave} if claves is None else claves
        self.activa = activa
        self.ttl = ttl
        self.emitido_desde = emitido_desde
        self.operacional = operacional
        if not 60 <= ttl <= 3600 or emitido_desde < 0:
            raise RuntimeError('Política JWT inválida')
        if not isinstance(self.claves, dict) or not _identificador_clave(activa) or activa not in self.claves:
            raise RuntimeError('Configura la clave JWT activa')
        for kid, value in self.claves.items():
            if not _identificador_clave(kid) or not isinstance(value, str) or len(value.encode()) < 32:
                raise RuntimeError('Configuración JWT inválida')
            if operacional and len(set(value.encode())) < 12:
                raise RuntimeError('Usa material criptográfico generado aleatoriamente')
        self.clave = self.claves[activa]  # Compatibilidad con la interfaz local.

    @classmethod
    def desde_entorno(cls, alternativa=None):
        perfil = os.getenv('APP_PROFILE', 'desarrollo')
        if perfil not in ('desarrollo', 'operacional'):
            raise RuntimeError('APP_PROFILE inválido')
        operacional = perfil == 'operacional'
        raw = os.getenv('JWT_KEYS')
        if operacional and (not raw or not os.getenv('JWT_ACTIVE_KID')):
            raise RuntimeError('El perfil operacional exige JWT_KEYS y JWT_ACTIVE_KID')
        try:
            claves = json.loads(raw) if raw else None
            activa = os.getenv('JWT_ACTIVE_KID', 'local')
            ttl = int(os.getenv('JWT_TTL_SECONDS', '1800'))
            cutoff = int(os.getenv('JWT_ISSUED_AFTER', '0'))
        except (ValueError, TypeError) as exc:
            raise RuntimeError('Política JWT inválida') from exc
        clave = alternativa or os.getenv('JWT_SECRET') or secrets.token_urlsafe(48)
        return cls(clave, claves, activa, ttl, cutoff, operacional)

    def emitir(self, usuario, version=0):
        now = datetime.now(timezone.utc)
        return jwt.encode(
            {'sub': usuario, 'iat': now, 'exp': now + timedelta(seconds=self.ttl), 'sv': version,
             'iss': 'incendios-eda', 'aud': 'incendios-api'},
            self.clave, algorithm='HS256', headers={'kid': self.activa},
        )

    def claims(self, token):
        kid = jwt.get_unverified_header(token).get('kid')
        if kid is None and not self.operacional:
            kid = 'local'  # Ventana de compatibilidad para tokens de desarrollo previos.
        if not _identificador_clave(kid) or kid not in self.claves:
            raise jwt.InvalidTokenError('Identificador de clave inválido')
        require = ['sub', 'exp', 'iat', 'sv'] if self.operacional else ['sub', 'exp', 'iat']
        claims = jwt.decode(token, self.claves[kid], algorithms=['HS256'], issuer='incendios-eda',
                            audience='incendios-api', options={'require': require})
        if type(claims['iat']) is not int or type(claims['exp']) is not int:
            raise jwt.InvalidTokenError('Fechas JWT inválidas')
        if claims['iat'] < self.emitido_desde or not 0 < claims['exp'] - claims['iat'] <= 3600:
            raise jwt.InvalidTokenError('Sesión fuera de política')
        if type(claims.get('sv', 0)) is not int or claims.get('sv', 0) < 0:
            raise jwt.InvalidTokenError('Versión de sesión inválida')
        return claims

    def validar(self, token):
        return self.claims(token)['sub']


class LimiteLogin:
    def __init__(self, repo):
        self.repo = repo
        self.maximo = int(os.getenv('LOGIN_MAX_POR_ORIGEN', '12'))
        self.ventana = int(os.getenv('LOGIN_VENTANA_SEGUNDOS', '60'))
        if not 1 <= self.maximo <= 120 or not 10 <= self.ventana <= 600:
            raise RuntimeError('Configuración de límite de login inválida')

    @staticmethod
    def origen(host):
        try:
            ip = ip_address(host)
        except ValueError:
            return 'sin-direccion'
        if ip.version == 6 and ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        return str(ip_network((ip, 64 if ip.version == 6 else 32), strict=False))

    def intentar(self, host):
        with self.repo.conexion() as db:
            db.execute("""
                DELETE FROM intentos_login WHERE (origen, ventana) IN (
                    SELECT origen, ventana FROM intentos_login WHERE expira_en < statement_timestamp()
                    ORDER BY expira_en LIMIT 32 FOR UPDATE SKIP LOCKED)
            """)
            row = db.execute("""
                WITH momento AS (SELECT floor(extract(epoch FROM statement_timestamp())/%s)::bigint AS ventana)
                INSERT INTO intentos_login(origen, ventana, intentos, expira_en)
                SELECT %s, ventana, 1, to_timestamp((ventana+1)*%s) FROM momento
                ON CONFLICT (origen, ventana) DO UPDATE
                SET intentos=LEAST(intentos_login.intentos+1,%s)
                RETURNING intentos, GREATEST(1,ceil(extract(epoch FROM expira_en-statement_timestamp()))) AS espera
            """, (self.ventana, self.origen(host), self.ventana, self.maximo+1)).fetchone()
        return 0 if row['intentos'] <= self.maximo else int(row['espera'])
