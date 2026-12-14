"""Catálogo de demonstração da FarmaVila."""
import json
import os
from pathlib import Path

import boto3
from botocore.exceptions import ClientError

table = boto3.resource("dynamodb").Table(os.environ["TABLE"])
products = {"sabonete": ("Sabonete", 650), "escova": ("Escova dental", 990),
            "algodao": ("Algodão", 490)}


def reply(status, data):
    return {"statusCode": status, "headers": {"content-type": "application/json"},
            "body": json.dumps(data, ensure_ascii=False)}


def handler(event, context):
    route = event.get("routeKey")
    if route == "GET /":
        return {"statusCode": 200, "headers": {"content-type": "text/html; charset=utf-8"},
                "body": Path(__file__).with_name("index.html").read_text(encoding="utf-8")}
    if route == "GET /produtos":
        items = []
        for sku, (name, price) in products.items():
            row = table.get_item(Key={"sku": sku}, ConsistentRead=True).get("Item", {})
            items.append({"sku": sku, "nome": name, "preco_centavos": price,
                          "estoque": int(row.get("estoque", 10))})
        return reply(200, items)

    if route == "POST /reservas/{sku}":
        sku = event["pathParameters"]["sku"]
        if sku not in products:
            return reply(404, "Produto desconhecido")
        try:
            result = table.update_item(
                Key={"sku": sku},
                UpdateExpression="SET estoque = if_not_exists(estoque, :total) - :um",
                ConditionExpression="attribute_not_exists(estoque) OR estoque >= :um",
                ExpressionAttributeValues={":total": 10, ":um": 1},
                ReturnValues="UPDATED_NEW")
        except ClientError as error:
            if error.response["Error"]["Code"] == "ConditionalCheckFailedException":
                return reply(409, "Produto esgotado")
            raise
        return reply(200, {"sku": sku, "estoque": int(result["Attributes"]["estoque"])})
    return reply(404, "Rota desconhecida")
