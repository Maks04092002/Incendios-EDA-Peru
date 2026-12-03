# Informe técnico final — validación de atributos de calidad

**Fecha de ejecución de evidencias:** 27 de noviembre de 2026
**Ámbito:** Sprint 2, entorno local de pruebas autorizado
**Versión evaluada:** API FastAPI 0.2.0, frontend React/Vite, PostgreSQL 16.16 + PostGIS 3.7, Redis 7 y RabbitMQ 4.

## 1. Introducción y objetivo

El proyecto implementa un prototipo académico de monitoreo geoespacial de puntos de calor. Se evaluaron los atributos de calidad definidos durante el Sprint 1 sin convertir una observación satelital en una confirmación de incendio ni una regla experimental en predicción científica validada.

El objetivo fue comprobar el comportamiento funcional y de infraestructura que ya puede medirse: API protegida, persistencia PostGIS, caché Redis, mensajería RabbitMQ, deduplicación, contratos y pruebas automatizadas. Los resultados se limitan al entorno local descrito.

## 2. Arquitectura evaluada

La API recibe solicitudes REST, publica eventos de dominio sobre RabbitMQ y delega a consumidores de persistencia, procesamiento y alertas. PostgreSQL/PostGIS conserva eventos y geometrías; Redis implementa cache-aside para consultas de puntos de calor. El frontend WebGIS consume API REST protegida con JWT. La arquitectura mantiene adaptadores para fixtures y NASA FIRMS, cuyo acceso real requiere una clave autorizada.

## 3. Metodología

Se usaron cuatro fuentes de evidencia:

1. Pruebas Jest de interfaz, cliente HTTP y contratos REST contra una API aislada.
2. Pruebas Pytest unitarias e integradas con esquema PostgreSQL temporal y clave Redis temporal.
3. Experimento de 30 lecturas equivalentes con y sin Redis, verificando la configuración real de caché.
4. Flujo EDA temporal FastAPI → RabbitMQ → tres consumidores → PostgreSQL, con una segunda ingesta idéntica para comprobar idempotencia.

Se ejecutó un smoke test k6 a 1 VU. No se realizó carga k6 por encima de ese nivel ni una prueba humana de usabilidad. Los escenarios restantes se entregan configurados y documentados para su ejecución posterior.

## 4. Resultados

### Rendimiento y datos

En 30 muestras controladas posteriores a una primera lectura, Redis redujo la media de 123.395 ms a 80.624 ms (34.66%), p50 de 123.092 ms a 79.482 ms (35.43%) y p95 de 159.511 ms a 112.767 ms (29.30%). Se verificó `PONG` y una clave vigente con TTL de 13 segundos sobre una configuración de 15 s; esta comprobación no cuantifica los hits. La primera lectura se informa separadamente.

PostgreSQL/PostGIS mostró índices para fecha/fuente/punto y GiST de geometría. El `EXPLAIN (ANALYZE, BUFFERS)` observó un Bitmap Index/Heap Scan para la consulta no espacial y un Index Scan con `ST_Intersects` para el filtro espacial. La tabla tenía sólo ocho registros, de modo que el plan prueba la selección de índice en esta muestra pero no capacidad a escala.

### Fiabilidad, disponibilidad y resiliencia

RabbitMQ declaró un exchange tópico, colas durables, DLX y publisher confirms. En la ejecución temporal hubo un consumidor activo por cola (`persistencia`, `procesamiento`, `alertas`), las tres colas finalizaron drenadas y la DLQ quedó en cero. La segunda ingesta produjo los mismos cuatro puntos, cuatro evaluaciones y una alerta, demostrando idempotencia del flujo probado.

Los tests cubren reconexión transitoria, tres intentos de handler y NACK hacia DLQ. No se detuvieron servicios ni se midieron MTTR, disponibilidad o recuperación tras reinicio; por ello esos escenarios son parciales y no avalan alta disponibilidad.

### Seguridad, mantenibilidad e interoperabilidad

La API rechazó solicitudes sin token, JWT inválido y credenciales erróneas (401); impidió que un analista modificara configuración administrativa (403); y validó entradas no permitidas (422). Las rutas administrativas evaluadas no dejaron hashes en listados de usuarios. Estas comprobaciones completan los casos definidos para el alcance, sin sustituir una revisión de seguridad especializada.

El 27/11 Jest aprobó 22 pruebas con 87.93% de sentencias y 80.73% de ramas sobre un conjunto que excluía `Mapa.jsx`. El 2/12 se corrigió e incorporó el mapa a la medición: 18 pruebas aprobaron, 6 de integración se omitieron sin API aislada, y la cobertura fue 79.1% de sentencias, 77.69% de ramas, 70.96% de funciones y 81.88% de líneas. Pytest aprobó 37 pruebas el 27/11; coverage.py informó 93.26% de sentencias y 72.87% de ramas. En la revisión se aprobaron 11 casos focalizados del adaptador NASA y el servicio JWT, incluyendo HTTP 429/5xx y timeout simulados y un JWT vencido. No se invocó la API externa NASA por no haber clave autorizada.

## 5. Escalabilidad y k6

Se implementaron escenarios smoke, carga, estrés, escala y observación de recuperación. Todos apuntan únicamente a la API local y privilegian lecturas protegidas; la progresión permitida es 1, 10, 50, 100, 200, 500, 1000 y 2000 VUs. La carga inicial por defecto es 1 o 10 VUs según el guion.

El smoke real de diez segundos completó 38 solicitudes con un único usuario virtual, 0 errores y 74 checks aprobados. El p95 global fue 182.49 ms; para el endpoint protegido de puntos de calor fue 101.02 ms. No se informan niveles superiores, CPU/memoria, colas ni más RPS porque no fueron medidos. El límite de 2,000 es configuración reproducible, no capacidad demostrada; la máxima concurrencia real fue 1 VU.

## 6. Limitaciones y trabajo futuro

- Repetir el escenario de 1,000 eventos con timestamps de publicación, recepción, procesamiento y ACK para completar EC-REN-01.
- Comparar uno, dos y más consumidores con las mismas condiciones y métricas de cola, CPU, memoria y conexiones.
- Ejecutar interrupciones reversibles sólo en infraestructura de pruebas y medir MTTR/RTO/RPO acordados.
- Ejecutar carga k6 de manera progresiva y guardar JSON/CSV/monitorización por nivel.
- Aplicar estudio moderado de usabilidad con consentimiento, tareas, tiempos y cuestionario anónimo.
- Usar una clave NASA FIRMS autorizada para una consulta limitada; conservar la etiqueta de observación y no afirmar predicción validada.

## 7. Referencias

- [RabbitMQ, publisher confirms](https://www.rabbitmq.com/docs/publishers)
- [RabbitMQ, dead letter exchanges](https://www.rabbitmq.com/docs/dlx)
- [Redis, cache-aside](https://redis.io/docs/latest/develop/use-cases/cache-aside/)
- [PostgreSQL 16, EXPLAIN](https://www.postgresql.org/docs/16/using-explain.html)
- [PostGIS, ST_Intersects](https://postgis.net/docs/ST_Intersects.html)
- [k6, escenarios](https://grafana.com/docs/k6/latest/using-k6/scenarios/)
