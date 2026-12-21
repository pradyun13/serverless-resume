import os
import sys

import boto3
from moto import mock_aws

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "api"))
os.environ.update(AWS_DEFAULT_REGION="us-east-1", TABLE_NAME="visitor-count",
                  AWS_ACCESS_KEY_ID="x", AWS_SECRET_ACCESS_KEY="x")


@mock_aws
def test_counter_increments():
    ddb = boto3.resource("dynamodb")
    ddb.create_table(
        TableName="visitor-count",
        KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "id", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )
    import importlib, counter
    importlib.reload(counter)
    assert '"count": 1' in counter.handler({}, None)["body"]
    assert '"count": 2' in counter.handler({}, None)["body"]
