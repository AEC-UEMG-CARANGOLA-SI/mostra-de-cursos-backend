from datetime import datetime

from app.models import Atividade, Curso, Local


def _criar_curso_exemplo(
    db_session,
    nome="Sistemas de Informação",
    modalidade="presencial",
    turno="noturno",
    coordenador="Coordenação SI",
    descricao="Bacharelado em Sistemas de Informação.",
):
    curso = Curso(
        nome=nome,
        modalidade=modalidade,
        turno=turno,
        coordenador=coordenador,
        descricao=descricao,
    )
    db_session.add(curso)
    db_session.commit()
    return curso


# --- GET /api/cursos ---


def test_listar_cursos_vazio_publico(client):
    resp = client.get("/api/cursos")

    assert resp.status_code == 200
    assert resp.get_json() == []


def test_listar_cursos_publico(client, db_session):
    _criar_curso_exemplo(db_session, nome="Sistemas de Informação")
    _criar_curso_exemplo(
        db_session,
        nome="Administração",
        modalidade="ead",
        turno="matutino",
        coordenador="Coordenação ADM",
        descricao=None,
    )

    resp = client.get("/api/cursos")

    assert resp.status_code == 200
    dados = resp.get_json()
    assert len(dados) == 2
    assert dados[0]["nome"] == "Sistemas de Informação"
    assert dados[1]["nome"] == "Administração"
    assert dados[1]["descricao"] is None


def test_listar_cursos_filtro_por_modalidade_e_turno(client, db_session):
    _criar_curso_exemplo(
        db_session,
        nome="Sistemas de Informação",
        modalidade="presencial",
        turno="noturno",
    )
    _criar_curso_exemplo(
        db_session,
        nome="Administração",
        modalidade="ead",
        turno="matutino",
    )
    _criar_curso_exemplo(
        db_session,
        nome="Pedagogia",
        modalidade="presencial",
        turno="matutino",
    )

    resp_modalidade = client.get("/api/cursos?modalidade=ead")
    assert resp_modalidade.status_code == 200
    assert [c["nome"] for c in resp_modalidade.get_json()] == ["Administração"]

    resp_turno = client.get("/api/cursos?turno=matutino")
    assert resp_turno.status_code == 200
    assert [c["nome"] for c in resp_turno.get_json()] == ["Administração", "Pedagogia"]

    resp_combinado = client.get("/api/cursos?modalidade=presencial&turno=matutino")
    assert resp_combinado.status_code == 200
    assert [c["nome"] for c in resp_combinado.get_json()] == ["Pedagogia"]


def test_listar_cursos_filtro_por_nome_parcial(client, db_session):
    _criar_curso_exemplo(db_session, nome="Sistemas de Informação")
    _criar_curso_exemplo(db_session, nome="Engenharia de Software")

    resp = client.get("/api/cursos?nome=sistemas")

    assert resp.status_code == 200
    dados = resp.get_json()
    assert len(dados) == 1
    assert dados[0]["nome"] == "Sistemas de Informação"


def test_listar_cursos_filtros_invalidos_retornam_400(client):
    resp_modalidade = client.get("/api/cursos?modalidade=hibrido")
    assert resp_modalidade.status_code == 400
    assert "modalidade" in resp_modalidade.get_json()["detalhes"]

    resp_turno = client.get("/api/cursos?turno=integral")
    assert resp_turno.status_code == 400
    assert "turno" in resp_turno.get_json()["detalhes"]


# --- GET /api/cursos/<id> ---


def test_buscar_curso_por_id_sucesso(client, db_session):
    curso = _criar_curso_exemplo(db_session)

    resp = client.get(f"/api/cursos/{curso.id}")

    assert resp.status_code == 200
    dados = resp.get_json()
    assert dados["id"] == curso.id
    assert dados["nome"] == "Sistemas de Informação"
    assert dados["modalidade"] == "presencial"
    assert dados["turno"] == "noturno"
    assert dados["coordenador"] == "Coordenação SI"
    assert dados["descricao"] == "Bacharelado em Sistemas de Informação."
    assert "created_at" in dados


def test_buscar_curso_por_id_inexistente_retorna_404(client):
    resp = client.get("/api/cursos/9999")

    assert resp.status_code == 404
    assert "erro" in resp.get_json()


# --- POST /api/cursos ---


