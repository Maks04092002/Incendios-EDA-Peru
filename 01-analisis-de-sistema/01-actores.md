# Actores del Sistema

## Actores humanos

Los perfiles institucionales describen a los usuarios previstos en el Sprint 1. En la aplicación, el rol `analista` consulta el panel y el rol `admin` también gestiona usuarios, configuración y auditoría.

| Actor | ¿Qué necesita realizar? |
| :--- | :--- |
| **Brigadista / Bombero Forestal** | Revisar la ubicación y fecha del foco en el panel para orientar la verificación en campo. El Sprint 1 contempló el aviso directo por SMS o push como una posible ampliación. |
| **Analista COEN** | Monitorear el WebGIS y revisar evaluaciones experimentales. |
| **Analista INDECI** | Consultar y exportar información histórica para informes. |
| **Gestor Ambiental SERFOR / MINAM** | Consultar focos por fuente, revisar las zonas de peligro meteorológico y exportar observaciones. La superposición con áreas naturales protegidas es una necesidad de análisis territorial pendiente. |
| **Administrador del Sistema** | Gestionar usuarios, roles y parámetros de la aplicación, consultar la auditoría y supervisar el estado de la mensajería. |
| **Responsable de datos** | Conservar y consultar observaciones históricas. |

## Sistemas Externos y Fuentes de Datos

| Sistema Externo | Tipo de Integración | Función en el Sistema |
| :--- | :--- | :--- |
| **SERFOR** | Servicio geográfico ArcGIS REST | Provee focos satelitales de calor en Perú. La vigilancia los consulta cada 15 minutos. |
| **NASA FIRMS** | API de área, CSV | Provee detecciones VIIRS NOAA-20 dentro del Perú. La consulta se realiza cada 30 minutos con la clave configurada en el servidor. |
| **SENAMHI** | Geoportal IDESEP, WFS / GeoJSON | Provee la capa del índice meteorológico de incendios (FWI). La vigilancia consulta cada hora y comprueba la vigencia del producto para el día en Perú. |
| **NASA GIBS y OpenStreetMap** | Teselas cartográficas | Proporcionan al navegador los mapas base de imágenes y calles. |

El gestor de SERFOR es un perfil de usuario previsto. El servicio geográfico de SERFOR es la fuente que consulta automáticamente la aplicación. Copernicus y GOES-16 figuraron como fuentes candidatas del Sprint 1. Los avisos operativos se muestran en el panel y la demostración admite un canal de notificación simulado.

[Contexto C4](../04-modelo-c4/Nivel1-DiagramadeContextodelSistema.md)
