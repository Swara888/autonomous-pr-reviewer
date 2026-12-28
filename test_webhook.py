
import hashlib
import hmac
import json

from fastapi.testclient import TestClient
import main


client = TestClient(main.app)


#test 1

def test_valid_pull_request_webhook(monkeypatch):

    # Arrange: configure a test secret
    secret = "test-secret-123"
    monkeypatch.setenv("WEBHOOK_SECRET", secret)

    # Clear previous IDs to isolate this test
    main.processed_deliveries.clear()

    # Simulate a GitHub PR payload
    payload = {
        "action": "opened",
        "pull_request": {
            "title": "Test automated webhook"
        }
    }

    body = json.dumps(payload).encode("utf-8")

    # Generate a valid GitHub-style signature
    hash_object = hmac.new(
        secret.encode("utf-8"),
        msg=body,
        digestmod=hashlib.sha256
    )

    signature = "sha256=" + hash_object.hexdigest()

    # Act: send the simulated webhook
    response = client.post(
        "/webhook",
        content=body,
        headers={
            "x-hub-signature-256": signature,
            "x-github-event": "pull_request",
            "x-github-delivery": "test-delivery-001"
        }
    )

    # Assert: verify the result
    assert response.status_code == 202
    assert response.json()["pr_title"] == "Test automated webhook"


#test2


def test_invalid_signature(monkeypatch):

    secret = "test-secret-123"
    monkeypatch.setenv("WEBHOOK_SECRET", secret)

    payload = {
        "action": "opened",
        "pull_request": {
            "title": "Invalid signature test"
        }
    }

    body = json.dumps(payload).encode("utf-8")

    response = client.post(
        "/webhook",
        content=body,
        headers={
            "x-hub-signature-256": "sha256=invalidsignature",
            "x-github-event": "pull_request",
            "x-github-delivery": "test-delivery-002"
        }
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Request signatures didn't match!"


#test3

def test_missing_delivery_id(monkeypatch):

    secret = "test-secret-123"
    monkeypatch.setenv("WEBHOOK_SECRET", secret)

    payload = {
        "action": "opened",
        "pull_request": {
            "title": "Missing delivery ID test"
        }
    }

    body = json.dumps(payload).encode("utf-8")

    hash_object = hmac.new(
        secret.encode("utf-8"),
        msg=body,
        digestmod=hashlib.sha256
    )

    signature = "sha256=" + hash_object.hexdigest()

    response = client.post(
        "/webhook",
        content=body,
        headers={
            "x-hub-signature-256": signature,
            "x-github-event": "pull_request"
        }
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Missing GitHub delivery ID"


#test4


def test_duplicate_delivery(monkeypatch):

    secret = "test-secret-123"
    monkeypatch.setenv("WEBHOOK_SECRET", secret)

    main.processed_deliveries.clear()

    payload = {
        "action": "opened",
        "pull_request": {
            "title": "Duplicate delivery test"
        }
    }

    body = json.dumps(payload).encode("utf-8")

    hash_object = hmac.new(
        secret.encode("utf-8"),
        msg=body,
        digestmod=hashlib.sha256
    )

    signature = "sha256=" + hash_object.hexdigest()

    headers = {
        "x-hub-signature-256": signature,
        "x-github-event": "pull_request",
        "x-github-delivery": "duplicate-test-001"
    }

    # First delivery
    first_response = client.post(
        "/webhook",
        content=body,
        headers=headers
    )

    # Same delivery sent again
    second_response = client.post(
        "/webhook",
        content=body,
        headers=headers
    )

    assert first_response.status_code == 202
    assert second_response.status_code == 202

    assert first_response.json()["pr_title"] == "Duplicate delivery test"
    assert second_response.json()["message"] == "Duplicate delivery ignored"


#test5


def test_unsupported_event(monkeypatch):

    secret = "test-secret-123"
    monkeypatch.setenv("WEBHOOK_SECRET", secret)

    payload = {
        "action": "opened",
        "issue": {
            "title": "Test issue"
        }
    }

    body = json.dumps(payload).encode("utf-8")

    hash_object = hmac.new(
        secret.encode("utf-8"),
        msg=body,
        digestmod=hashlib.sha256
    )

    signature = "sha256=" + hash_object.hexdigest()

    response = client.post(
        "/webhook",
        content=body,
        headers={
            "x-hub-signature-256": signature,
            "x-github-event": "issues",
            "x-github-delivery": "unsupported-test-001"
        }
    )

    assert response.status_code == 202
    assert response.json()["message"] == "Event ignored"


#test6


def test_ping_event(monkeypatch):

    secret = "test-secret-123"
    monkeypatch.setenv("WEBHOOK_SECRET", secret)

    payload = {
        "zen": "Speak like a human"
    }

    body = json.dumps(payload).encode("utf-8")

    hash_object = hmac.new(
        secret.encode("utf-8"),
        msg=body,
        digestmod=hashlib.sha256
    )

    signature = "sha256=" + hash_object.hexdigest()

    response = client.post(
        "/webhook",
        content=body,
        headers={
            "x-hub-signature-256": signature,
            "x-github-event": "ping"
        }
    )

    assert response.status_code == 202
    assert response.json()["message"] == "Ping received"