def test_criar_curso_sucesso_com_descricao(client, admin_token_headers):
    payload = {
        "nome": "Sistemas de Informação",
        "modalidade": "presencial",
        "turno": "noturno",
        "coordenador": "Prof. João Silva",
        "descricao": "Curso voltado para tecnologia e inovação.",
    }

    resp = client.post("/api/cursos", json=payload, headers=admin_token_headers)

    assert resp.status_code == 201
    dados = resp.get_json()
    assert dados["id"] is not None
    assert dados["nome"] == "Sistemas de Informação"
    assert dados["modalidade"] == "presencial"
    assert dados["turno"] == "noturno"
    assert dados["coordenador"] == "Prof. João Silva"
    assert dados["descricao"] == "Curso voltado para tecnologia e inovação."


def test_criar_curso_sucesso_sem_descricao(client, admin_token_headers):
    payload = {
        "nome": "Pedagogia",
        "modalidade": "ead",
        "turno": "vespertino",
        "coordenador": "Profa. Maria Souza",
    }

    resp = client.post("/api/cursos", json=payload, headers=admin_token_headers)

    assert resp.status_code == 201
    dados = resp.get_json()
    assert dados["nome"] == "Pedagogia"
    assert dados["modalidade"] == "ead"
    assert dados["turno"] == "vespertino"
    assert dados["descricao"] is None


def test_criar_curso_sem_token_retorna_401(client):
    payload = {
        "nome": "Direito",
        "modalidade": "presencial",
        "turno": "noturno",
        "coordenador": "Coordenação Direito",
    }

    resp = client.post("/api/cursos", json=payload)

    assert resp.status_code == 401


def test_criar_curso_campos_obrigatorios_ausentes_retorna_400(client, admin_token_headers):
    resp = client.post("/api/cursos", json={"nome": "Incompleto"}, headers=admin_token_headers)

    assert resp.status_code == 400
    dados = resp.get_json()
    assert dados["erro"] == "Dados inválidos"
    assert "modalidade" in dados["detalhes"]
    assert "turno" in dados["detalhes"]
    assert "coordenador" in dados["detalhes"]


def test_criar_curso_modalidade_e_turno_invalidos_retorna_400(client, admin_token_headers):
    payload = {
        "nome": "Engenharia",
        "modalidade": "hibrido",
        "turno": "integral",
        "coordenador": "Coordenação Eng",
    }

    resp = client.post("/api/cursos", json=payload, headers=admin_token_headers)

    assert resp.status_code == 400
    detalhes = resp.get_json()["detalhes"]
    assert "modalidade" in detalhes
    assert "turno" in detalhes


def test_criar_curso_nome_em_branco_retorna_400(client, admin_token_headers):
    payload = {
        "nome": "   ",
        "modalidade": "presencial",
        "turno": "matutino",
        "coordenador": "Coordenação",
    }

    resp = client.post("/api/cursos", json=payload, headers=admin_token_headers)

    assert resp.status_code == 400
    assert "nome" in resp.get_json()["detalhes"]


def test_criar_curso_nome_duplicado_retorna_409(client, db_session, admin_token_headers):
    _criar_curso_exemplo(db_session, nome="Sistemas de Informação")

    payload = {
        "nome": "Sistemas de Informação",
        "modalidade": "ead",
        "turno": "matutino",
        "coordenador": "Outro Coordenador",
    }

    resp = client.post("/api/cursos", json=payload, headers=admin_token_headers)

    assert resp.status_code == 409
    assert "erro" in resp.get_json()


# --- PUT /api/cursos/<id> ---


def test_atualizar_curso_put_sucesso(client, db_session, admin_token_headers):
    curso = _criar_curso_exemplo(db_session)

    payload = {
        "nome": "Sistemas de Informação",
        "modalidade": "ead",
        "turno": "matutino",
        "coordenador": "Novo Coordenador",
        "descricao": "Nova descrição completa.",
    }

    resp = client.put(
        f"/api/cursos/{curso.id}",
        json=payload,
        headers=admin_token_headers,
    )

    assert resp.status_code == 200
    dados = resp.get_json()
    assert dados["id"] == curso.id
    assert dados["modalidade"] == "ead"
    assert dados["turno"] == "matutino"
    assert dados["coordenador"] == "Novo Coordenador"
    assert dados["descricao"] == "Nova descrição completa."


