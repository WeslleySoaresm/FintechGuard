import json

from fastapi.testclient import TestClient

from main import app
from router import public_router


def test_home_exibe_landing_com_recursos_principais():
    with TestClient(app) as client:
        response = client.get("/")

    assert response.status_code == 200
    assert "Seu dinheiro." in response.text
    assert "Personalize o cartão" in response.text
    assert "ACESSO ANTECIPADO" in response.text
    assert "/static/css/landing.css" in response.text
    assert "/static/js/landing.js" in response.text


def test_telas_principais_usam_tema_compartilhado():
    with TestClient(app) as client:
        routes = ("/login", "/dashboard", "/agent", "/admin/login")

        for route in routes:
            response = client.get(route)
            assert response.status_code == 200
            assert "/static/css/platform-theme.css" in response.text


def test_dashboard_inclui_modulos_interativos_da_landing():
    with TestClient(app) as client:
        response = client.get("/dashboard")

    assert response.status_code == 200
    assert 'data-view-panel="overview"' in response.text
    assert 'data-view-panel="cards"' in response.text
    assert 'data-view-panel="activity"' in response.text
    assert 'data-view-panel="security"' in response.text
    assert 'data-view-panel="tickets"' in response.text
    assert 'id="accountCardNameInput"' in response.text
    assert 'id="exportActivityButton"' in response.text
    assert "MODO DEMONSTRAÇÃO" in response.text
    assert "DADOS FICTÍCIOS" in response.text


def test_dashboard_possui_paginas_reais_por_modulo():
    with TestClient(app) as client:
        expected_views = {
            "/dashboard": "overview",
            "/dashboard/cartoes": "cards",
            "/dashboard/atividades": "activity",
            "/dashboard/seguranca": "security",
            "/dashboard/tickets": "tickets",
        }

        for route, view in expected_views.items():
            response = client.get(route)
            assert response.status_code == 200
            assert f'data-view-panel="{view}"' in response.text
            assert f'data-dashboard-view="{view}"' in response.text
            assert 'aria-current="page"' in response.text

        assert client.get("/dashboard/rota-inexistente").status_code == 404


def test_acesso_antecipado_e_persistido_e_normalizado(monkeypatch, tmp_path):
    leads_file = tmp_path / "leads.json"
    monkeypatch.setattr(public_router, "LEADS_FILE", leads_file)

    with TestClient(app) as client:
        response = client.post(
            "/api/public/early-access",
            json={"name": "  Maria   Silva  ", "email": "MARIA@EXAMPLE.COM"},
        )

    assert response.status_code == 201
    assert "Cadastro confirmado" in response.json()["message"]

    stored_leads = json.loads(leads_file.read_text(encoding="utf-8"))
    assert stored_leads[0]["name"] == "Maria Silva"
    assert stored_leads[0]["email"] == "maria@example.com"


def test_acesso_antecipado_reconhece_email_duplicado(monkeypatch, tmp_path):
    leads_file = tmp_path / "leads.json"
    monkeypatch.setattr(public_router, "LEADS_FILE", leads_file)

    with TestClient(app) as client:
        first_response = client.post(
            "/api/public/early-access",
            json={"name": "João Costa", "email": "joao@example.com"},
        )
        duplicate_response = client.post(
            "/api/public/early-access",
            json={"name": "João Costa", "email": "JOAO@example.com"},
        )

    assert first_response.status_code == 201
    assert duplicate_response.status_code == 200
    assert "já está na lista" in duplicate_response.json()["message"]
    assert len(json.loads(leads_file.read_text(encoding="utf-8"))) == 1


def test_acesso_antecipado_rejeita_dados_invalidos(monkeypatch, tmp_path):
    monkeypatch.setattr(public_router, "LEADS_FILE", tmp_path / "leads.json")

    with TestClient(app) as client:
        response = client.post(
            "/api/public/early-access",
            json={"name": " ", "email": "email-invalido"},
        )

    assert response.status_code == 422
