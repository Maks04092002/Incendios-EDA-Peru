# BACKEND-RC1

Identificador local de la candidata experimental de Incendios EDA Perú. Código acumulado sobre `794e4555567b2bbcedf3eb8c44ea786fc965ddab`. El contrato HTTP mantiene la versión `0.2.0` y el sobre EDA usa versión `1`.

Los seis módulos mantienen los mismos casos de uso. La cola SQL confirma los efectos del manejador y el estado de entrega dentro de una transacción local. En RabbitMQ el outbox registra la decisión y sus derivados antes de que el relay publique; la entrega es al menos una vez y los consumidores son idempotentes. Redis aloja una caché prescindible de consultas de puntos.

La operación con RabbitMQ requiere consumidores `persistencia`, `procesamiento` y `alertas`. Preparar topología y PostgreSQL con identidades de provisión separadas antes del arranque operacional. Mantener un relay activo. Para separar el planificador configurar `VIGILANCIA_EN_API=0` y levantar `python -m app.operacion vigilar` con el mismo esquema. Puede deshabilitarse toda consulta automática con `VIGILANCIA_AUTOMATICA=0`.

Los artefactos de Fase 5 documentan instalación, recuperación y reversión, contratos y límites verificados. `/docs`, `/redoc` y `/openapi.json` se habilitan en desarrollo. El archivo [openapi.json](openapi.json) conserva el contrato versionado para la integración.
