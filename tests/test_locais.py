from datetime import datetime

import pytest

from app.models import Atividade, Curso, Local


def _criar_local_no_banco(db_session, nome="Auditório Principal", bloco="Bloco A", capacidade=120):
    local = Local(nome=nome, bloco=bloco, capacidade=capacidade)
    db_session.add(local)
    db_session.commit()
    return local


def test_listar_locais_vazio(client):
    resp = client.get("/api/locais")

    assert resp.status_code == 200
    assert resp.get_json() == []


def test_listar_locais_publico_com_registros(client, db_session):
    _criar_local_no_banco(db_session, nome="Auditório Principal", bloco="Bloco A", capacidade=120)
    _criar_local_no_banco(db_session, nome="Laboratório 01", bloco="Bloco B", capacidade=40)

    resp = client.get("/api/locais")

    assert resp.status_code == 200
    dados = resp.get_json()
    assert len(dados) == 2
    assert dados[0]["nome"] == "Auditório Principal"
    assert dados[0]["bloco"] == "Bloco A"
    assert dados[0]["capacidade"] == 120
    assert "id" in dados[0]
    assert "created_at" in dados[0]
    assert dados[1]["nome"] == "Laboratório 01"


def test_buscar_local_por_id_sucesso(client, db_session):
    local = _criar_local_no_banco(db_session, nome="Sala 101", bloco="Bloco C", capacidade=50)

    resp = client.get(f"/api/locais/{local.id}")

    assert resp.status_code == 200
    dados = resp.get_json()
    assert dados["id"] == local.id
    assert dados["nome"] == "Sala 101"
    assert dados["bloco"] == "Bloco C"
    assert dados["capacidade"] == 50
    assert dados["created_at"] is not None


def test_buscar_local_por_id_inexistente(client):
    resp = client.get("/api/locais/9999")

    assert resp.status_code == 404
    assert "erro" in resp.get_json()


def test_criar_local_sucesso(client, admin_token_headers):
    payload = {
        "nome": "Auditório Principal",
        "bloco": "Bloco A",
        "capacidade": 120,
    }

    resp = client.post("/api/locais", json=payload, headers=admin_token_headers)

    assert resp.status_code == 201
    dados = resp.get_json()
    assert dados["id"] is not None
    assert dados["nome"] == "Auditório Principal"
    assert dados["bloco"] == "Bloco A"
    assert dados["capacidade"] == 120
    assert dados["created_at"] is not None


def test_criar_local_sem_token(client):
    payload = {
        "nome": "Auditório Principal",
        "bloco": "Bloco A",
        "capacidade": 120,
    }

    resp = client.post("/api/locais", json=payload)

    assert resp.status_code == 401


def test_criar_local_campos_ausentes(client, admin_token_headers):
    resp = client.post("/api/locais", json={"nome": "Sala Sem Bloco"}, headers=admin_token_headers)

    assert resp.status_code == 400
    dados = resp.get_json()
    assert dados["erro"] == "Dados inválidos"
    assert "bloco" in dados["detalhes"]
    assert "capacidade" in dados["detalhes"]


@pytest.mark.parametrize("capacidade_invalida", [0, -10, 12.5, "50", True, None])
def test_criar_local_capacidade_invalida(client, admin_token_headers, capacidade_invalida):
    payload = {
        "nome": "Sala Capacidade Inválida",
        "bloco": "Bloco A",
        "capacidade": capacidade_invalida,
    }

    resp = client.post("/api/locais", json=payload, headers=admin_token_headers)

    assert resp.status_code == 400
    assert "capacidade" in resp.get_json()["detalhes"]


def test_criar_local_nome_ou_bloco_em_branco(client, admin_token_headers):
    payload = {
        "nome": "   ",
        "bloco": "",
        "capacidade": 30,
    }

    resp = client.post("/api/locais", json=payload, headers=admin_token_headers)

    assert resp.status_code == 400
    detalhes = resp.get_json()["detalhes"]
    assert "nome" in detalhes
    assert "bloco" in detalhes


