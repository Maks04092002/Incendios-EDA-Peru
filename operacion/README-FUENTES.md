# Fuentes automáticas en la instalación local RC4

El supervisor inicia con `VIGILANCIA_AUTOMATICA=0` para que el laboratorio use solo datos sintéticos. Para volver a consultar fuentes reales, agregue estas líneas al archivo privado `.runtime/infra.env` de la **copia en ejecución**:

```dotenv
VIGILANCIA_AUTOMATICA=1
NASA_FIRMS_MAP_KEY=REEMPLAZAR_EN_EL_ARCHIVO_PRIVADO
```

La clave NASA FIRMS también puede provenir de la variable de entorno del proceso. No la ponga en este documento, en el código ni en Git. Si falta la clave, SERFOR y SENAMHI se consultan y NASA FIRMS figura como `sin_configurar`.

El adaptador de SERFOR verifica HTTPS con el paquete `certifi`, declarado en las dependencias del backend, y reintenta hasta tres veces los errores de conexión transitorios. Si persiste el fallo, la vigilancia conserva el estado de error y vuelve a consultar después de cinco minutos. El registro de la API indica la categoría del error sin incluir claves ni URLs privadas. En redes con inspección TLS se requiere una configuración de confianza compatible; no desactive la verificación del certificado.

Reinicie la instalación local con `operacion/Apagar.ps1` y después `operacion/Iniciar.ps1`. La primera consulta ocurre al arrancar la API; después SERFOR se consulta cada 15 minutos, NASA FIRMS cada 30 minutos y SENAMHI cada hora. La pantalla **Fuentes** muestra disponibilidad, última consulta y errores. En **Vigilancia**, elija SERFOR, NASA FIRMS o Todas las fuentes y revise las fechas. El historial de prueba es una fuente separada.

La ausencia de puntos recientes puede ser un resultado válido de las fuentes. SERFOR y NASA FIRMS publican anomalías térmicas, no incendios confirmados ni predicciones. SENAMHI aporta áreas de peligro meteorológico únicamente cuando su producto está vigente para el día de Perú; de lo contrario, la pantalla debe mostrar la espera del boletín vigente y la hora de la última consulta.
