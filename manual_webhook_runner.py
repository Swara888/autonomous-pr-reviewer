import hashlib
import hmac
import json
import os
import urllib.request
import urllib.error

from dotenv import load_dotenv

load_dotenv()

secret = os.getenv("WEBHOOK_SECRET")

if not secret:
    raise ValueError("WEBHOOK_SECRET is missing from .env")

# Sample Pull Request data
payload = {
    "action": "opened",
    "pull_request": {
        "title": "Fix login bug"
    }
}

# Convert JSON into bytes
payload_body = json.dumps(payload).encode("utf-8")

# Generate a valid GitHub-style signature
hash_object = hmac.new(
    secret.encode("utf-8"),
    msg=payload_body,
    digestmod=hashlib.sha256
)

valid_signature = "sha256=" + hash_object.hexdigest()


def send_webhook(signature):
    request = urllib.request.Request(
        "http://127.0.0.1:8000/webhook",
        data=payload_body,
        headers={
            "Content-Type": "application/json",
            "X-Hub-Signature-256": signature
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(request) as response:
            print("Status:", response.status)
            print("Response:", response.read().decode())

    except urllib.error.HTTPError as error:
        print("Status:", error.code)
        print("Response:", error.read().decode())


print("\nTEST 1: Valid signature")
send_webhook(valid_signature)

print("\nTEST 2: Invalid signature")
send_webhook("sha256=invalidsignature")