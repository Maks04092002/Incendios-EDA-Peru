# Patrones de Diseño Propuestos

Para resolver problemas recurrentes en el procesamiento de eventos térmicos y la integración con servicios externos, se propone aplicar los siguientes patrones de diseño y de integración de sistemas. No están implementados en el código de incendios:

---

## 1. Patrón Adapter (Estructural)
* **Propósito:** Convertir la respuesta cruda de la API externa de NASA FIRMS (formato CSV/JSON) a las entidades de dominio internas en formato **GeoJSON**.
* **Aplicación:** La clase `NASAFirmsAdapter` transforma atributos como `bright_ti4`, `confidence` y `latitude/longitude` en objetos de dominio estandarizados `PuntoCalor`.

---

## 2. Patrón Strategy (Comportamiento)
* **Propósito:** Permitir algoritmos intercambiables de evaluación del nivel de riesgo de incendios.
* **Aplicación:** El motor de reglas utiliza `EstrategiaBasica` para análisis térmico básico, y puede cambiar en tiempo de ejecución a `EstrategiaContextoTerritorial` cuando el foco de calor se encuentra dentro de un Área Natural Protegida.

---

## 3. Patrón Repository (Persistencia)
* **Propósito:** Encapsular la lógica de acceso a datos espacio-temporales aislándola del dominio.
* **Aplicación:** `PuntoCalorPostGISRepository` encapsula las sentencias SQL espaciales de PostGIS (`ST_SetSRID`, `ST_MakePoint`, `ST_DWithin`), ofreciendo métodos limpios como `guardar(punto)` y `obtener_activos_por_region(poligono)`.

---

## 4. Patrón Publish / Subscribe (Integración EDA)
* **Propósito:** Desacoplar la producción de anomalías térmicas del consumo de alertas.
* **Aplicación:** El servicio de ingesta actúa como *Publisher* enviando el evento `PuntoCalorDetectado` al Exchange de RabbitMQ. Los servicios de evaluación y persistencia consumen `PuntoCalorDetectado`; persistencia consume además `EvaluacionRiesgoCalculada` y `AlertaGenerada`, y notificaciones consume `AlertaGenerada`.

---

## 5. Patrón Circuit Breaker (Resiliencia)
* **Propósito:** Prevenir caídas en cascada cuando los servicios de NASA FIRMS o los gateways de SMS experimenten interrupciones o alta latencia.
* **Aplicación:** Se propone interrumpir temporalmente las llamadas ante fallos consecutivos. Umbrales, tiempos de espera y política de reintentos quedan pendientes de validación.