import json
import os
import boto3

dynamodb = boto3.resource("dynamodb")

TABLA_REPORTES = os.environ["TABLA_REPORTES"]
TABLA_ZONAS = os.environ["TABLA_ZONAS"]

tabla_reportes = dynamodb.Table(TABLA_REPORTES)
tabla_zonas = dynamodb.Table(TABLA_ZONAS)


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
    ruta = event.get("path") or event.get("rawPath", "")

    if ruta.endswith("/estadisticas"):
        return obtener_estadisticas()
    return obtener_reportes()


def obtener_reportes():
    resultado = tabla_reportes.scan()
    items = resultado.get("Items", [])
    items.sort(key=lambda r: r.get("fecha", ""), reverse=True)
    return respuesta(200, {"total": len(items), "reportes": items})


def obtener_estadisticas():
    reportes = tabla_reportes.scan().get("Items", [])
    zonas = tabla_zonas.scan().get("Items", [])

    zonas_criticas = [z for z in zonas if z.get("estado") == "critica"]
    zonas_criticas.sort(key=lambda z: int(z.get("cantidadReportes", 0)), reverse=True)

    return respuesta(
        200,
        {
            "totalReportes": len(reportes),
            "totalZonasCriticas": len(zonas_criticas),
            "zonasCriticas": zonas_criticas,
        },
    )
