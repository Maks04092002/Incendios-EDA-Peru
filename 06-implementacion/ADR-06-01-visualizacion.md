# ADR-06-01 — Sustitución de Leaflet por MapLibre GL JS

**Fecha:** 27/11/2026. **Estado:** adoptada en el incremento local 06; despliegue pendiente.

## Contexto
El diseño del Sprint 1 contempló React y Leaflet. Durante la implementación se solicitó una vista satelital más adecuada para el monitoreo geoespacial, con densidad, agrupación, navegación y actualización periódica.

## Decisión
Mantener React, sustituir Leaflet por MapLibre GL JS y utilizar NASA GIBS Blue Marble como capa satelital de referencia y OpenStreetMap como alternativa de calles. La integración con REST, JWT, PostgreSQL/PostGIS, el dominio y el broker no cambia. Se conserva la estructura C4 como línea base; esta decisión actualiza la tecnología del contenedor WebGIS M4.

## Alternativas y consecuencias
Leaflet era suficiente para mapas simples, pero se eligió MapLibre para capas WebGL, agrupación y densidad sin depender de una cuenta Mapbox. Mapbox fue considerado, pero se descartó su dependencia comercial y de facturación. Las teselas externas requieren Internet, atribución y condiciones de uso compatibles con producción. Blue Marble tiene resolución limitada; no constituye una imagen en vivo. No se ha implementado terreno 3D ni predicción científica. La densidad es concentración de observaciones, no probabilidad de incendio.

## Verificación
El usuario confirmó la visualización satelital local. La importación de MapLibre 6 y el worker Vite se corrigieron durante la compilación. Deben conservarse `package-lock.json` y evidencia final de build. Antes del despliegue, seleccionar proveedor autorizado y comprobar accesibilidad, errores de carga y rendimiento. No ejecutar pruebas de carga contra servidores de teselas de terceros.

Fuentes de referencia del proveedor: https://www.earthdata.nasa.gov/data/projects/gibs ; https://operations.osmfoundation.org/policies/tiles/ ; https://maplibre.org/maplibre-gl-js/docs/.
