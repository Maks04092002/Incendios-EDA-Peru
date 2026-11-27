class NotificadorSimulado:
    def __init__(self, repo): self.repo = repo
    def notificar(self, alerta):
        # Registro idempotente, no se contacta a ninguna persona ni canal externo.
        return self.repo.estado_notificaciones(alerta)
