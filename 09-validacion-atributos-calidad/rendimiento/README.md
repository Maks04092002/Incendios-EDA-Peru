# Rendimiento

La evidencia real de latencia REST y comparación Redis está en `../resultados/RESULTADOS-REALES.md`. El escenario original EC-REN-01 exige además medir 1,000 eventos desde recepción hasta confirmación; no se ejecutó todavía. Use `../k6/smoke.js` para validar la ruta de lectura y `../k6/load.js` o `../k6/stress.js` para una progresión local controlada.
