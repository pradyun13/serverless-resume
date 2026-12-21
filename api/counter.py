"""Visitor counter Lambda: atomically increments a DynamoDB counter."""
import json
import os

import boto3

TABLE = boto3.resource("dynamodb").Table(os.environ.get("TABLE_NAME", "visitor-count"))


def handler(event, context):
    resp = TABLE.update_item(
        Key={"id": "views"},
        UpdateExpression="ADD #c :one",
        ExpressionAttributeNames={"#c": "count"},
        ExpressionAttributeValues={":one": 1},
        ReturnValues="UPDATED_NEW",
    )
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({"count": int(resp["Attributes"]["count"])}),
    }
