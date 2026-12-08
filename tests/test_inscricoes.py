from datetime import datetime

from app.models import Atividade, Curso, Inscricao, Local, Visitante


def _criar_curso(db_session, nome="Sistemas de Informação"):
    curso = Curso(
        nome=nome,
        modalidade="presencial",
        turno="noturno",
        coordenador="Coordenação SI",
        descricao="Bacharelado em Sistemas de Informação.",
    )
    db_session.add(curso)
    db_session.commit()
    return curso


def _criar_local(db_session, nome="Auditório Principal", capacidade=100):
    local = Local(nome=nome, bloco="Bloco A", capacidade=capacidade)
    db_session.add(local)
    db_session.commit()
    return local


def _criar_visitante(
    db_session,
    nome="Maria Oliveira",
    email="maria@example.com",
    escola_origem="Escola Estadual",
):
    visitante = Visitante(
        nome=nome,
        email=email,
        escola_origem=escola_origem,
        consentimento_lgpd=True,
    )
    db_session.add(visitante)
    db_session.commit()
    return visitante


def _criar_atividade(
    db_session,
    curso,
    local,
    titulo="Oficina de Python",
    vagas=10,
):
    atividade = Atividade(
        titulo=titulo,
        tipo="oficina",
        data_hora_inicio=datetime(2026, 12, 15, 14, 0, 0),
        data_hora_fim=datetime(2026, 12, 15, 16, 0, 0),
        vagas=vagas,
        curso_id=curso.id,
        local_id=local.id,
    )
    db_session.add(atividade)
    db_session.commit()
    return atividade


def _criar_cenario_base(db_session, vagas=10):
    curso = _criar_curso(db_session)
    local = _criar_local(db_session)
    visitante = _criar_visitante(db_session)
    atividade = _criar_atividade(db_session, curso, local, vagas=vagas)
    return curso, local, visitante, atividade


def _criar_inscricao(db_session, visitante, atividade, presente=False):
    inscricao = Inscricao(
        visitante_id=visitante.id,
        atividade_id=atividade.id,
        presente=presente,
    )
    db_session.add(inscricao)
    db_session.commit()
    return inscricao


# --- GET /api/inscricoes ---


def test_listar_inscricoes_sem_token_retorna_401(client):
    resp = client.get("/api/inscricoes")

    assert resp.status_code == 401


def test_listar_inscricoes_vazio_retorna_200(client, admin_token_headers):
    resp = client.get("/api/inscricoes", headers=admin_token_headers)

    assert resp.status_code == 200
    assert resp.get_json() == []


def test_listar_inscricoes_com_filtros_opcionais(
    client, db_session, admin_token_headers
):
    curso, local, visitante1, atividade1 = _criar_cenario_base(db_session)
    visitante2 = _criar_visitante(
        db_session, nome="João Santos", email="joao@example.com"
    )
    atividade2 = _criar_atividade(
        db_session, curso, local, titulo="Palestra de IA", vagas=30
    )

    insc1 = _criar_inscricao(db_session, visitante1, atividade1)
    insc2 = _criar_inscricao(db_session, visitante2, atividade1)
    insc3 = _criar_inscricao(db_session, visitante1, atividade2)

    resp_todas = client.get("/api/inscricoes", headers=admin_token_headers)
    assert resp_todas.status_code == 200
    assert [item["id"] for item in resp_todas.get_json()] == [
        insc1.id,
        insc2.id,
        insc3.id,
    ]

    resp_atividade = client.get(
        f"/api/inscricoes?atividade_id={atividade1.id}",
        headers=admin_token_headers,
    )
    assert resp_atividade.status_code == 200
    assert [item["id"] for item in resp_atividade.get_json()] == [insc1.id, insc2.id]

    resp_visitante = client.get(
        f"/api/inscricoes?visitante_id={visitante1.id}",
        headers=admin_token_headers,
    )
    assert resp_visitante.status_code == 200
    assert [item["id"] for item in resp_visitante.get_json()] == [insc1.id, insc3.id]

    resp_ambos = client.get(
        f"/api/inscricoes?atividade_id={atividade2.id}&visitante_id={visitante1.id}",
        headers=admin_token_headers,
    )
    assert resp_ambos.status_code == 200
    assert [item["id"] for item in resp_ambos.get_json()] == [insc3.id]


def test_listar_inscricoes_filtro_invalido_retorna_400(client, admin_token_headers):
    resp = client.get(
        "/api/inscricoes?atividade_id=abc",
        headers=admin_token_headers,
    )

    assert resp.status_code == 400
    assert resp.get_json()["erro"] == "Dados inválidos"