def test_atualizar_curso_put_sem_token_retorna_401(client, db_session):
    curso = _criar_curso_exemplo(db_session)

    resp = client.put(f"/api/cursos/{curso.id}", json={"nome": "Novo"})

    assert resp.status_code == 401


def test_atualizar_curso_put_inexistente_retorna_404(client, admin_token_headers):
    payload = {
        "nome": "Curso Inexistente",
        "modalidade": "presencial",
        "turno": "noturno",
        "coordenador": "Coordenação",
    }

    resp = client.put("/api/cursos/9999", json=payload, headers=admin_token_headers)

    assert resp.status_code == 404


def test_atualizar_curso_put_invalido_retorna_400(client, db_session, admin_token_headers):
    curso = _criar_curso_exemplo(db_session)

    resp = client.put(
        f"/api/cursos/{curso.id}",
        json={"nome": "Sem Campos Obrigatórios"},
        headers=admin_token_headers,
    )

    assert resp.status_code == 400


def test_atualizar_curso_put_nome_duplicado_retorna_409(client, db_session, admin_token_headers):
    _criar_curso_exemplo(db_session, nome="Administração")
    curso_si = _criar_curso_exemplo(db_session, nome="Sistemas de Informação")

    payload = {
        "nome": "Administração",
        "modalidade": "presencial",
        "turno": "noturno",
        "coordenador": "Coordenação SI",
    }

    resp = client.put(
        f"/api/cursos/{curso_si.id}",
        json=payload,
        headers=admin_token_headers,
    )

    assert resp.status_code == 409


# --- PATCH /api/cursos/<id> ---


def test_atualizar_curso_patch_sucesso(client, db_session, admin_token_headers):
    curso = _criar_curso_exemplo(db_session)

    resp = client.patch(
        f"/api/cursos/{curso.id}",
        json={"turno": "vespertino", "coordenador": "Coordenador Atualizado"},
        headers=admin_token_headers,
    )

    assert resp.status_code == 200
    dados = resp.get_json()
    assert dados["nome"] == "Sistemas de Informação"
    assert dados["modalidade"] == "presencial"
    assert dados["turno"] == "vespertino"
    assert dados["coordenador"] == "Coordenador Atualizado"
    assert dados["descricao"] == "Bacharelado em Sistemas de Informação."


def test_atualizar_curso_patch_sem_token_retorna_401(client, db_session):
    curso = _criar_curso_exemplo(db_session)

    resp = client.patch(f"/api/cursos/{curso.id}", json={"turno": "matutino"})

    assert resp.status_code == 401


def test_atualizar_curso_patch_inexistente_retorna_404(client, admin_token_headers):
    resp = client.patch(
        "/api/cursos/9999",
        json={"turno": "matutino"},
        headers=admin_token_headers,
    )

    assert resp.status_code == 404


def test_atualizar_curso_patch_payload_vazio_ou_invalido_retorna_400(
    client, db_session, admin_token_headers
):
    curso = _criar_curso_exemplo(db_session)

    resp_vazio = client.patch(
        f"/api/cursos/{curso.id}",
        json={},
        headers=admin_token_headers,
    )
    assert resp_vazio.status_code == 400

    resp_invalido = client.patch(
        f"/api/cursos/{curso.id}",
        json={"modalidade": "semipresencial"},
        headers=admin_token_headers,
    )
    assert resp_invalido.status_code == 400


def test_atualizar_curso_patch_nome_duplicado_retorna_409(
    client, db_session, admin_token_headers
):
    _criar_curso_exemplo(db_session, nome="Administração")
    curso_si = _criar_curso_exemplo(db_session, nome="Sistemas de Informação")

    resp = client.patch(
        f"/api/cursos/{curso_si.id}",
        json={"nome": "Administração"},
        headers=admin_token_headers,
    )

    assert resp.status_code == 409


# --- DELETE /api/cursos/<id> ---


def test_deletar_curso_sucesso(client, db_session, admin_token_headers):
    curso = _criar_curso_exemplo(db_session)

    resp = client.delete(f"/api/cursos/{curso.id}", headers=admin_token_headers)

    assert resp.status_code == 200
    assert "mensagem" in resp.get_json()

    resp_busca = client.get(f"/api/cursos/{curso.id}")
    assert resp_busca.status_code == 404


def test_deletar_curso_sem_token_retorna_401(client, db_session):
    curso = _criar_curso_exemplo(db_session)

    resp = client.delete(f"/api/cursos/{curso.id}")

    assert resp.status_code == 401


