"""Supervisa la instancia local incluida en PRODUCT-RC4."""
import json
import os
from pathlib import Path
import secrets
import signal
import socket
import subprocess
import sys
import time
from urllib.parse import quote
from urllib.request import Request, urlopen

OPERACION = Path(__file__).resolve().parent
RAIZ = OPERACION.parent
RUNTIME = RAIZ / ".runtime"
CODIGO = RAIZ / "codigo" / "06-implementacion"
if not CODIGO.is_dir():
    CODIGO = RAIZ / "06-implementacion"
API = "http://127.0.0.1:38584"
WEB = "http://127.0.0.1:38811"
SCHEMA = "producto_rc4"
DETENER = RUNTIME / "detener"
ACTIVO = RUNTIME / "activo"
MATERIAL = RUNTIME / "infra.env"
CUENTAS = RUNTIME / "cuentas.json"
NOMBRES = ("PG_PASSWORD", "AMQP_PASSWORD", "REDIS_PASSWORD")
COMPOSE = ("docker", "compose", "-f", str(OPERACION / "compose.local.yml"), "--env-file", str(MATERIAL))


def preparar():
    RUNTIME.mkdir(exist_ok=True)
    if not MATERIAL.exists():
        MATERIAL.write_text("".join(k + "=" + secrets.token_hex(24) + "\n" for k in NOMBRES), encoding="ascii")
    if not CUENTAS.exists():
        CUENTAS.write_text(json.dumps({k: secrets.token_urlsafe(largo) for k, largo in
            (("admin", 24), ("analista", 24), ("jwt", 48))}), encoding="utf-8")
    return dict(line.split("=", 1) for line in MATERIAL.read_text().splitlines()), json.loads(CUENTAS.read_text())


def entorno(datos, usuarios):
    vigilancia = datos.get("VIGILANCIA_AUTOMATICA", os.getenv("VIGILANCIA_AUTOMATICA", "0")).strip()
    if vigilancia not in {"0", "1"}:
        raise ValueError("VIGILANCIA_AUTOMATICA debe ser 0 o 1")
    clave_firms = datos.get("NASA_FIRMS_MAP_KEY", os.getenv("NASA_FIRMS_MAP_KEY", "")).strip()
    db = "postgresql://rc4_owner:" + quote(datos["PG_PASSWORD"], safe="") + "@127.0.0.1:35474/rc4_local"
    mq = "amqp://rc4_owner:" + quote(datos["AMQP_PASSWORD"], safe="") + "@127.0.0.1:35684/%2f"
    redis = "redis://:" + quote(datos["REDIS_PASSWORD"], safe="") + "@127.0.0.1:36385/0"
    return dict({k: v for k, v in os.environ.items() if not k.startswith("CORREO_")}, DATABASE_URL=db, MIGRATION_DATABASE_URL=db, RABBITMQ_URL=mq,
                RABBITMQ_PROVISION_URL=mq, REDIS_URL=redis, DB_SCHEMA=SCHEMA,
                DB_POOL_MAX="3", DB_AUTO_MIGRATE="0", APP_PROFILE="desarrollo",
                ADMIN_PASSWORD=usuarios["admin"], JWT_SECRET=usuarios["jwt"],
                BROKER_MODE="rabbitmq", RABBITMQ_DECLARE_TOPOLOGY="0",
                VIGILANCIA_AUTOMATICA=vigilancia, NASA_FIRMS_MAP_KEY=clave_firms,
                CORREO_MODO="captura_local", CORREO_HOST="127.0.0.1",
                CORREO_PUERTO="38825", CORREO_REMITENTE="rc4@producto.test",
                CORREO_DESTINOS="captura@rc4.test", CORS_ORIGINS=WEB,
                RC4_PORT_API="38584", RC4_PORT_WEB="38811", PYTHONUNBUFFERED="1")


def http(ruta, datos=None, token=None):
    cabeceras = {"Content-Type": "application/json"} if datos is not None else {}
    if token:
        cabeceras["Authorization"] = "Bearer " + token
    request = Request(API + ruta, json.dumps(datos).encode() if datos is not None else None, cabeceras)
    with urlopen(request, timeout=8) as respuesta:
        return json.load(respuesta)


