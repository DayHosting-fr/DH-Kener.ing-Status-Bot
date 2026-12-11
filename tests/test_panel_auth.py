from fastapi.testclient import TestClient

import dashboard.main as dashboard
from utils.config import charger
from utils.database import Database


def test_toutes_les_routes_api_staff_refusent_sans_session():
    client = TestClient(dashboard.app)
    for route in dashboard.app.routes:
        if not route.path.startswith("/api/") or route.path.startswith("/api/agent/"):
            continue
        chemin = route.path.replace("{identifiant}", "1")
        reponse = client.request(next(iter(route.methods - {"HEAD", "OPTIONS"})), chemin)
        assert reponse.status_code == 401, chemin


def test_agent_refuse_sans_mauvais_jeton_et_les_anciennes_routes_absentes(tmp_path, monkeypatch):
    monkeypatch.setattr(Database, "_use_sqlite", True)
    monkeypatch.setattr(Database, "_sqlite_db_path", str(tmp_path / "panel.sqlite"))
    monkeypatch.setitem(charger()["PANEL"], "JETON_AGENT", "jeton-de-test-assez-long-1234")
    client = TestClient(dashboard.app)
    assert client.get("/api/agent/publications").status_code == 401
    assert client.get("/api/agent/publications", headers={"Authorization": "Bearer faux"}).status_code == 401
    assert client.get("/api/agent/publications", headers={"Authorization": "Bearer jeton-de-test-assez-long-1234"}).status_code == 200
    assert client.post("/api/agent/images", headers={"Authorization": "Bearer jeton-de-test-assez-long-1234"},
                       files={"image": ("faux.txt", b"pas un png", "text/plain")}).status_code == 400
    assert "/api/embeds/send" not in {route.path for route in dashboard.app.routes}
    assert not any(route.path.startswith("/api/announcements") for route in dashboard.app.routes)


def test_oauth_state_est_obligatoire_et_la_page_refus_echappe_le_pseudo():
    client = TestClient(dashboard.app)
    assert "state=" in client.get("/login", follow_redirects=False).headers["location"]
    assert client.get("/callback?code=faux&state=autre", follow_redirects=False).status_code == 307
    from dashboard.auth import page_refus
    assert "<script>" not in page_refus({"username": "<script>", "id": "1"})


def test_page_publications_demande_une_connexion():
    client = TestClient(dashboard.app)
    reponse = client.get("/publications", follow_redirects=False)
    assert reponse.status_code in (302, 307) and reponse.headers["location"] == "/login"


def test_jeton_agent_par_defaut_refuse(monkeypatch):
    monkeypatch.setitem(charger()["PANEL"], "JETON_AGENT", "A_REMPLIR")
    client = TestClient(dashboard.app)
    assert client.get("/api/agent/publications", headers={"Authorization": "Bearer A_REMPLIR"}).status_code == 401
