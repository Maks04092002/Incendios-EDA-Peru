#!/bin/sh
set -eu

ctl() {
    gosu rabbitmq rabbitmqctl -q "$@"
}

configurar_usuario() {
    usuario=$1
    clave=$2
    shift 2
    if printf '%s\n' "$usuarios" | awk -v usuario="$usuario" '$1 == usuario { existe=1 } END { exit !existe }'; then
        ctl change_password "$usuario" "$clave"
    else
        printf '%s\n' "$clave" | ctl add_user "$usuario"
    fi
    ctl set_permissions -p incendios "$usuario" "$@"
}

usuarios=$(ctl list_users)
ninguno='(?!)'
configurar_usuario incendios_publicador "$RABBITMQ_PUBLISH_PASSWORD" "$ninguno" '^incendios\.eventos$' "$ninguno"
ctl set_topic_permissions -p incendios incendios_publicador incendios.eventos \
    '^(PuntoCalorDetectado|EvaluacionRiesgoCalculada|AlertaGenerada)$' "$ninguno"

# La inspección pasiva requiere un permiso en cada recurso. Los permisos de
# escritura no permiten consumir, purgar o declarar colas. La regla de temas
# bloquea la publicación en el único exchange al que puede acceder este usuario.
configurar_usuario incendios_diagnostico "$RABBITMQ_HEALTH_PASSWORD" "$ninguno" \
    '^incendios\.(eventos|persistencia|procesamiento|alertas|fallidos)$' "$ninguno"
ctl set_topic_permissions -p incendios incendios_diagnostico incendios.eventos "$ninguno" "$ninguno"

configurar_usuario incendios_persistencia "$RABBITMQ_PERSISTENCIA_PASSWORD" "$ninguno" "$ninguno" '^incendios\.persistencia$'
configurar_usuario incendios_procesamiento "$RABBITMQ_PROCESAMIENTO_PASSWORD" "$ninguno" "$ninguno" '^incendios\.procesamiento$'
configurar_usuario incendios_alertas "$RABBITMQ_ALERTAS_PASSWORD" "$ninguno" "$ninguno" '^incendios\.alertas$'
