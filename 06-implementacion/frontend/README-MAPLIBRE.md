# WebGIS satelital — MapLibre GL JS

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