def esperar(operacion, segundos=65):
    fin = time.monotonic()+segundos
    while time.monotonic() < fin:
        try:
            if operacion():
                return
        except OSError:
            pass
        time.sleep(.5)
    raise RuntimeError("La instancia local no llegó al estado esperado. Consulte .runtime.")


def proceso(args, ruta, configuracion, nombre):
    with (RUNTIME / (nombre + ".log")).open("wb") as log:
        return subprocess.Popen(args, cwd=ruta, env=configuracion, stdout=log, stderr=subprocess.STDOUT,
                                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)


def parar_proceso(proc):
    if proc.poll() is not None:
        return
    try:
        proc.send_signal(signal.CTRL_BREAK_EVENT)
        proc.wait(timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        proc.terminate()
        proc.wait(timeout=10)


def arrancar():
    datos, usuarios = preparar()
    conf = entorno(datos, usuarios)
    backend, frontend = CODIGO / "backend", CODIGO / "frontend"
    if not (RUNTIME / "dist" / "index.html").exists():
        raise RuntimeError("Ejecute Instalar.ps1 antes del primer arranque.")
    if ACTIVO.exists():
        raise RuntimeError("Ya existe un supervisor local. Use Apagar.ps1 para detenerlo.")
    recursos = []
    DETENER.unlink(missing_ok=True)
    ACTIVO.touch(exist_ok=False)
    try:
        subprocess.run([*COMPOSE, "up", "-d", "--wait", "--wait-timeout", "100"], check=True)
        for args in (("migrar","--bootstrap-admin"), ("provisionar-rabbitmq",)):
            subprocess.run([sys.executable,"-m","app.operacion",*args], cwd=backend, env=conf, check=True)
        dataset = RUNTIME / "anp.geojson"
        metadatos = RUNTIME / "anp-metadatos.json"
        if dataset.exists():
            subprocess.run([sys.executable, "-m", "app.operacion", "importar-anp", str(dataset), str(metadatos)],
                           cwd=backend, env=conf, check=True)
        recursos.append(proceso([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
                                 "--port", "38584", "--no-proxy-headers", "--no-access-log"], backend, conf, "api"))
        for rol in ("persistencia", "procesamiento", "alertas"):
            recursos.append(proceso([sys.executable, "-m", "app.worker", rol], backend, conf, rol))
        recursos.append(proceso([sys.executable, str(OPERACION / "captura-smtp.py"),
                                 str(RUNTIME / "capturas-smtp")], OPERACION, conf, "smtp-captura"))
        def smtp_listo():
            with socket.create_connection(("127.0.0.1", 38825), timeout=2) as conexion:
                return conexion.recv(128).startswith(b"220 ")
        esperar(smtp_listo)
        recursos.append(proceso([sys.executable, "-m", "app.operacion", "enviar-correo"],
                                 backend, conf, "smtp-cola"))
        esperar(lambda: http("/api/ready"))
        token = http("/api/auth/login", {"usuario":"admin","password":usuarios["admin"]})["access_token"]
        if not any(u["usuario"]=="analista" for u in http("/api/admin/usuarios", token=token)):
            http("/api/admin/usuarios",{"usuario":"analista","password":usuarios["analista"],"rol":"analista"},token)
        if not http("/api/puntos-calor",token=token):
            http("/api/ingesta",{"fuente":"demo"},token)
        recursos.append(proceso(["node", str(frontend / "node_modules/vite/bin/vite.js"), "preview",
                                 "--config", str(OPERACION / "vite.local.mjs"),
                                 "--outDir", str(RUNTIME / "dist")], frontend, conf, "web"))
        def listo():
            with urlopen(WEB + "/api/ready", timeout=5) as respuesta:
                return respuesta.status==200
        esperar(listo)
        print("PRODUCT-RC4: " + WEB + " · cuentas de prueba en .runtime/cuentas.json", flush=True)
        while not DETENER.exists():
            if any(proc.poll() is not None for proc in recursos):
                raise RuntimeError("Se detuvo un proceso local. Consulte los registros en .runtime.")
            time.sleep(.5)
    except KeyboardInterrupt:
        pass
    finally:
        try:
            for proc in reversed(recursos):
                parar_proceso(proc)
        finally:
            subprocess.run([*COMPOSE, "down"], check=True)
            ACTIVO.unlink(missing_ok=True)
            DETENER.unlink(missing_ok=True)


if __name__ == "__main__":
    arrancar()
