"""Side-effect-free CPU benchmark, not a payment-processing application."""
import hashlib
import json

DEFAULT_ROUNDS = 250_000
MAX_ROUNDS = 1_000_000


def lambda_handler(event, context):
    # Accept a direct Lambda event or an API Gateway proxy request.
    payload = event
    if isinstance(event, dict) and "body" in event:
        if event.get("isBase64Encoded"):
            return response(400, {"error": "Base64 payloads are not supported"})
        try:
            payload = json.loads(event["body"] or "{}")
        except (TypeError, ValueError):
            return response(400, {"error": "Invalid JSON body"})

    if not isinstance(payload, dict):
        return response(400, {"error": "Expected a JSON object"})
    rounds = payload.get("rounds", DEFAULT_ROUNDS)
    if type(rounds) is not int or not 1 <= rounds <= MAX_ROUNDS:
        return response(400, {"error": "rounds must be an integer from 1 to 1000000"})

    digest = b"lambda-power-tuning-lab"
    for _ in range(rounds):
        digest = hashlib.sha256(digest).digest()
    return response(200, {"rounds": rounds, "checksum": digest.hex()})


def response(status, payload):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(payload),
    }
