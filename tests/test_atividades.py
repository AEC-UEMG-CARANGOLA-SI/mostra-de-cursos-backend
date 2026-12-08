from datetime import datetime

from app.models import Atividade, Curso, Local


def _criar_curso(
    db_session,
    nome="Sistemas de Informação",
    modalidade="presencial",
    turno="noturno",
    coordenador="Coordenação SI",
):
    curso = Curso(
        nome=nome,
        modalidade=modalidade,
        turno=turno,
        coordenador=coordenador,
    )
    db_session.add(curso)
    db_session.commit()
    return curso


def _criar_local(
    db_session,
    nome="Auditório Principal",
    bloco="Bloco A",
    capacidade=100,
):
    local = Local(nome=nome, bloco=bloco, capacidade=capacidade)
    db_session.add(local)
    db_session.commit()
    return local


def _criar_atividade(
    db_session,
    curso,
    local,
    titulo="Palestra de Abertura",
    tipo="palestra",
    data_hora_inicio=datetime(2026, 12, 15, 19, 0, 0),
    data_hora_fim=datetime(2026, 12, 15, 20, 30, 0),
    vagas=80,
):
    atividade = Atividade(
        titulo=titulo,
        tipo=tipo,
        data_hora_inicio=data_hora_inicio,
        data_hora_fim=data_hora_fim,
        vagas=vagas,
        curso_id=curso.id,
        local_id=local.id,
    )
    db_session.add(atividade)
    db_session.commit()
    return atividade


# --- GET /api/atividades ---


def test_listar_atividades_vazio_publico(client):
    resp = client.get("/api/atividades")

    assert resp.status_code == 200
    assert resp.get_json() == []


def test_listar_atividades_publico_com_filtros(client, db_session):
    curso_si = _criar_curso(db_session, nome="Sistemas de Informação")
    curso_adm = _criar_curso(db_session, nome="Administração")
    local_aud = _criar_local(db_session, nome="Auditório Principal", capacidade=120)
    local_lab = _criar_local(db_session, nome="Lab 01", bloco="Bloco B", capacidade=40)

    a1 = _criar_atividade(
        db_session, curso_si, local_aud, titulo="Palestra SI", tipo="palestra", vagas=80
    )
    a2 = _criar_atividade(
        db_session, curso_si, local_lab, titulo="Oficina Python", tipo="oficina", vagas=30
    )
    a3 = _criar_atividade(
        db_session, curso_adm, local_aud, titulo="Estande ADM", tipo="estande", vagas=50
    )

    resp_todas = client.get("/api/atividades")
    assert resp_todas.status_code == 200
    assert [item["id"] for item in resp_todas.get_json()] == [a1.id, a2.id, a3.id]

    resp_curso = client.get(f"/api/atividades?curso_id={curso_si.id}")
    assert resp_curso.status_code == 200
    assert [item["id"] for item in resp_curso.get_json()] == [a1.id, a2.id]

    resp_local = client.get(f"/api/atividades?local_id={local_aud.id}")
    assert resp_local.status_code == 200
    assert [item["id"] for item in resp_local.get_json()] == [a1.id, a3.id]

    resp_combinado = client.get(
        f"/api/atividades?curso_id={curso_si.id}&local_id={local_lab.id}"
    )
    assert resp_combinado.status_code == 200
    assert [item["id"] for item in resp_combinado.get_json()] == [a2.id]


def test_listar_atividades_filtro_invalido_retorna_400(client):
    resp = client.get("/api/atividades?curso_id=abc")

    assert resp.status_code == 400
    assert "curso_id" in resp.get_json()["detalhes"]


# --- GET /api/atividades/<id> ---


def test_buscar_atividade_por_id_sucesso(client, db_session):
    curso = _criar_curso(db_session)
    local = _criar_local(db_session)
    atividade = _criar_atividade(db_session, curso, local)

    resp = client.get(f"/api/atividades/{atividade.id}")

    assert resp.status_code == 200
    dados = resp.get_json()
    assert dados["id"] == atividade.id
    assert dados["titulo"] == "Palestra de Abertura"
    assert dados["tipo"] == "palestra"
    assert dados["vagas"] == 80
    assert dados["curso_id"] == curso.id
    assert dados["local_id"] == local.id
    assert "created_at" in dados


def test_buscar_atividade_por_id_inexistente_retorna_404(client):
    resp = client.get("/api/atividades/9999")

    assert resp.status_code == 404
    assert "erro" in resp.get_json()


# --- POST /api/atividades ---


