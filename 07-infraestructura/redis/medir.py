"""Medición secuencial local. Ejecutar con API activa; no registra credenciales."""
import argparse, getpass, json, math, statistics, time
from urllib.request import Request, urlopen

p=argparse.ArgumentParser(); p.add_argument('--modo',choices=['sin-cache','con-cache'],required=True); p.add_argument('--n',type=int,default=30); a=p.parse_args()
if not 2 <= a.n <= 200: p.error('n debe estar entre 2 y 200')
base='http://127.0.0.1:8001'
password=getpass.getpass('Contraseña admin: ')
with urlopen(Request(base+'/api/auth/login',json.dumps({'usuario':'admin','password':password}).encode(),{'Content-Type':'application/json'}),timeout=10) as r: token=json.load(r)['access_token']
req=Request(base+'/api/puntos-calor?limite=100&offset=0',headers={'Authorization':'Bearer '+token})
def medir():
    t=time.perf_counter()
    with urlopen(req,timeout=10) as r: data=json.load(r)
    return (time.perf_counter()-t)*1000, len(data)
primera, cantidad=medir(); muestras=[medir()[0] for _ in range(a.n)]; orden=sorted(muestras)
print(json.dumps({'modo_declarado':a.modo,'n':a.n,'registros_primera':cantidad,'primera_ms':round(primera,3),'p50_ms':round(statistics.median(muestras),3),'p95_ms':round(orden[math.ceil(.95*a.n)-1],3),'media_ms':round(statistics.mean(muestras),3)},indent=2))
