# Reporta Basura San Miguelito — Proyecto Semestral

Plataforma serverless (AWS) para que ciudadanos reporten basura acumulada,
agrupe reportes geográficamente y notifique zonas críticas (≥3 reportes cercanos).

## Arquitectura

Frontend (Amplify + Leaflet/OpenStreetMap) → API Gateway → Lambda (reportar / consultar) → DynamoDB
                                                                    ↓
                                                             SNS → Email autoridad

## Requisitos previos (en tu PC)

- AWS CLI configurado (`aws configure`) ✅ ya lo tienes
- AWS SAM CLI instalado → https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html
- Python 3.12
- Node.js (solo si usas Amplify CLI para el frontend)

Verifica versiones:
```bash
aws --version
sam --version
python3 --version
```

## Paso 1 — Desplegar el backend (SAM)

Desde la carpeta `sanmiguelito-basura/`:

```bash
sam build
sam deploy --guided
```

Durante el `--guided` te pedirá:
- Stack Name: `sanmiguelito-basura`
- AWS Region: (la que uses, ej. `us-east-1`)
- Parameter EmailNotificacion: tu correo (o el de la autoridad simulada)
- Confirm changes before deploy: Y
- Allow SAM CLI IAM role creation: Y
- Save arguments to configuration file: Y

Al terminar, revisa **inmediatamente tu correo** y confirma la suscripción SNS
(AWS envía un email "AWS Notification - Subscription Confirmation").

Copia el valor de `ApiEndpoint` que aparece en los Outputs — lo necesitas para el frontend.

## Paso 2 — Conectar el frontend con la API

Edita `frontend/index.html`, línea:
```js
const API_BASE = "https://TU-API-ID.execute-api.TU-REGION.amazonaws.com/prod";
```
Reemplázala con el `ApiEndpoint` real.

## Paso 3 — Desplegar el frontend en Amplify

Opción simple (Amplify Hosting manual, sin Git):
1. Ve a la consola de AWS Amplify → "New app" → "Deploy without Git provider"
2. Sube el archivo `frontend/index.html` (comprimido en un .zip)
3. Amplify te da una URL pública tipo `https://main.xxxxx.amplifyapp.com`

Opción con Git (recomendada si vas a iterar):
1. Sube este proyecto a un repo de GitHub
2. En Amplify → "Host web app" → conecta el repo → carpeta `frontend/`

## Paso 4 — Probar

```bash
curl -X POST https://TU-API-ID.execute-api.TU-REGION.amazonaws.com/prod/reportes \
  -H "Content-Type: application/json" \
  -d '{"lat": 9.0333, "lon": -79.5000, "descripcion": "Basura acumulada", "ciudadano": "Prueba"}'
```

Repite el mismo `lat/lon` (o muy cercano) 3 veces → debe marcar `zonaCritica: true`
y llegar un correo de notificación.

## Entregables del curso

- [ ] URL de la app (Amplify)
- [ ] Diagrama de arquitectura final (actualizar el adjunto con los cambios de OSM/SNS)
- [ ] Presentación
- [ ] Código fuente (este repo)

## Estructura del proyecto

```
sanmiguelito-basura/
├── template.yaml          # Infraestructura como código (SAM)
├── src/
│   ├── reportar/app.py    # POST /reportes — guarda + detecta clúster crítico
│   └── consultar/app.py   # GET /reportes y GET /estadisticas
├── frontend/
│   └── index.html         # Mapa Leaflet + formulario
└── README.md
```