def test_criar_local_nome_duplicado(client, db_session, admin_token_headers):
    _criar_local_no_banco(db_session, nome="Auditório Principal", bloco="Bloco A", capacidade=120)

    payload = {
        "nome": "Auditório Principal",
        "bloco": "Bloco B",
        "capacidade": 80,
    }

    resp = client.post("/api/locais", json=payload, headers=admin_token_headers)

    assert resp.status_code == 409
    assert "erro" in resp.get_json()


def test_atualizar_local_put_sucesso(client, db_session, admin_token_headers):
    local = _criar_local_no_banco(db_session, nome="Sala Antiga", bloco="Bloco A", capacidade=30)

    payload = {
        "nome": "Sala Renovada",
        "bloco": "Bloco D",
        "capacidade": 60,
    }
    resp = client.put(f"/api/locais/{local.id}", json=payload, headers=admin_token_headers)

    assert resp.status_code == 200
    dados = resp.get_json()
    assert dados["id"] == local.id
    assert dados["nome"] == "Sala Renovada"
    assert dados["bloco"] == "Bloco D"
    assert dados["capacidade"] == 60


def test_atualizar_local_put_mesmo_nome(client, db_session, admin_token_headers):
    local = _criar_local_no_banco(db_session, nome="Sala 201", bloco="Bloco A", capacidade=30)

    payload = {
        "nome": "Sala 201",
        "bloco": "Bloco B",
        "capacidade": 45,
    }
    resp = client.put(f"/api/locais/{local.id}", json=payload, headers=admin_token_headers)

    assert resp.status_code == 200
    dados = resp.get_json()
    assert dados["bloco"] == "Bloco B"
    assert dados["capacidade"] == 45


def test_atualizar_local_put_sem_token(client, db_session):
    local = _criar_local_no_banco(db_session)

    resp = client.put(
        f"/api/locais/{local.id}",
        json={"nome": "Novo Nome", "bloco": "Bloco B", "capacidade": 50},
    )

    assert resp.status_code == 401


def test_atualizar_local_put_inexistente(client, admin_token_headers):
    resp = client.put(
        "/api/locais/9999",
        json={"nome": "Novo Nome", "bloco": "Bloco B", "capacidade": 50},
        headers=admin_token_headers,
    )

    assert resp.status_code == 404


def test_atualizar_local_put_payload_invalido(client, db_session, admin_token_headers):
    local = _criar_local_no_banco(db_session)

    resp = client.put(
        f"/api/locais/{local.id}",
        json={"nome": "Incompleto", "capacidade": 0},
        headers=admin_token_headers,
    )

    assert resp.status_code == 400
    detalhes = resp.get_json()["detalhes"]
    assert "bloco" in detalhes
    assert "capacidade" in detalhes


def test_atualizar_local_put_nome_duplicado(client, db_session, admin_token_headers):
    local1 = _criar_local_no_banco(db_session, nome="Local Um", bloco="Bloco A", capacidade=40)
    _criar_local_no_banco(db_session, nome="Local Dois", bloco="Bloco B", capacidade=50)

    resp = client.put(
        f"/api/locais/{local1.id}",
        json={"nome": "Local Dois", "bloco": "Bloco A", "capacidade": 40},
        headers=admin_token_headers,
    )

    assert resp.status_code == 409


def test_atualizar_local_patch_sucesso(client, db_session, admin_token_headers):
    local = _criar_local_no_banco(db_session, nome="Laboratório 02", bloco="Bloco B", capacidade=30)

    resp = client.patch(
        f"/api/locais/{local.id}",
        json={"capacidade": 55},
        headers=admin_token_headers,
    )

    assert resp.status_code == 200
    dados = resp.get_json()
    assert dados["nome"] == "Laboratório 02"
    assert dados["bloco"] == "Bloco B"
    assert dados["capacidade"] == 55


