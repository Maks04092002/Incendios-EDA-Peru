"""Preparación del contrato REST contra la topología efímera de CI."""
import os
import time
from urllib.parse import urlsplit

import httpx


def main():
    url = os.environ['API_BASE_URL']
    endpoint = urlsplit(url)
    if endpoint.scheme != 'http' or endpoint.hostname != '127.0.0.1':
        raise ValueError('La API de la prueba de CI debe escuchar en loopback')
    with httpx.Client(base_url=url, trust_env=False, timeout=5) as c:
        for _ in range(60):
            try:
                if c.get('/api/ready').status_code == 200:
                    break
            except httpx.TransportError:
                pass
            time.sleep(1)
        else:
            raise RuntimeError('Las dependencias de CI no quedaron preparadas')

        login = c.post('/api/auth/login', json={'usuario': os.environ['TEST_ADMIN_USER'],
                                                 'password': os.environ['TEST_ADMIN_PASSWORD']})
        login.raise_for_status()
        headers = {'Authorization': 'Bearer '+login.json()['access_token']}
        c.patch('/api/admin/configuracion', headers=headers, json={'alertas_demo': True}).raise_for_status()
        reporte = c.post('/api/ingesta', headers=headers, json={'fuente': 'demo'})
        assert reporte.status_code == 202 and reporte.json()['publicados'] == 4
        # Leer el CSV evita cargar la caché de consultas antes de persistir los puntos.
        for _ in range(60):
            exp = c.get('/api/puntos-calor/exportar?fuente=FIXTURE_DEMO', headers=headers)
            alerts = c.get('/api/alertas', headers=headers)
            if exp.status_code == alerts.status_code == 200 and len(exp.text.splitlines()) == 6:
                if any(a['estado'] == 'SIMULADA' for a in alerts.json()):
                    return
            time.sleep(.25)
        raise RuntimeError('La ingesta real de CI no convergió')


if __name__ == '__main__':
    main()
