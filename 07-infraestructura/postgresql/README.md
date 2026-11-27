# PostgreSQL y PostGIS — comportamiento de consultas

Se conserva el contenedor `06-implementacion-postgres-1`, volumen existente y esquema `incendios`. No se reinstala la base. No se crean registros sintéticos en la base actual para medir rendimiento.

Desde la raíz en PowerShell:

```powershell
Get-Content -Raw .\07-infraestructura\postgresql\analisis.sql | docker exec -i 06-implementacion-postgres-1 psql -U incendios -d incendios -P pager=off -v ON_ERROR_STOP=1
```

Guarda la salida como evidencia sin credenciales. El script registra versiones, cantidad y unicidad, índices, tamaño, planes reales de consultas y SRID. Los índices existentes incluyen tipo/fecha, punto/tipo, fuente/fecha y GiST de geometría. ST_Intersects puede aprovechar GiST, pero PostgreSQL puede elegir un escaneo secuencial si hay pocos datos; no es un fallo.

Registra en una tabla: consulta, filas, tipo de escaneo, planning time, execution time, shared hit/read. Con cuatro puntos no se puede concluir escalabilidad. Las pruebas representativas con volumen mayor y carga se harán en entorno de pruebas separado durante el apartado 09.

Referencias: https://www.postgresql.org/docs/16/using-explain.html y https://postgis.net/docs/ST_Intersects.html
