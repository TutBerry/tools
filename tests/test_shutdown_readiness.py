from django.test import Client

from tutberry import readiness


def test_draining_is_not_ready_but_remains_alive(tmp_path, monkeypatch):
    marker = tmp_path / "draining"
    marker.touch()
    monkeypatch.setattr(readiness, "DRAIN_FILE", marker)
    client = Client()
    response = client.get("/ready")
    assert response.status_code == 503
    assert response.json()["reason"] == "draining"
    assert client.get("/health").status_code == 200
