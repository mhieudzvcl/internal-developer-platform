from fastapi.testclient import TestClient

from app.main import app, state

client = TestClient(app)


def test_healthz_and_readyz():
    state.ready = True
    resp = client.get("/healthz")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
    assert resp.json()["service"] == "${{ values.service_name }}"

    resp = client.get("/readyz")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ready"

    state.ready = False
    try:
        resp = client.get("/readyz")
        assert resp.status_code == 503
        assert resp.json()["status"] == "not_ready"
    finally:
        state.ready = True


def test_info_and_traceparent_propagation():
    incoming = "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"
    resp = client.get("/api/v1/info", headers={"traceparent": incoming})
    assert resp.status_code == 200
    assert resp.headers["traceparent"] == incoming
    data = resp.json()
    assert data["service"] == "${{ values.service_name }}"
    assert data["owner"] == "${{ values.owner }}"
    assert data["cost_center"] == "${{ values.cost_center }}"


def test_prometheus_metrics():
    client.get("/api/v1/info")
    resp = client.get("/metrics")
    assert resp.status_code == 200
    body = resp.text
    assert "service_info{" in body
    assert "http_requests_total{" in body
    assert "http_request_duration_seconds_sum{" in body