# --- GET /api/inscricoes/<id> ---


def test_buscar_inscricao_por_id_sucesso(client, db_session, admin_token_headers):
    _, _, visitante, atividade = _criar_cenario_base(db_session)
    inscricao = _criar_inscricao(db_session, visitante, atividade)

    resp = client.get(
        f"/api/inscricoes/{inscricao.id}",
        headers=admin_token_headers,
    )

    assert resp.status_code == 200
    dados = resp.get_json()
    assert dados["id"] == inscricao.id
    assert dados["visitante_id"] == visitante.id
    assert dados["atividade_id"] == atividade.id
    assert dados["presente"] is False
    assert "data_inscricao" in dados


def test_buscar_inscricao_por_id_sem_token_retorna_401(client, db_session):
    _, _, visitante, atividade = _criar_cenario_base(db_session)
    inscricao = _criar_inscricao(db_session, visitante, atividade)

    resp = client.get(f"/api/inscricoes/{inscricao.id}")

    assert resp.status_code == 401


def test_buscar_inscricao_por_id_inexistente_retorna_404(client, admin_token_headers):
    resp = client.get("/api/inscricoes/9999", headers=admin_token_headers)

    assert resp.status_code == 404
    assert "erro" in resp.get_json()


# --- POST /api/inscricoes ---


def test_criar_inscricao_sucesso_retorna_201(client, db_session, admin_token_headers):
    _, _, visitante, atividade = _criar_cenario_base(db_session, vagas=5)

    resp = client.post(
        "/api/inscricoes",
        json={"visitante_id": visitante.id, "atividade_id": atividade.id},
        headers=admin_token_headers,
    )

    assert resp.status_code == 201
    dados = resp.get_json()
    assert dados["id"] is not None
    assert dados["visitante_id"] == visitante.id
    assert dados["atividade_id"] == atividade.id
    assert dados["presente"] is False
    assert "data_inscricao" in dados


def test_criar_inscricao_sem_token_retorna_401(client, db_session):
    _, _, visitante, atividade = _criar_cenario_base(db_session)

    resp = client.post(
        "/api/inscricoes",
        json={"visitante_id": visitante.id, "atividade_id": atividade.id},
    )

    assert resp.status_code == 401


def test_criar_inscricao_campos_obrigatorios_ausentes_retorna_400(
    client, admin_token_headers
):
    resp = client.post("/api/inscricoes", json={}, headers=admin_token_headers)

    assert resp.status_code == 400
    dados = resp.get_json()
    assert dados["erro"] == "Dados inválidos"
    assert "visitante_id" in dados["detalhes"]
    assert "atividade_id" in dados["detalhes"]


def test_criar_inscricao_tipos_invalidos_retorna_400(client, admin_token_headers):
    resp = client.post(
        "/api/inscricoes",
        json={"visitante_id": "abc", "atividade_id": 0},
        headers=admin_token_headers,
    )

    assert resp.status_code == 400
    detalhes = resp.get_json()["detalhes"]
    assert "visitante_id" in detalhes
    assert "atividade_id" in detalhes


def test_criar_inscricao_visitante_inexistente_retorna_404(
    client, db_session, admin_token_headers
):
    curso = _criar_curso(db_session)
    local = _criar_local(db_session)
    atividade = _criar_atividade(db_session, curso, local)

    resp = client.post(
        "/api/inscricoes",
        json={"visitante_id": 9999, "atividade_id": atividade.id},
        headers=admin_token_headers,
    )

    assert resp.status_code == 404
    assert "erro" in resp.get_json()


def test_criar_inscricao_atividade_inexistente_retorna_404(
    client, db_session, admin_token_headers
):
    visitante = _criar_visitante(db_session)

    resp = client.post(
        "/api/inscricoes",
        json={"visitante_id": visitante.id, "atividade_id": 9999},
        headers=admin_token_headers,
    )

    assert resp.status_code == 404
    assert "erro" in resp.get_json()


def test_criar_inscricao_duplicada_retorna_409(
    client, db_session, admin_token_headers
):
    _, _, visitante, atividade = _criar_cenario_base(db_session, vagas=5)
    _criar_inscricao(db_session, visitante, atividade)

    resp = client.post(
        "/api/inscricoes",
        json={"visitante_id": visitante.id, "atividade_id": atividade.id},
        headers=admin_token_headers,
    )

    assert resp.status_code == 409
    assert "erro" in resp.get_json()


