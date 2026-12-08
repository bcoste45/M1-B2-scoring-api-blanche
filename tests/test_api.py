"""M1-B2 — API tests.

At least 3 API tests are required (health, predict valid, predict invalid).
Optional: an /info test, an out-of-bounds test (e.g. negative loan_amnt).
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


def test_health_returns_ok(client: TestClient) -> None:
    """/health returns 200 and the expected status."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_predict_valid_payload(client: TestClient, valid_payload: dict) -> None:
    """/predict returns 200 with a well-formed response on valid input.
    """
    response = client.post("/predict", json=valid_payload)
    assert response.status_code == 200
    data = response.json()
    assert data["prediction"] in (0, 1)
    assert 0.0 <= data["probability"] <= 1.0
    assert "request_id" in data
    assert "model_version" in data


def test_predict_missing_field_returns_422(
    client: TestClient, valid_payload: dict
) -> None:
    """/predict returns 422 on missing required field.
    """
    invalid = {k: v for k, v in valid_payload.items() if k != "loan_amnt"}
    response = client.post("/predict", json=invalid)
    assert response.status_code == 422
    assert "loan_amnt" in response.text

def test_predict_wrong_type_field_422(client: TestClient, valid_payload: dict)->None:
    """/predict return 422 on wrong type field."""
    valid_payload["loan_amnt"] = "abc"
    response = client.post("/predict", json=valid_payload)    
    assert response.status_code == 422
    assert "loan_amnt" in response.text


def test_info_ok(client: TestClient) ->None:
    """/info returns 200 and 5 required keys and api_version."""
    response = client.get("/info")
    assert response.status_code == 200
    data = response.json()
    assert data["model_version"] != None
    assert data["created_at"] != None
    assert data["sklearn_version"] != None
    assert data["dataset_sha256"] != None
    assert data["metrics_holdout"] != None
    assert data["api_version"] != None