def test_criar_atividade_sucesso(client, db_session, admin_token_headers):
    curso = _criar_curso(db_session)
    local = _criar_local(db_session, capacidade=50)

    payload = {
        "titulo": "Oficina de APIs com Flask",
        "tipo": "oficina",
        "data_hora_inicio": "2026-12-15T14:00:00",
        "data_hora_fim": "2026-12-15T16:00:00",
        "vagas": 50,
        "curso_id": curso.id,
        "local_id": local.id,
    }

    resp = client.post("/api/atividades", json=payload, headers=admin_token_headers)

    assert resp.status_code == 201
    dados = resp.get_json()
    assert dados["id"] is not None
    assert dados["titulo"] == "Oficina de APIs com Flask"
    assert dados["tipo"] == "oficina"
    assert dados["vagas"] == 50
    assert dados["curso_id"] == curso.id
    assert dados["local_id"] == local.id


def test_criar_atividade_sem_token_retorna_401(client, db_session):
    curso = _criar_curso(db_session)
    local = _criar_local(db_session)

    payload = {
        "titulo": "Palestra Sem Token",
        "tipo": "palestra",
        "data_hora_inicio": "2026-12-15T19:00:00",
        "data_hora_fim": "2026-12-15T20:00:00",
        "vagas": 20,
        "curso_id": curso.id,
        "local_id": local.id,
    }

    resp = client.post("/api/atividades", json=payload)

    assert resp.status_code == 401


def test_criar_atividade_campos_obrigatorios_e_tipo_e_vagas_invalidos_retorna_400(
    client, db_session, admin_token_headers
):
    curso = _criar_curso(db_session)
    local = _criar_local(db_session)

    resp_incompleto = client.post(
        "/api/atividades",
        json={"titulo": "Incompleta"},
        headers=admin_token_headers,
    )
    assert resp_incompleto.status_code == 400

    resp_invalido = client.post(
        "/api/atividades",
        json={
            "titulo": "   ",
            "tipo": "seminario",
            "data_hora_inicio": "2026-12-15T19:00:00",
            "data_hora_fim": "2026-12-15T20:00:00",
            "vagas": 0,
            "curso_id": curso.id,
            "local_id": local.id,
        },
        headers=admin_token_headers,
    )
    assert resp_invalido.status_code == 400
    detalhes = resp_invalido.get_json()["detalhes"]
    assert "titulo" in detalhes
    assert "tipo" in detalhes
    assert "vagas" in detalhes


def test_criar_atividade_datas_invertidas_retorna_400(
    client, db_session, admin_token_headers
):
    curso = _criar_curso(db_session)
    local = _criar_local(db_session)

    payload = {
        "titulo": "Palestra Datas Invertidas",
        "tipo": "palestra",
        "data_hora_inicio": "2026-12-15T20:00:00",
        "data_hora_fim": "2026-12-15T19:00:00",
        "vagas": 30,
        "curso_id": curso.id,
        "local_id": local.id,
    }

    resp = client.post("/api/atividades", json=payload, headers=admin_token_headers)

    assert resp.status_code == 400
    assert "data_hora_fim" in resp.get_json()["detalhes"]

    payload["data_hora_fim"] = payload["data_hora_inicio"]
    resp_igual = client.post("/api/atividades", json=payload, headers=admin_token_headers)
    assert resp_igual.status_code == 400
    assert "data_hora_fim" in resp_igual.get_json()["detalhes"]


def test_criar_atividade_vagas_maior_que_capacidade_retorna_400(
    client, db_session, admin_token_headers
):
    curso = _criar_curso(db_session)
    local = _criar_local(db_session, capacidade=40)

    payload = {
        "titulo": "Palestra Lotada",
        "tipo": "palestra",
        "data_hora_inicio": "2026-12-15T19:00:00",
        "data_hora_fim": "2026-12-15T20:30:00",
        "vagas": 41,
        "curso_id": curso.id,
        "local_id": local.id,
    }

    resp = client.post("/api/atividades", json=payload, headers=admin_token_headers)

    assert resp.status_code == 400
    assert "vagas" in resp.get_json()["detalhes"]


def test_criar_atividade_curso_ou_local_inexistente_retorna_404(
    client, db_session, admin_token_headers
):
    curso = _criar_curso(db_session)
    local = _criar_local(db_session)

    resp_curso = client.post(
        "/api/atividades",
        json={
            "titulo": "Sem Curso",
            "tipo": "estande",
            "data_hora_inicio": "2026-12-15T10:00:00",
            "data_hora_fim": "2026-12-15T12:00:00",
            "vagas": 10,
            "curso_id": 9999,
            "local_id": local.id,
        },
        headers=admin_token_headers,
    )
    assert resp_curso.status_code == 404

    resp_local = client.post(
        "/api/atividades",
        json={
            "titulo": "Sem Local",
            "tipo": "estande",
            "data_hora_inicio": "2026-12-15T10:00:00",
            "data_hora_fim": "2026-12-15T12:00:00",
            "vagas": 10,
            "curso_id": curso.id,
            "local_id": 9999,
        },
        headers=admin_token_headers,
    )
    assert resp_local.status_code == 404


