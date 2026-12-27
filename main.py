import hashlib
import hmac
import os
import json

from dotenv import load_dotenv
from fastapi import FastAPI, Request, HTTPException
load_dotenv()

app = FastAPI()

processed_deliveries = set()


def verify_signature(payload_body, secret_token, signature_header):
    if not signature_header:
        raise HTTPException(
            status_code=403,
            detail="Signature header is missing!"
        )

    hash_object = hmac.new(
        secret_token.encode("utf-8"),
        msg=payload_body,
        digestmod=hashlib.sha256
    )

    expected_signature = "sha256=" + hash_object.hexdigest()

    if not hmac.compare_digest(expected_signature, signature_header):
        raise HTTPException(
            status_code=403,
            detail="Request signatures didn't match!"
        )

    return True


@app.get("/")
def health_check():
    return {
        "status": "Server is running!",
        "project": "Autonomous PR Reviewer"
    }


@app.post("/webhook", status_code=202)
async def receive_webhook(request: Request):

    payload_body = await request.body()

    signature_header = request.headers.get("x-hub-signature-256")

    secret_token = os.getenv("WEBHOOK_SECRET")

    if not secret_token:
        raise HTTPException(
            status_code=500,
            detail="Webhook secret is not configured"
        )

    verify_signature(
        payload_body,
        secret_token,
        signature_header
    )

    try:
        payload = json.loads(payload_body)
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=400,
            detail="Invalid JSON"
        )

    event_type = request.headers.get("x-github-event")
    delivery_id = request.headers.get("x-github-delivery")

    if event_type == "ping":
        print("GitHub webhook connection verified!")
        return {"message": "Ping received"}

    if event_type != "pull_request":
        print(f"Ignoring event: {event_type}")
        return {"message": "Event ignored"}

    if not delivery_id:
        raise HTTPException(
            status_code=400,
            detail="Missing GitHub delivery ID"
    )

    if delivery_id in processed_deliveries:
        print(f"Duplicate delivery ignored: {delivery_id}")
        return {"message": "Duplicate delivery ignored"}

    processed_deliveries.add(delivery_id)

    action = payload.get("action")
    pr_title = payload.get("pull_request", {}).get(
        "title", "No title found"
    )

    print(f"Event: {event_type}")
    print(f"Action: {action}")
    print(f"Delivery ID: {delivery_id}")
    print(f"New Pull Request Received: {pr_title}")


    return {
    "message": "Pull request webhook received",
    "event": event_type,
    "action": action,
    "pr_title": pr_title,
    "delivery_id": delivery_id
}