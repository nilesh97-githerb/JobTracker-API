from datetime import date, timedelta
import pytest
from fastapi.testclient import TestClient
from app.main import create_app


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(f"sqlite:///{tmp_path / 'test.db'}")) as client:
        yield client


def make(client, company="Example Labs", role="Backend Intern", **kwargs):
    return client.post("/applications", json={"company": company, "role": role, **kwargs})


def test_health_dashboard_docs(client):
    assert client.get("/health").json() == {"status": "ok"}
    assert "JobTracker" in client.get("/").text
    assert client.get("/docs").status_code == 200
    assert "/applications" in client.get("/openapi.json").json()["paths"]


def test_create_get(client):
    result = make(client, source_url="https://example.com/jobs", status="applied", notes="Fictional example")
    assert result.status_code == 201
    app = result.json()
    assert result.headers["location"] == f"/applications/{app['id']}"
    assert client.get(result.headers["location"]).json() == app
    assert app["status"] == "applied" and not app["archived"]


@pytest.mark.parametrize("invalid", [{"company": "   ", "role": "Dev"}, {"company":"Acme","role":"Dev","status":"nonsense"},{"company":"Acme","role":"Dev","source_url":"javascript:alert(1)"},{"company":"Acme","role":"Dev","id":1},{"company":"Acme","role":"Dev","deadline":"yesterday"}])
def test_reject_invalid_create(client, invalid):
    assert client.post("/applications", json=invalid).status_code == 422


def test_duplicate_case_and_spacing(client):
    assert make(client).status_code == 201
    assert make(client, "  EXAMPLE  LABS ", "BACKEND INTERN").status_code == 409
    assert make(client, role="QA Intern").status_code == 201
    assert client.get("/applications").json()["total"] == 2


def test_patch_and_clear_nullable(client):
    aid = make(client, notes="before").json()["id"]
    result = client.patch(f"/applications/{aid}", json={"status":"interview","notes":None})
    assert result.status_code == 200 and result.json()["notes"] is None
    assert result.json()["company"] == "Example Labs"
    assert result.json()["status"] == "interview"
    assert client.patch(f"/applications/{aid}", json={"company":None}).status_code == 422


def test_duplicate_patch_rolls_back(client):
    aid = make(client).json()["id"]
    bid = make(client, role="QA Intern").json()["id"]
    assert client.patch(f"/applications/{bid}", json={"role":"backend intern"}).status_code == 409
    assert client.get(f"/applications/{bid}").json()["role"] == "QA Intern"
    assert client.get(f"/applications/{aid}").status_code == 200


def test_filters_search_pagination(client):
    make(client, "Example Labs", "Backend Intern", status="interview")
    make(client, "Sample Inc", "Python Developer", status="applied")
    make(client, "Sample Inc", "Backend Developer", status="applied")
    assert client.get("/applications?search=sample&status=applied").json()["total"] == 2
    assert client.get("/applications?search=BACKEND").json()["total"] == 2
    assert client.get("/applications?search=%25").json()["total"] == 0
    page = client.get("/applications?limit=1&offset=1").json()
    assert page["total"] == 3 and len(page["items"]) == 1
    assert client.get("/applications?limit=0").status_code == 422


def test_archive_restore(client):
    aid = make(client).json()["id"]
    assert client.post(f"/applications/{aid}/archive").json()["archived"]
    assert client.get("/applications").json()["total"] == 0
    assert client.get("/applications?archived=true").json()["total"] == 1
    assert client.patch(f"/applications/{aid}", json={"status":"offer"}).status_code == 409
    assert not client.post(f"/applications/{aid}/restore").json()["archived"]
    assert client.get("/applications").json()["total"] == 1


def test_summary_counts_and_due(client):
    today=date.today(); tomorrow=today+timedelta(days=1)
    make(client, "Alpha", "A", status="interview", follow_up_date=str(today))
    make(client, "Beta", "B", status="rejected", follow_up_date=str(today))
    make(client, "Gamma", "C", status="applied", follow_up_date=str(tomorrow))
    aid = make(client, "Delta", "D", status="offer", follow_up_date=str(today)).json()["id"]
    client.post(f"/applications/{aid}/archive")
    summary = client.get("/summary").json()
    assert summary["total_active"] == 3 and summary["total_archived"] == 1
    assert summary["by_status"]["interview"] == 1
    assert summary["by_status"]["offer"] == 0
    assert summary["follow_ups_due"] == 1


def test_missing_application(client):
    assert client.get("/applications/999").status_code == 404
    assert client.patch("/applications/999", json={"status":"offer"}).status_code == 404


def test_persistence_across_restart(tmp_path):
    url = f"sqlite:///{tmp_path / 'persistent.db'}"
    with TestClient(create_app(url)) as client:
        aid = make(client).json()["id"]
    with TestClient(create_app(url)) as client:
        assert client.get(f"/applications/{aid}").json()["company"] == "Example Labs"
