"""CORS des ateliers : liste d'origines explicite (labs/commun/cors.py), jamais `*`."""
import ast
from pathlib import Path

import pytest

from labs.commun.cors import PORTS_VITE, VARIABLE, configurer_cors, origines_autorisees

RACINE = Path(__file__).resolve().parents[1]
DEFAUTS_8001 = [
    "http://127.0.0.1:8001", "http://localhost:8001",
    "http://127.0.0.1:5173", "http://localhost:5173",
    "http://127.0.0.1:4173", "http://localhost:4173",
]


# ── Origines : fonctions pures ──

def test_defauts_8001_avec_vite():
    assert origines_autorisees(8001, PORTS_VITE, env="") == DEFAUTS_8001


def test_jamais_etoile():
    assert "*" not in origines_autorisees(8001, PORTS_VITE, env="*")


def test_env_virgules_et_espaces():
    res = origines_autorisees(8001, env="http://a.fr:1, https://b.fr:2\thttp://c.fr:3\nhttp://d.fr")
    assert res[2:] == ["http://a.fr:1", "https://b.fr:2", "http://c.fr:3", "http://d.fr"]


def test_env_slash_final_et_doublon():
    res = origines_autorisees(8001, env="http://localhost:8001/,http://x.fr/,http://x.fr")
    assert res == ["http://127.0.0.1:8001", "http://localhost:8001", "http://x.fr"]


def test_origine_reseau_local_acceptee():
    res = origines_autorisees(8001, PORTS_VITE, env="http://192.168.1.20:5173")
    assert res[-1] == "http://192.168.1.20:5173"


@pytest.mark.parametrize("mauvais", ["*", "https://*.exemple.fr", "ftp://x", "http://a/b", "null"])
def test_env_entree_rejetee(mauvais):
    with pytest.warns(UserWarning, match="origine ignorée"):
        res = origines_autorisees(8001, env=mauvais)
    assert res == ["http://127.0.0.1:8001", "http://localhost:8001"]


def test_env_vide_sans_avertissement(recwarn):
    assert origines_autorisees(8001, env="") == ["http://127.0.0.1:8001", "http://localhost:8001"]
    assert not recwarn.list


def test_env_variable_d_environnement(monkeypatch):
    monkeypatch.setenv(VARIABLE, "https://atelier.exemple.fr")
    assert origines_autorisees(8001)[-1] == "https://atelier.exemple.fr"


# ── Statique : plus aucun CORS large dans labs/ ──

def _fichiers_labs():
    for f in (RACINE / "labs").rglob("*.py"):
        if not {"node_modules", "dist"} & set(f.parts):
            yield f


def _litteral_avec_etoile(noeud):
    if isinstance(noeud, ast.Constant):
        return isinstance(noeud.value, str) and "*" in noeud.value
    if isinstance(noeud, (ast.List, ast.Tuple, ast.Set)):
        return any(_litteral_avec_etoile(e) for e in noeud.elts)
    return False


def test_labs_sans_cors_large():
    autorise = (RACINE / "labs" / "commun" / "cors.py").resolve()
    problemes = []
    for f in _fichiers_labs():
        rel = f.relative_to(RACINE).as_posix()
        arbre = ast.parse(f.read_text(encoding="utf-8"), filename=rel)
        for n in ast.walk(arbre):
            if isinstance(n, ast.keyword):
                if n.arg == "allow_origin_regex":
                    problemes.append(f"{rel}:{n.value.lineno} allow_origin_regex")
                elif n.arg == "allow_origins" and _litteral_avec_etoile(n.value):
                    problemes.append(f"{rel}:{n.value.lineno} allow_origins avec *")
            utilise = (
                (isinstance(n, ast.Name) and n.id == "CORSMiddleware")
                or (isinstance(n, ast.Attribute) and n.attr == "CORSMiddleware")
                or (isinstance(n, ast.alias) and n.name.split(".")[-1] == "CORSMiddleware")
            )
            if utilise and f.resolve() != autorise:
                problemes.append(f"{rel}:{getattr(n, 'lineno', '?')} CORSMiddleware hors labs/commun/cors.py")
    assert not problemes, "\n".join(problemes)


# ── Middleware réel (nécessite fastapi et httpx) ──

@pytest.fixture
def client(monkeypatch):
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    monkeypatch.delenv(VARIABLE, raising=False)
    app = FastAPI()
    configurer_cors(app, 8001, PORTS_VITE)

    @app.get("/api/ping")
    def ping_get():
        return {"ok": True}

    @app.post("/api/ping")
    def ping_post():
        return {"ok": True}

    return TestClient(app)


def test_get_origine_autorisee(client):
    r = client.get("/api/ping", headers={"Origin": "http://localhost:5173"})
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert "access-control-allow-credentials" not in r.headers


def test_get_origine_refusee(client):
    r = client.get("/api/ping", headers={"Origin": "https://evil.example"})
    assert r.status_code == 200
    assert "access-control-allow-origin" not in r.headers


def _preflight(client, origine):
    return client.options("/api/ping", headers={
        "Origin": origine,
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type",
    })


def test_preflight_autorise(client):
    r = _preflight(client, "http://127.0.0.1:8001")
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == "http://127.0.0.1:8001"


def test_preflight_refuse(client):
    assert _preflight(client, "https://evil.example").status_code == 400
