"""Captura SMTP de PRODUCT-RC4. Escucha en loopback y guarda mensajes locales."""
from pathlib import Path
import signal
from socketserver import StreamRequestHandler, TCPServer
import sys
from uuid import uuid4

HOST = "127.0.0.1"
PORT = 38825
REMITENTE = "rc4@producto.test"
DESTINO = "captura@rc4.test"
LIMITE = 65536


class Captura(StreamRequestHandler):
    def responder(self, codigo, mensaje):
        self.wfile.write(f"{codigo} {mensaje}\r\n".encode("ascii"))

    def datos(self):
        self.responder(354, "End with a single dot")
        cuerpo = bytearray()
        while linea := self.rfile.readline(LIMITE + 1):
            if linea == b".\r\n":
                archivo = self.server.carpeta / (uuid4().hex + ".eml")
                try:
                    with archivo.open("xb") as salida:
                        salida.write(cuerpo)
                except OSError:
                    self.responder(451, "Capture storage unavailable")
                    return False
                self.responder(250, "Captured locally")
                return True
            cuerpo.extend(linea[1:] if linea.startswith(b"..") else linea)
            if len(cuerpo) > LIMITE:
                self.responder(552, "Message too large")
                return False
        return False

    def handle(self):
        self.request.settimeout(8)
        self.responder(220, "rc4.test SMTP capture")
        saludo = remitente = destino = False
        while linea := self.rfile.readline(1025):
            if len(linea) > 1024:
                self.responder(500, "Command too long")
                return
            comando, _, argumento = linea.decode("ascii", errors="replace").strip().partition(" ")
            comando = comando.upper()
            if comando in ("EHLO", "HELO"):
                saludo = True
                remitente = destino = False
                self.responder(250, "rc4.test")
            elif comando == "MAIL" and saludo:
                remitente = argumento.lower() == f"from:<{REMITENTE}>"
                destino = False
                self.responder(250 if remitente else 553, "Local sender required")
            elif comando == "RCPT" and remitente:
                destino = argumento.lower() == f"to:<{DESTINO}>"
                self.responder(250 if destino else 550, "Local capture recipient required")
            elif comando == "DATA" and destino:
                if not self.datos():
                    return
                remitente = destino = False
            elif comando == "RSET":
                remitente = destino = False
                self.responder(250, "Reset")
            elif comando == "QUIT":
                self.responder(221, "Closing")
                return
            else:
                self.responder(503, "Unsupported command or sequence")


class ServidorCaptura(TCPServer):
    allow_reuse_address = True


def interrumpir(_signal, _frame):
    raise KeyboardInterrupt


def main(carpeta):
    carpeta.mkdir(parents=True, exist_ok=True)
    signal.signal(signal.SIGBREAK, interrumpir)
    with ServidorCaptura((HOST, PORT), Captura) as servidor:
        servidor.carpeta = carpeta
        print(f"Captura SMTP local en {HOST}:{PORT}", flush=True)
        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main(Path(sys.argv[1]))
