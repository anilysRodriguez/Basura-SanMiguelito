# Reporta Basura San Miguelito

Plataforma web *serverless* construida sobre AWS para apoyar la gestión comunitaria y municipal de residuos sólidos en el distrito de San Miguelito. La herramienta permite a los ciudadanos ubicar y reportar acumulaciones informales de basura desde un mapa interactivo, identificando patrones de riesgo en el territorio.

---

## ¿Qué hace la aplicación?

1. **Geolocalización de reportes:** Los ciudadanos seleccionan un punto directo en el mapa interactivo para registrar un vertedero o acumulación de desechos.
2. **Agrupación y detección de zonas críticas:** La plataforma analiza las coordenadas enviadas. Cuando se registran tres o más reportes cercanos ($\ge 3$) dentro de un mismo sector, el sistema categoriza automáticamente el lugar como **Zona Crítica**.
3. **Notificación automática a autoridades:** Al detectarse un punto crítico, el backend dispara una alerta inmediata vía correo electrónico a las autoridades competentes para acelerar la jornada de recolección.
4. **Métricas en tiempo real:** Ofrece un tablero estadístico visual para consultar el total de reportes e identificar los sectores más afectados.

---

## Arquitectura del Sistema

```text
[ Frontend: Amplify + Leaflet/OSM ]
                 │
                 ▼
        [ API Gateway ]
                 │
                 ▼
          [ AWS Lambda ] ──────► [ DynamoDB ]
                 │
                 ▼
        [ Amazon SNS ] ──────► [ Email Autoridad ]