def test_deletar_curso_inexistente_retorna_404(client, admin_token_headers):
    resp = client.delete("/api/cursos/9999", headers=admin_token_headers)

    assert resp.status_code == 404


def test_deletar_curso_com_atividades_vinculadas_retorna_409(
    client, db_session, admin_token_headers
):
    curso = _criar_curso_exemplo(db_session)
    local = Local(nome="Auditório Principal", bloco="Bloco A", capacidade=100)
    db_session.add(local)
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

    resp = client.delete(f"/api/cursos/{curso.id}", headers=admin_token_headers)

    assert resp.status_code == 409
    assert "erro" in resp.get_json()


# --- Casos de borda (validação e autenticação) ---


def test_criar_curso_remove_espacos_nas_bordas(client, admin_token_headers):
    payload = {
        "nome": "  Ciência da Computação  ",
        "modalidade": "presencial",
        "turno": "noturno",
        "coordenador": "  Prof. Carlos Lima  ",
    }

    resp = client.post("/api/cursos", json=payload, headers=admin_token_headers)

    assert resp.status_code == 201
    dados = resp.get_json()
    assert dados["nome"] == "Ciência da Computação"
    assert dados["coordenador"] == "Prof. Carlos Lima"


def test_criar_curso_campo_desconhecido_e_limite_caracteres_retorna_400(
    client, admin_token_headers
):
    resp_extra = client.post(
        "/api/cursos",
        json={
            "nome": "Direito",
            "modalidade": "presencial",
            "turno": "noturno",
            "coordenador": "Coordenação Direito",
            "campo_inexistente": "valor",
        },
        headers=admin_token_headers,
    )
    assert resp_extra.status_code == 400
    assert "campo_inexistente" in resp_extra.get_json()["detalhes"]

    resp_longo = client.post(
        "/api/cursos",
        json={
            "nome": "A" * 151,
            "modalidade": "presencial",
            "turno": "noturno",
            "coordenador": "Coordenação",
        },
        headers=admin_token_headers,
    )
    assert resp_longo.status_code == 400
    assert "nome" in resp_longo.get_json()["detalhes"]


def test_criar_curso_payload_nao_json_retorna_400(client, admin_token_headers):
    resp = client.post(
        "/api/cursos",
        data="texto-invalido",
        content_type="text/plain",
        headers=admin_token_headers,
    )

    assert resp.status_code == 400
    assert resp.get_json()["erro"] == "Dados inválidos"


def test_criar_curso_token_invalido_retorna_422(client):
    resp = client.post(
        "/api/cursos",
        json={
            "nome": "Física",
            "modalidade": "presencial",
            "turno": "matutino",
            "coordenador": "Coordenação Física",
        },
        headers={"Authorization": "Bearer token-invalido"},
    )

    assert resp.status_code == 422


def test_atualizar_curso_patch_mantem_proprio_nome_e_limpa_descricao(
    client, db_session, admin_token_headers
):
    curso = _criar_curso_exemplo(db_session, nome="Sistemas de Informação")

    resp = client.patch(
        f"/api/cursos/{curso.id}",
        json={"nome": "Sistemas de Informação", "descricao": None},
        headers=admin_token_headers,
    )

    assert resp.status_code == 200
    dados = resp.get_json()
    assert dados["nome"] == "Sistemas de Informação"
    assert dados["descricao"] is None


# --- Swagger / Flasgger ---


def test_swagger_documenta_rotas_de_cursos(client):
    resp_docs = client.get("/apidocs/")
    assert resp_docs.status_code == 200

    resp_spec = client.get("/apispec_1.json")
    assert resp_spec.status_code == 200
    paths = resp_spec.get_json()["paths"]

    assert "/api/cursos" in paths
    assert "get" in paths["/api/cursos"]
    assert "post" in paths["/api/cursos"]

    param_names = {p["name"] for p in paths["/api/cursos"]["get"].get("parameters", [])}
    assert {"modalidade", "turno", "nome"}.issubset(param_names)

    assert "/api/cursos/{curso_id}" in paths
    assert "get" in paths["/api/cursos/{curso_id}"]
    assert "put" in paths["/api/cursos/{curso_id}"]
    assert "patch" in paths["/api/cursos/{curso_id}"]
    assert "delete" in paths["/api/cursos/{curso_id}"]