# --- PUT /api/atividades/<id> ---


def test_atualizar_atividade_put_sucesso(client, db_session, admin_token_headers):
    curso_1 = _criar_curso(db_session, nome="Sistemas de Informação")
    curso_2 = _criar_curso(db_session, nome="Administração")
    local_1 = _criar_local(db_session, nome="Auditório", capacidade=100)
    local_2 = _criar_local(db_session, nome="Sala 10", bloco="Bloco B", capacidade=40)
    atividade = _criar_atividade(db_session, curso_1, local_1)

    payload = {
        "titulo": "Oficina de Gestão Ágil",
        "tipo": "oficina",
        "data_hora_inicio": "2026-12-16T09:00:00",
        "data_hora_fim": "2026-12-16T11:00:00",
        "vagas": 35,
        "curso_id": curso_2.id,
        "local_id": local_2.id,
    }

    resp = client.put(
        f"/api/atividades/{atividade.id}",
        json=payload,
        headers=admin_token_headers,
    )

    assert resp.status_code == 200
    dados = resp.get_json()
    assert dados["id"] == atividade.id
    assert dados["titulo"] == "Oficina de Gestão Ágil"
    assert dados["tipo"] == "oficina"
    assert dados["vagas"] == 35
    assert dados["curso_id"] == curso_2.id
    assert dados["local_id"] == local_2.id


def test_atualizar_atividade_put_sem_token_retorna_401(client, db_session):
    curso = _criar_curso(db_session)
    local = _criar_local(db_session)
    atividade = _criar_atividade(db_session, curso, local)

    resp = client.put(f"/api/atividades/{atividade.id}", json={"titulo": "Novo"})

    assert resp.status_code == 401


def test_atualizar_atividade_put_inexistente_retorna_404(
    client, db_session, admin_token_headers
):
    curso = _criar_curso(db_session)
    local = _criar_local(db_session)

    payload = {
        "titulo": "Inexistente",
        "tipo": "palestra",
        "data_hora_inicio": "2026-12-15T19:00:00",
        "data_hora_fim": "2026-12-15T20:00:00",
        "vagas": 20,
        "curso_id": curso.id,
        "local_id": local.id,
    }

    resp = client.put("/api/atividades/9999", json=payload, headers=admin_token_headers)

    assert resp.status_code == 404


def test_atualizar_atividade_put_regras_negocio_retorna_400_e_404(
    client, db_session, admin_token_headers
):
    curso = _criar_curso(db_session)
    local = _criar_local(db_session, capacidade=50)
    atividade = _criar_atividade(db_session, curso, local, vagas=30)

    resp_datas = client.put(
        f"/api/atividades/{atividade.id}",
        json={
            "titulo": "Datas Invertidas",
            "tipo": "palestra",
            "data_hora_inicio": "2026-12-15T21:00:00",
            "data_hora_fim": "2026-12-15T19:00:00",
            "vagas": 30,
            "curso_id": curso.id,
            "local_id": local.id,
        },
        headers=admin_token_headers,
    )
    assert resp_datas.status_code == 400

    resp_vagas = client.put(
        f"/api/atividades/{atividade.id}",
        json={
            "titulo": "Excesso Vagas",
            "tipo": "palestra",
            "data_hora_inicio": "2026-12-15T19:00:00",
            "data_hora_fim": "2026-12-15T20:00:00",
            "vagas": 51,
            "curso_id": curso.id,
            "local_id": local.id,
        },
        headers=admin_token_headers,
    )
    assert resp_vagas.status_code == 400

    resp_curso_404 = client.put(
        f"/api/atividades/{atividade.id}",
        json={
            "titulo": "Curso Inexistente",
            "tipo": "palestra",
            "data_hora_inicio": "2026-12-15T19:00:00",
            "data_hora_fim": "2026-12-15T20:00:00",
            "vagas": 30,
            "curso_id": 9999,
            "local_id": local.id,
        },
        headers=admin_token_headers,
    )
    assert resp_curso_404.status_code == 404


# --- PATCH /api/atividades/<id> ---


def test_atualizar_atividade_patch_sucesso(client, db_session, admin_token_headers):
    curso = _criar_curso(db_session)
    local = _criar_local(db_session, capacidade=100)
    atividade = _criar_atividade(db_session, curso, local, vagas=80)

    resp = client.patch(
        f"/api/atividades/{atividade.id}",
        json={"titulo": "Palestra Atualizada", "vagas": 95},
        headers=admin_token_headers,
    )

    assert resp.status_code == 200
    dados = resp.get_json()
    assert dados["titulo"] == "Palestra Atualizada"
    assert dados["vagas"] == 95
    assert dados["tipo"] == "palestra"


