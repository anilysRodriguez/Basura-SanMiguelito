import json
import os
import uuid
import math
from datetime import datetime, timezone

import boto3
from boto3.dynamodb.conditions import Key

dynamodb = boto3.resource("dynamodb")
sns = boto3.client("sns")

TABLA_REPORTES = os.environ["TABLA_REPORTES"]
TABLA_ZONAS = os.environ["TABLA_ZONAS"]
TOPICO_SNS = os.environ["TOPICO_SNS"]
UMBRAL_CRITICO = int(os.environ.get("UMBRAL_CRITICO", "3"))
RADIO_CRITICO_METROS = 200  # Radio de detección de zona crítica

tabla_reportes = dynamodb.Table(TABLA_REPORTES)
tabla_zonas = dynamodb.Table(TABLA_ZONAS)


def calcular_distancia_haversine(lat1, lon1, lat2, lon2):
    """Calcula distancia en metros entre dos puntos (lat, lon) usando Haversine."""
    R = 6371000  # Radio de la Tierra en metros
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    
    a = math.sin(delta_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    return R * c


def generar_zona_id(reportes_cercanos):
    """Genera un ID único para la zona crítica basado en las coordenadas promedio de reportes cercanos."""
    if not reportes_cercanos:
        return None
    lat_prom = sum(float(r["lat"]) for r in reportes_cercanos) / len(reportes_cercanos)
    lon_prom = sum(float(r["lon"]) for r in reportes_cercanos) / len(reportes_cercanos)
    return f"ZONA-{lat_prom:.5f}-{lon_prom:.5f}"


def respuesta(status, body):
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps(body, default=str),
    }


def lambda_handler(event, context):
    try:
        cuerpo = json.loads(event.get("body") or "{}")
        lat = float(cuerpo["lat"])
        lon = float(cuerpo["lon"])
        descripcion = cuerpo.get("descripcion", "").strip()
        ciudadano = cuerpo.get("ciudadano", "Anónimo")

        if not descripcion:
            return respuesta(400, {"error": "La descripción es obligatoria"})

    except (KeyError, ValueError, TypeError):
        return respuesta(400, {"error": "Datos inválidos. Se requiere lat, lon y descripcion"})

    reporte_id = str(uuid.uuid4())
    fecha = datetime.now(timezone.utc).isoformat()

    # Guardar el nuevo reporte
    tabla_reportes.put_item(
        Item={
            "reporteId": reporte_id,
            "lat": str(lat),
            "lon": str(lon),
            "descripcion": descripcion,
            "ciudadano": ciudadano,
            "fecha": fecha,
        }
    )

    # Buscar todos los reportes existentes
    todos_los_reportes = tabla_reportes.scan().get("Items", [])

    # Encontrar reportes dentro de 200 metros
    reportes_cercanos = []
    for reporte in todos_los_reportes:
        lat_reporte = float(reporte.get("lat", 0))
        lon_reporte = float(reporte.get("lon", 0))
        distancia = calcular_distancia_haversine(lat, lon, lat_reporte, lon_reporte)
        
        if distancia <= RADIO_CRITICO_METROS:
            reportes_cercanos.append(reporte)

    cantidad_cercana = len(reportes_cercanos)
    zona_es_critica = cantidad_cercana >= UMBRAL_CRITICO

    if zona_es_critica:
        # Generar ID de zona basado en el promedio de coordenadas cercanas
        zona_id = generar_zona_id(reportes_cercanos)
        
        # Verificar si ya fue notificada
        zona_existente = tabla_zonas.get_item(Key={"zonaId": zona_id}).get("Item")
        ya_notificada = bool(zona_existente and zona_existente.get("notificada"))

        # Calcular centro de la zona
        lat_centro = sum(float(r["lat"]) for r in reportes_cercanos) / len(reportes_cercanos)
        lon_centro = sum(float(r["lon"]) for r in reportes_cercanos) / len(reportes_cercanos)

        # Guardar/actualizar la zona crítica
        tabla_zonas.put_item(
            Item={
                "zonaId": zona_id,
                "cantidadReportes": cantidad_cercana,
                "latCentro": str(lat_centro),
                "lonCentro": str(lon_centro),
                "estado": "critica",
                "notificada": True,
                "fechaDeteccion": zona_existente.get("fechaDeteccion") if zona_existente else fecha,
                "ultimaActualizacion": fecha,
            }
        )

        # Enviar notificación SNS solo si es la primera vez que se detecta
        if not ya_notificada:
            sns.publish(
                TopicArn=TOPICO_SNS,
                Subject="⚠️ Nueva zona crítica de acumulación de basura",
                Message=(
                    f"Se detectó una zona crítica en San Miguelito (radio de 200m).\n"
                    f"Zona: {zona_id}\n"
                    f"Reportes acumulados: {cantidad_cercana}\n"
                    f"Ubicación central: lat {lat_centro:.5f}, lon {lon_centro:.5f}\n"
                    f"Último reporte: {descripcion}"
                ),
            )

    return respuesta(
        201,
        {
            "reporteId": reporte_id,
            "cantidadReportesCercanos": cantidad_cercana,
            "zonaCritica": zona_es_critica,
            "notificacionEnviada": zona_es_critica and (not tabla_zonas.get_item(Key={"zonaId": generar_zona_id(reportes_cercanos)}).get("Item") if zona_es_critica else False),
            "radioCriticometros": RADIO_CRITICO_METROS,
        },
    )