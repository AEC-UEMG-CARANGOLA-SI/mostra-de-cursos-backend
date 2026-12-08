from datetime import datetime

from app.models import Atividade, Curso, Inscricao, Local, Visitante


def _criar_visitante_payload(**overrides):
    payload = {
        "nome": "Maria Oliveira",
        "email": "maria@escola.mg.gov.br",
        "escola_origem": "E.E. Melo Viana",
        "consentimento_lgpd": True,
    }
    payload.update(overrides)
    return payload


def test_criar_visitante_sucesso_preenche_data_consentimento(client):
    resp = client.post("/api/visitantes", json=_criar_visitante_payload())

    assert resp.status_code == 201
    body = resp.get_json()
    assert body["id"] is not None
    assert body["nome"] == "Maria Oliveira"
    assert body["email"] == "maria@escola.mg.gov.br"
    assert body["escola_origem"] == "E.E. Melo Viana"
    assert body["consentimento_lgpd"] is True
    assert body["data_consentimento"] is not None


def test_criar_visitante_sem_escola_origem_opcional(client):
    payload = {
        "nome": "João Santos",
        "email": "joao@escola.mg.gov.br",
        "consentimento_lgpd": True,
    }
    resp = client.post("/api/visitantes", json=payload)

    assert resp.status_code == 201
    body = resp.get_json()
    assert body["escola_origem"] is None
    assert body["consentimento_lgpd"] is True
    assert body["data_consentimento"] is not None


def test_criar_visitante_consentimento_false_retorna_400(client):
    resp = client.post(
        "/api/visitantes",
        json=_criar_visitante_payload(consentimento_lgpd=False),
    )

    assert resp.status_code == 400
    body = resp.get_json()
    assert "consentimento_lgpd" in body["detalhes"]


def test_criar_visitante_sem_consentimento_retorna_400(client):
    payload = _criar_visitante_payload()
    payload.pop("consentimento_lgpd")

    resp = client.post("/api/visitantes", json=payload)

    assert resp.status_code == 400
    body = resp.get_json()
    assert "consentimento_lgpd" in body["detalhes"]


def test_criar_visitante_dados_invalidos_retorna_400(client):
    resp = client.post(
        "/api/visitantes",
        json=_criar_visitante_payload(nome="", email="email-invalido"),
    )

    assert resp.status_code == 400
    body = resp.get_json()
    assert "nome" in body["detalhes"]
    assert "email" in body["detalhes"]


def test_criar_visitante_email_duplicado_retorna_409(client):
    payload = _criar_visitante_payload()
    resp1 = client.post("/api/visitantes", json=payload)
    assert resp1.status_code == 201

    resp2 = client.post("/api/visitantes", json=payload)
    assert resp2.status_code == 409


def test_rotas_protegidas_sem_token_retornam_401(client):
    criado = client.post("/api/visitantes", json=_criar_visitante_payload()).get_json()
    vid = criado["id"]

    assert client.get("/api/visitantes").status_code == 401
    assert client.get(f"/api/visitantes/{vid}").status_code == 401
    assert (
        client.put(f"/api/visitantes/{vid}", json=_criar_visitante_payload()).status_code
        == 401
    )
    assert (
        client.patch(f"/api/visitantes/{vid}", json={"nome": "Outro"}).status_code == 401
    )
    assert client.delete(f"/api/visitantes/{vid}").status_code == 401


def test_listar_visitantes_com_jwt_retorna_200(client, admin_token_headers):
    client.post(
        "/api/visitantes",
        json=_criar_visitante_payload(email="v1@escola.mg.gov.br"),
    )
    client.post(
        "/api/visitantes",
        json=_criar_visitante_payload(nome="Pedro", email="v2@escola.mg.gov.br"),
    )

    resp = client.get("/api/visitantes", headers=admin_token_headers)

    assert resp.status_code == 200
    body = resp.get_json()
    assert isinstance(body, list)
    assert len(body) == 2
    emails = [v["email"] for v in body]
    assert "v1@escola.mg.gov.br" in emails
    assert "v2@escola.mg.gov.br" in emails


def test_obter_visitante_por_id_sucesso_e_404(client, admin_token_headers):
    criado = client.post("/api/visitantes", json=_criar_visitante_payload()).get_json()

    resp = client.get(
        f"/api/visitantes/{criado['id']}", headers=admin_token_headers
    )
    assert resp.status_code == 200
    assert resp.get_json()["email"] == "maria@escola.mg.gov.br"

    resp_404 = client.get("/api/visitantes/9999", headers=admin_token_headers)
    assert resp_404.status_code == 404


