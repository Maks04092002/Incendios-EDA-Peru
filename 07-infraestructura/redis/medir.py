"""Mide el endpoint real y verifica la configuración del cache en FastAPI."""
import argparse
import csv
import getpass
import hashlib
import json
import math
import os
import statistics
import time
from pathlib import Path
from urllib.request import Request, urlopen


def obtener_json(url, payload=None, headers=None):
    data = json.dumps(payload).encode() if payload is not None else None
    cabeceras = dict(headers or {})
    if data is not None:
        cabeceras.setdefault('Content-Type', 'application/json')
    request = Request(url, data, cabeceras, method='POST' if data else 'GET')
    with urlopen(request, timeout=10) as response:
        return json.load(response)


parser = argparse.ArgumentParser()
parser.add_argument('--modo', choices=['sin-cache', 'con-cache'], required=True)
parser.add_argument('--n', type=int, default=30)
parser.add_argument('--base', default=os.getenv('API_BASE_URL', 'http://127.0.0.1:8001'))
parser.add_argument('--json', dest='json_path')
parser.add_argument('--csv', dest='csv_path')
args = parser.parse_args()
if not 2 <= args.n <= 200:
    parser.error('n debe estar entre 2 y 200')

health = obtener_json(args.base.rstrip('/') + '/api/health')
esperado = args.modo == 'con-cache'
verificado = health.get('cache_configurada')
if verificado is not esperado:
    raise SystemExit(f"Modo solicitado {args.modo} no coincide con cache_configurada={verificado}; no se medirán solicitudes.")

password = os.getenv('INCENDIOS_ADMIN_PASSWORD') or getpass.getpass('Contraseña admin de prueba: ')
token = obtener_json(args.base.rstrip('/') + '/api/auth/login',
                     {'usuario': os.getenv('INCENDIOS_ADMIN_USER', 'admin'), 'password': password})['access_token']
url = args.base.rstrip('/') + '/api/puntos-calor?limite=100&offset=0'
headers = {'Authorization': 'Bearer ' + token}

redis = None
cache_key = None
if esperado:
    redis_url = os.getenv('REDIS_URL')
    database_url = os.getenv('DATABASE_URL')
    if not redis_url or not database_url:
        raise SystemExit('REDIS_URL y DATABASE_URL son necesarios para confirmar el hit del modo con-cache.')
    from redis import Redis
    redis = Redis.from_url(redis_url, socket_connect_timeout=1, socket_timeout=1)
    redis.ping()
    namespace = hashlib.sha256((database_url + '|' + os.getenv('DB_SCHEMA', 'incendios')).encode()).hexdigest()[:24]
    filtros = {k: None for k in ('desde', 'hasta', 'fuente', 'sur', 'norte', 'oeste', 'este')}
    normalizado = json.dumps(['PuntoCalorDetectado', filtros, 100, 0], sort_keys=True, separators=(',', ':'), allow_nan=False)
    cache_key = f'incendios:consulta:v1:{namespace}:' + hashlib.sha256(normalizado.encode()).hexdigest()


def medir():
    inicio = time.perf_counter()
    data = obtener_json(url, headers=headers)
    return (time.perf_counter() - inicio) * 1000, len(data)


primera, cantidad = medir()
muestras = [medir()[0] for _ in range(args.n)]
orden = sorted(muestras)
cache_ttl = redis.ttl(cache_key) if redis is not None else None
cache_hit = bool(redis is not None and redis.exists(cache_key) and cache_ttl > 0)
if esperado and not cache_hit:
    raise SystemExit('Redis respondió PING, pero no se encontró una clave vigente para la consulta; no se registró como cache hit.')

resultado = {
    'modo_solicitado': args.modo,
    'modo_verificado': 'con-cache' if verificado else 'sin-cache',
    'redis_ping': bool(redis is not None),
    'cache_hit_confirmado': cache_hit,
    'cache_ttl_segundos': cache_ttl,
    'n': args.n,
    'registros': cantidad,
    'primera_ms': round(primera, 3),
    'media_ms': round(statistics.mean(muestras), 3),
    'p50_ms': round(statistics.median(muestras), 3),
    'p95_ms': round(orden[math.ceil(.95 * args.n) - 1], 3),
    'p99_ms': round(orden[math.ceil(.99 * args.n) - 1], 3),
    'max_ms': round(max(muestras), 3),
    'muestras_ms': [round(x, 3) for x in muestras]
}
texto = json.dumps(resultado, indent=2, ensure_ascii=False)
print(texto)
if args.json_path:
    Path(args.json_path).write_text(texto + '\n', encoding='utf-8')
if args.csv_path:
    with Path(args.csv_path).open('w', newline='', encoding='utf-8') as salida:
        escritor = csv.DictWriter(salida, fieldnames=[k for k in resultado if k != 'muestras_ms'])
        escritor.writeheader()
        escritor.writerow({k: v for k, v in resultado.items() if k != 'muestras_ms'})
if redis is not None:
    redis.close()
