"""Cierre de comandos de larga duración en primer plano."""
from contextlib import contextmanager
import signal


@contextmanager
def interrupcion_sigterm():
    def interrumpir(signum, frame):
        raise KeyboardInterrupt

    anterior = signal.signal(signal.SIGTERM, interrumpir)
    try:
        yield
    finally:
        signal.signal(signal.SIGTERM, anterior)