def test_atualizar_visitante_put_sucesso_e_validacoes(client, admin_token_headers):
    v1 = client.post(
        "/api/visitantes",
        json=_criar_visitante_payload(email="v1@escola.mg.gov.br"),
    ).get_json()
    client.post(
        "/api/visitantes",
        json=_criar_visitante_payload(nome="Outro", email="v2@escola.mg.gov.br"),
    )

    # Atualização completa mantendo e-mail próprio
    resp = client.put(
        f"/api/visitantes/{v1['id']}",
        json={
            "nome": "Maria Atualizada",
            "email": "v1@escola.mg.gov.br",
            "escola_origem": "E.E. Nova",
        },
        headers=admin_token_headers,
    )
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["nome"] == "Maria Atualizada"
    assert body["escola_origem"] == "E.E. Nova"

    # E-mail duplicado de outro visitante -> 409
    resp_409 = client.put(
        f"/api/visitantes/{v1['id']}",
        json={
            "nome": "Maria Atualizada",
            "email": "v2@escola.mg.gov.br",
        },
        headers=admin_token_headers,
    )
    assert resp_409.status_code == 409

    # Dados inválidos -> 400
    resp_400 = client.put(
        f"/api/visitantes/{v1['id']}",
        json={"nome": "Maria", "email": "invalido"},
        headers=admin_token_headers,
    )
    assert resp_400.status_code == 400

    # Visitante inexistente -> 404
    resp_404 = client.put(
        "/api/visitantes/9999",
        json={"nome": "Inexistente", "email": "naoexiste@escola.mg.gov.br"},
        headers=admin_token_headers,
    )
    assert resp_404.status_code == 404


def test_atualizar_visitante_patch_sucesso_e_erros(client, admin_token_headers):
    v1 = client.post(
        "/api/visitantes",
        json=_criar_visitante_payload(email="p1@escola.mg.gov.br"),
    ).get_json()
    client.post(
        "/api/visitantes",
        json=_criar_visitante_payload(nome="Outro", email="p2@escola.mg.gov.br"),
    )

    resp = client.patch(
        f"/api/visitantes/{v1['id']}",
        json={"escola_origem": "Instituto Federal"},
        headers=admin_token_headers,
    )
    assert resp.status_code == 200
    assert resp.get_json()["escola_origem"] == "Instituto Federal"
    assert resp.get_json()["nome"] == "Maria Oliveira"

    # Payload vazio -> 400
    resp_vazio = client.patch(
        f"/api/visitantes/{v1['id']}",
        json={},
        headers=admin_token_headers,
    )
    assert resp_vazio.status_code == 400

    # Tentativa de revogar consentimento via PATCH -> 400
    resp_lgpd = client.patch(
        f"/api/visitantes/{v1['id']}",
        json={"consentimento_lgpd": False},
        headers=admin_token_headers,
    )
    assert resp_lgpd.status_code == 400

    # Conflito de e-mail -> 409
    resp_409 = client.patch(
        f"/api/visitantes/{v1['id']}",
        json={"email": "p2@escola.mg.gov.br"},
        headers=admin_token_headers,
    )
    assert resp_409.status_code == 409

    # Inexistente -> 404
    resp_404 = client.patch(
        "/api/visitantes/9999",
        json={"nome": "Inexistente"},
        headers=admin_token_headers,
    )
    assert resp_404.status_code == 404


def test_deletar_visitante_remove_inscricoes_cascata_lgpd(
    client, db_session, admin_token_headers
):
    criado = client.post("/api/visitantes", json=_criar_visitante_payload()).get_json()
    vid = criado["id"]

    curso = Curso(
        nome="Sistemas de Informação",
        modalidade="presencial",
        turno="noturno",
        coordenador="Coordenação SI",
    )
    local = Local(nome="Auditório", bloco="Bloco A", capacidade=100)
    db_session.add_all([curso, local])
    db_session.commit()

    atividade = Atividade(
        titulo="Oficina Python",
        tipo="oficina",
        data_hora_inicio=datetime(2026, 12, 15, 19, 0, 0),
        data_hora_fim=datetime(2026, 12, 15, 21, 0, 0),
        vagas=30,
        curso_id=curso.id,
        local_id=local.id,
    )
    db_session.add(atividade)
    db_session.commit()

    inscricao = Inscricao(visitante_id=vid, atividade_id=atividade.id, presente=False)
    db_session.add(inscricao)
    db_session.commit()
    inscricao_id = inscricao.id

    resp = client.delete(f"/api/visitantes/{vid}", headers=admin_token_headers)
    assert resp.status_code == 200

    assert db_session.get(Visitante, vid) is None
    assert db_session.get(Inscricao, inscricao_id) is None

    # Excluir novamente retorna 404
    resp_404 = client.delete(f"/api/visitantes/{vid}", headers=admin_token_headers)
    assert resp_404.status_code == 404


def test_swagger_documenta_rotas_visitantes(client):
    resp = client.get("/apispec_1.json")
    assert resp.status_code == 200

    spec = resp.get_json()
    paths = spec["paths"]
    assert "/api/visitantes" in paths
    assert "get" in paths["/api/visitantes"]
    assert "post" in paths["/api/visitantes"]

    assert "/api/visitantes/{visitante_id}" in paths
    assert "get" in paths["/api/visitantes/{visitante_id}"]
    assert "put" in paths["/api/visitantes/{visitante_id}"]
    assert "patch" in paths["/api/visitantes/{visitante_id}"]
    assert "delete" in paths["/api/visitantes/{visitante_id}"]