def test_atualizar_atividade_patch_sem_token_retorna_401(client, db_session):
    curso = _criar_curso(db_session)
    local = _criar_local(db_session)
    atividade = _criar_atividade(db_session, curso, local)

    resp = client.patch(f"/api/atividades/{atividade.id}", json={"vagas": 50})

    assert resp.status_code == 401


def test_atualizar_atividade_patch_inexistente_retorna_404(client, admin_token_headers):
    resp = client.patch(
        "/api/atividades/9999",
        json={"titulo": "Não existe"},
        headers=admin_token_headers,
    )

    assert resp.status_code == 404


def test_atualizar_atividade_patch_validacoes_parciais_retorna_400_e_404(
    client, db_session, admin_token_headers
):
    curso = _criar_curso(db_session)
    local_grande = _criar_local(db_session, nome="Auditório", capacidade=100)
    local_pequeno = _criar_local(
        db_session, nome="Sala Pequena", bloco="Bloco C", capacidade=20
    )
    atividade = _criar_atividade(
        db_session,
        curso,
        local_grande,
        data_hora_inicio=datetime(2026, 12, 15, 19, 0, 0),
        data_hora_fim=datetime(2026, 12, 15, 20, 30, 0),
        vagas=80,
    )

    resp_vazio = client.patch(
        f"/api/atividades/{atividade.id}",
        json={},
        headers=admin_token_headers,
    )
    assert resp_vazio.status_code == 400

    resp_data_fim_menor = client.patch(
        f"/api/atividades/{atividade.id}",
        json={"data_hora_fim": "2026-12-15T18:00:00"},
        headers=admin_token_headers,
    )
    assert resp_data_fim_menor.status_code == 400

    resp_data_inicio_maior = client.patch(
        f"/api/atividades/{atividade.id}",
        json={"data_hora_inicio": "2026-12-15T21:00:00"},
        headers=admin_token_headers,
    )
    assert resp_data_inicio_maior.status_code == 400

    resp_vagas_maior = client.patch(
        f"/api/atividades/{atividade.id}",
        json={"vagas": 101},
        headers=admin_token_headers,
    )
    assert resp_vagas_maior.status_code == 400

    resp_local_menor = client.patch(
        f"/api/atividades/{atividade.id}",
        json={"local_id": local_pequeno.id},
        headers=admin_token_headers,
    )
    assert resp_local_menor.status_code == 400

    resp_local_404 = client.patch(
        f"/api/atividades/{atividade.id}",
        json={"local_id": 9999},
        headers=admin_token_headers,
    )
    assert resp_local_404.status_code == 404


# --- DELETE /api/atividades/<id> ---


def test_deletar_atividade_sucesso(client, db_session, admin_token_headers):
    curso = _criar_curso(db_session)
    local = _criar_local(db_session)
    atividade = _criar_atividade(db_session, curso, local)

    resp = client.delete(
        f"/api/atividades/{atividade.id}", headers=admin_token_headers
    )

    assert resp.status_code == 200
    assert "mensagem" in resp.get_json()

    resp_busca = client.get(f"/api/atividades/{atividade.id}")
    assert resp_busca.status_code == 404


def test_deletar_atividade_sem_token_retorna_401(client, db_session):
    curso = _criar_curso(db_session)
    local = _criar_local(db_session)
    atividade = _criar_atividade(db_session, curso, local)

    resp = client.delete(f"/api/atividades/{atividade.id}")

    assert resp.status_code == 401


def test_deletar_atividade_inexistente_retorna_404(client, admin_token_headers):
    resp = client.delete("/api/atividades/9999", headers=admin_token_headers)

    assert resp.status_code == 404


# --- Swagger / Flasgger ---


def test_swagger_documenta_rotas_de_atividades(client):
    resp_docs = client.get("/apidocs/")
    assert resp_docs.status_code == 200

    resp_spec = client.get("/apispec_1.json")
    assert resp_spec.status_code == 200
    paths = resp_spec.get_json()["paths"]

    assert "/api/atividades" in paths
    assert "get" in paths["/api/atividades"]
    assert "post" in paths["/api/atividades"]

    assert "/api/atividades/{atividade_id}" in paths
    assert "get" in paths["/api/atividades/{atividade_id}"]
    assert "put" in paths["/api/atividades/{atividade_id}"]
    assert "patch" in paths["/api/atividades/{atividade_id}"]
    assert "delete" in paths["/api/atividades/{atividade_id}"]
