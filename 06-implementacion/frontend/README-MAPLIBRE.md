# WebGIS satelital — MapLibre GL JS

## Vigencia en PRODUCT-RC3 · 07/12/2026

Las bases son Satélite urbano, Híbrido urbano, Landsat histórico, Blue Marble, Calles, Relieve y Contorno local. Las capas temáticas incluyen fuentes fechadas y atribución. MapTiler se activa bajo demanda y requiere una clave de cliente acorde con el origen y el plan. El proveedor en pausa por 429 da paso al contorno sin descargar capas temáticas.

[Trazabilidad definitiva](../../../MATRIZ-TRAZABILIDAD-DEFINITIVA.md) · [Actualización y evidencia](../../../INFORME-ACTUALIZACION-DOCUMENTAL.md) · [Manual de operación](../../../MANUAL-DE-USO-Y-OPERACION.md) · [Contratos REST y EDA](../../../referencia-backend/CATALOGO-ENDPOINTS-Y-CONTRATOS.md) · [Original de referencia](../../../historial/794e455-documentacion-original.zip)

> El texto original que sigue conserva compromisos, fecha y referencias de su corte. Las afirmaciones de estado de ese corte se leen con la nota de vigencia anterior.

React conserva las consultas REST, JWT, filtros, exportación y administración. `src/Mapa.jsx` usa MapLibre, fuentes raster NASA GIBS Blue Marble y OpenStreetMap, capas GeoJSON, puntos/grupos y densidad. `src/main.jsx` realiza consultas periódicas cada 30 segundos mientras la pestaña está visible. Ver [ADR](../ADR-06-01-visualizacion.md).

## Windows

Desde `06-implementacion/frontend`, conservar la versión de MapLibre instalada y su lockfile. Si hace falta reinstalar dependencias con lockfile sincronizado, usar `npm ci`.

```powershell
$env:VITE_API_URL = "http://127.0.0.1:8001"
npm run build
npm run dev
```

Abrir la URL impresa (normalmente http://127.0.0.1:5173). Si el puerto cambia, revisar `CORS_ORIGINS` del backend. Mantener la API y PostgreSQL activos.

## Límites
Las imágenes son de referencia, no en vivo. El mapa requiere Internet. Densidad no equivale a riesgo y los datos demo no son incendios confirmados. No hay predicción científica ni adquisición periódica en este incremento. La interfaz visualizada fue confirmada por el usuario; adjuntar evidencia final de build y pruebas de interacción.