def test_atualizar_local_patch_sem_token(client, db_session):
    local = _criar_local_no_banco(db_session)

    resp = client.patch(f"/api/locais/{local.id}", json={"capacidade": 70})

    assert resp.status_code == 401


def test_atualizar_local_patch_inexistente(client, admin_token_headers):
    resp = client.patch(
        "/api/locais/9999",
        json={"capacidade": 70},
        headers=admin_token_headers,
    )

    assert resp.status_code == 404


def test_atualizar_local_patch_payload_vazio_ou_invalido(client, db_session, admin_token_headers):
    local = _criar_local_no_banco(db_session)

    resp_vazio = client.patch(f"/api/locais/{local.id}", json={}, headers=admin_token_headers)
    assert resp_vazio.status_code == 400

    resp_invalido = client.patch(
        f"/api/locais/{local.id}",
        json={"capacidade": -5},
        headers=admin_token_headers,
    )
    assert resp_invalido.status_code == 400


def test_atualizar_local_patch_nome_duplicado(client, db_session, admin_token_headers):
    local1 = _criar_local_no_banco(db_session, nome="Sala Alpha", bloco="Bloco A", capacidade=25)
    _criar_local_no_banco(db_session, nome="Sala Beta", bloco="Bloco B", capacidade=35)

    resp = client.patch(
        f"/api/locais/{local1.id}",
        json={"nome": "Sala Beta"},
        headers=admin_token_headers,
    )

    assert resp.status_code == 409


def test_deletar_local_sucesso(client, db_session, admin_token_headers):
    local = _criar_local_no_banco(db_session, nome="Sala Temporária", bloco="Bloco C", capacidade=20)

    resp = client.delete(f"/api/locais/{local.id}", headers=admin_token_headers)

    assert resp.status_code == 200
    assert "mensagem" in resp.get_json()
    assert client.get(f"/api/locais/{local.id}").status_code == 404


def test_deletar_local_sem_token(client, db_session):
    local = _criar_local_no_banco(db_session)

    resp = client.delete(f"/api/locais/{local.id}")

    assert resp.status_code == 401


def test_deletar_local_inexistente(client, admin_token_headers):
    resp = client.delete("/api/locais/9999", headers=admin_token_headers)

    assert resp.status_code == 404


def test_deletar_local_vinculado_a_atividade_retorna_409(client, db_session, admin_token_headers):
    curso = Curso(
        nome="Sistemas de Informação",
        modalidade="presencial",
        turno="noturno",
        coordenador="Coordenação SI",
    )
    local = Local(nome="Auditório Ocupado", bloco="Bloco A", capacidade=100)
    db_session.add_all([curso, local])
    db_session.commit()

    atividade = Atividade(
        titulo="Palestra de Abertura",
        tipo="palestra",
        data_hora_inicio=datetime(2026, 12, 15, 19, 0, 0),
        data_hora_fim=datetime(2026, 12, 15, 20, 30, 0),
        vagas=80,
        curso_id=curso.id,
        local_id=local.id,
    )
    db_session.add(atividade)
    db_session.commit()

    resp = client.delete(f"/api/locais/{local.id}", headers=admin_token_headers)

    assert resp.status_code == 409
    assert "erro" in resp.get_json()
    assert client.get(f"/api/locais/{local.id}").status_code == 200


def test_documentacao_swagger_locais(client):
    resp_ui = client.get("/apidocs/")
    assert resp_ui.status_code == 200

    resp_spec = client.get("/apispec_1.json")
    assert resp_spec.status_code == 200

    paths = resp_spec.get_json()["paths"]
    assert "/api/locais" in paths
    assert "get" in paths["/api/locais"]
    assert "post" in paths["/api/locais"]

    assert "/api/locais/{local_id}" in paths
    assert "get" in paths["/api/locais/{local_id}"]
    assert "put" in paths["/api/locais/{local_id}"]
    assert "patch" in paths["/api/locais/{local_id}"]
    assert "delete" in paths["/api/locais/{local_id}"]
