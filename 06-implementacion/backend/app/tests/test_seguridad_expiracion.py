from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.infraestructura.seguridad import JWTService


def test_jwt_expirado_es_rechazado():
    clave = 'solo-pruebas-' + 'x' * 40
    ahora = datetime.now(timezone.utc)
    token = jwt.encode({
        'sub': 'usuario-prueba', 'iat': ahora - timedelta(minutes=60),
        'exp': ahora - timedelta(minutes=30),
        'iss': 'incendios-eda', 'aud': 'incendios-api',
    }, clave, algorithm='HS256')
    with pytest.raises(jwt.ExpiredSignatureError):
        JWTService(clave).validar(token)