def test_criar_inscricao_vagas_esgotadas_retorna_409(
    client, db_session, admin_token_headers
):
    _, _, visitante1, atividade = _criar_cenario_base(db_session, vagas=1)
    visitante2 = _criar_visitante(
        db_session, nome="Carlos Silva", email="carlos@example.com"
    )
    _criar_inscricao(db_session, visitante1, atividade)

    resp = client.post(
        "/api/inscricoes",
        json={"visitante_id": visitante2.id, "atividade_id": atividade.id},
        headers=admin_token_headers,
    )

    assert resp.status_code == 409
    assert resp.get_json()["erro"] == "Vagas esgotadas"


# --- PATCH /api/inscricoes/<id> ---


def test_atualizar_presenca_inscricao_patch_sucesso(
    client, db_session, admin_token_headers
):
    _, _, visitante, atividade = _criar_cenario_base(db_session)
    inscricao = _criar_inscricao(db_session, visitante, atividade, presente=False)

    resp = client.patch(
        f"/api/inscricoes/{inscricao.id}",
        json={"presente": True},
        headers=admin_token_headers,
    )

    assert resp.status_code == 200
    dados = resp.get_json()
    assert dados["id"] == inscricao.id
    assert dados["presente"] is True


def test_atualizar_presenca_inscricao_patch_sem_token_retorna_401(client, db_session):
    _, _, visitante, atividade = _criar_cenario_base(db_session)
    inscricao = _criar_inscricao(db_session, visitante, atividade)

    resp = client.patch(
        f"/api/inscricoes/{inscricao.id}",
        json={"presente": True},
    )

    assert resp.status_code == 401


def test_atualizar_presenca_inscricao_patch_inexistente_retorna_404(
    client, admin_token_headers
):
    resp = client.patch(
        "/api/inscricoes/9999",
        json={"presente": True},
        headers=admin_token_headers,
    )

    assert resp.status_code == 404


def test_atualizar_presenca_inscricao_patch_payload_invalido_retorna_400(
    client, db_session, admin_token_headers
):
    _, _, visitante, atividade = _criar_cenario_base(db_session)
    inscricao = _criar_inscricao(db_session, visitante, atividade)

    resp_vazio = client.patch(
        f"/api/inscricoes/{inscricao.id}",
        json={},
        headers=admin_token_headers,
    )
    assert resp_vazio.status_code == 400

    resp_invalido = client.patch(
        f"/api/inscricoes/{inscricao.id}",
        json={"presente": "talvez"},
        headers=admin_token_headers,
    )
    assert resp_invalido.status_code == 400


# --- DELETE /api/inscricoes/<id> ---


def test_deletar_inscricao_sucesso_retorna_200(
    client, db_session, admin_token_headers
):
    _, _, visitante, atividade = _criar_cenario_base(db_session)
    inscricao = _criar_inscricao(db_session, visitante, atividade)

    resp = client.delete(
        f"/api/inscricoes/{inscricao.id}",
        headers=admin_token_headers,
    )

    assert resp.status_code == 200
    assert "mensagem" in resp.get_json()

    resp_busca = client.get(
        f"/api/inscricoes/{inscricao.id}",
        headers=admin_token_headers,
    )
    assert resp_busca.status_code == 404


def test_deletar_inscricao_sem_token_retorna_401(client, db_session):
    _, _, visitante, atividade = _criar_cenario_base(db_session)
    inscricao = _criar_inscricao(db_session, visitante, atividade)

    resp = client.delete(f"/api/inscricoes/{inscricao.id}")

    assert resp.status_code == 401


def test_deletar_inscricao_inexistente_retorna_404(client, admin_token_headers):
    resp = client.delete("/api/inscricoes/9999", headers=admin_token_headers)

    assert resp.status_code == 404


# --- Swagger / Flasgger ---


def test_swagger_documenta_rotas_de_inscricoes(client):
    resp_docs = client.get("/apidocs/")
    assert resp_docs.status_code == 200

    resp_spec = client.get("/apispec_1.json")
    assert resp_spec.status_code == 200
    paths = resp_spec.get_json()["paths"]

    assert "/api/inscricoes" in paths
    assert "get" in paths["/api/inscricoes"]
    assert "post" in paths["/api/inscricoes"]

    assert "/api/inscricoes/{inscricao_id}" in paths
    assert "get" in paths["/api/inscricoes/{inscricao_id}"]
    assert "patch" in paths["/api/inscricoes/{inscricao_id}"]
    assert "delete" in paths["/api/inscricoes/{inscricao_id}"]
