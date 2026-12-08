# PRODUCT-RC2

Incremento experimental del frontend sobre PRODUCT-RC1 corregido. El backend y sus contratos corresponden a BACKEND-RC1.

Para la vista de revisión local, compilar con `VITE_API_URL=.` y publicar el directorio de producción únicamente en loopback. El origen debe reenviar `/api` al backend local. `VITE_METEO_PUBLICO=1` habilita Open-Meteo en compilaciones de evaluación no comercial. El control meteorológico comprueba además que el documento se abrió desde loopback. Por defecto este servicio queda desactivado.

Los límites departamentales se mantienen como recurso estático bajo demanda. El recurso procede de geoBoundaries PER ADM1, identificador PER-ADM1-1875124. Su metadato indica geometría de referencia de 2008, procedencia Wikimedia Commons y licencia de dominio público. Su contenido se redujo a nombres y geometría con coordenadas redondeadas a cuatro decimales.
