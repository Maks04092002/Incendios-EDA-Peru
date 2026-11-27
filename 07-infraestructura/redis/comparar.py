"""Compara dos ejecuciones equivalentes sin modificar sus resultados."""
import argparse
import csv
import json
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('--sin-cache', required=True)
parser.add_argument('--con-cache', required=True)
parser.add_argument('--salida', default='comparacion-redis.json')
args = parser.parse_args()
sin = json.loads(Path(args.sin_cache).read_text(encoding='utf-8'))
con = json.loads(Path(args.con_cache).read_text(encoding='utf-8'))
for resultado, modo in ((sin, 'sin-cache'), (con, 'con-cache')):
    if resultado.get('modo_verificado') != modo:
        raise SystemExit(f'El archivo {modo} no confirma el modo configurado.')
if sin['n'] != con['n'] or sin['registros'] != con['registros']:
    raise SystemExit('Las ejecuciones deben usar el mismo número de solicitudes y registros.')
if sin['p50_ms'] <= 0 or sin['media_ms'] <= 0:
    raise SystemExit('La latencia de referencia debe ser mayor que cero.')
resultado = {
    'n': sin['n'],
    'registros_por_consulta': sin['registros'],
    'sin_cache_media_ms': sin['media_ms'],
    'con_cache_media_ms': con['media_ms'],
    'reduccion_media_pct': round((sin['media_ms'] - con['media_ms']) / sin['media_ms'] * 100, 2),
    'sin_cache_p50_ms': sin['p50_ms'],
    'con_cache_p50_ms': con['p50_ms'],
    'reduccion_p50_pct': round((sin['p50_ms'] - con['p50_ms']) / sin['p50_ms'] * 100, 2),
    'sin_cache_p95_ms': sin['p95_ms'],
    'con_cache_p95_ms': con['p95_ms'],
    'reduccion_p95_pct': round((sin['p95_ms'] - con['p95_ms']) / sin['p95_ms'] * 100, 2) if sin['p95_ms'] else None,
    'interpretacion': 'Positivo indica menor latencia con Redis; negativo indica mayor latencia con Redis.'
}
Path(args.salida).write_text(json.dumps(resultado, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
with Path(args.salida).with_suffix('.csv').open('w', newline='', encoding='utf-8') as salida:
    writer = csv.DictWriter(salida, fieldnames=resultado.keys())
    writer.writeheader()
    writer.writerow(resultado)
print(json.dumps(resultado, indent=2, ensure_ascii=False))
