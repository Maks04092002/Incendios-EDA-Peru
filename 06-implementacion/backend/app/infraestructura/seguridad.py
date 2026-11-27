"""Autenticación local: PBKDF2 con sal aleatoria, JWT HS256 y roles."""
import hashlib, hmac, secrets
from datetime import datetime, timedelta, timezone
import jwt

ITERACIONES=600_000

def hash_password(password):
    sal=secrets.token_bytes(16)
    digest=hashlib.pbkdf2_hmac('sha256',password.encode(),sal,ITERACIONES)
    return f'{sal.hex()}:{digest.hex()}'

def verificar_password(password, stored):
    try:
        sal,digest=stored.split(':')
        calculado=hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(sal),ITERACIONES).hex()
        return hmac.compare_digest(calculado,digest)
    except (ValueError,TypeError): return False

class JWTService:
    def __init__(self, clave): self.clave=clave
    def emitir(self, usuario):
        now=datetime.now(timezone.utc)
        return jwt.encode({'sub':usuario,'iat':now,'exp':now+timedelta(minutes=30),'iss':'incendios-eda','aud':'incendios-api'},self.clave,algorithm='HS256')
    def validar(self,token):
        return jwt.decode(token,self.clave,algorithms=['HS256'],issuer='incendios-eda',audience='incendios-api',options={'require':['sub','exp','iat']})['sub']
