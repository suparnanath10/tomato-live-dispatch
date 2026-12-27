import time
import json
import hmac
import hashlib
import requests

SECRET = "whsec_aiopen_r2_test"

url = "http://127.0.0.1:8000/api/payments/webhook"

payload = {
    "id": "payment_test_001",
    "type": "payment.succeeded",
    "data": {
        "order_id": 2,
        "amount": 250
    }
}

raw_body = json.dumps(payload, separators=(",", ":")).encode()

timestamp = int(time.time())

signed_payload = str(timestamp).encode() + b"." + raw_body

signature = hmac.new(
    SECRET.encode(),
    signed_payload,
    hashlib.sha256
).hexdigest()

headers = {
    "Content-Type": "application/json",
    "X-Signature": f"t={timestamp},v1={signature}"
}

response = requests.post(
    url,
    data=raw_body,
    headers=headers
)

print("Status Code:", response.status_code)
print("Response:", response.json())