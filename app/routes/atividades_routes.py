from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from marshmallow import ValidationError
from sqlalchemy.exc import IntegrityError

from app import db
from app.models import Atividade, Curso, Local
from app.schemas.atividade_schema import AtividadeSchema

atividades_bp = Blueprint("atividades", __name__, url_prefix="/api/atividades")
atividade_schema = AtividadeSchema()
atividades_schema = AtividadeSchema(many=True)


def _parse_int_query_param(nome_param):
    """Lê um parâmetro inteiro opcional da query string."""
    valor_raw = request.args.get(nome_param)
    if valor_raw is None or valor_raw == "":
        return None, None

    try:
        return int(valor_raw), None
    except ValueError:
        return None, (
            jsonify({
                "erro": "Dados inválidos",
                "detalhes": {nome_param: ["Informe um número inteiro válido."]},
            }),
            400,
        )


def _carregar_payload(partial=False):
    """Extrai o JSON da requisição e valida os campos com AtividadeSchema."""
    payload = request.get_json(silent=True)
    if payload is None:
        payload = {}

    try:
        dados = atividade_schema.load(payload, partial=partial)
    except ValidationError as err:
        return None, (
            jsonify({"erro": "Dados inválidos", "detalhes": err.messages}),
            400,
        )

    return dados, None


def _validar_regras_atividade(
    data_inicio,
    data_fim,
    vagas,
    curso_id,
    local_id,
    verificar_curso=True,
):
    """Valida ordem das datas, existência de Curso/Local e capacidade do Local."""
    if data_fim <= data_inicio:
        return (
            jsonify({
                "erro": "Dados inválidos",
                "detalhes": {
                    "data_hora_fim": [
                        "A data_hora_fim deve ser posterior à data_hora_inicio."
                    ]
                },
            }),
            400,
        )

    if verificar_curso and db.session.get(Curso, curso_id) is None:
        return jsonify({"erro": "Curso não encontrado."}), 404

    local = db.session.get(Local, local_id)
    if local is None:
        return jsonify({"erro": "Local não encontrado."}), 404

    if vagas > local.capacidade:
        return (
            jsonify({
                "erro": "Dados inválidos",
                "detalhes": {
                    "vagas": [
                        f"A quantidade de vagas ({vagas}) ultrapassa a capacidade do local ({local.capacidade})."
                    ]
                },
            }),
            400,
        )

    return None


@atividades_bp.get("")
def listar_atividades():
    """
    Lista todas as atividades cadastradas, com filtros opcionais por curso e local.
    ---
    tags:
      - Atividades
    parameters:
      - in: query
        name: curso_id
        type: integer
        required: false
        description: Filtra atividades pelo ID do curso
      - in: query
        name: local_id
        type: integer
        required: false
        description: Filtra atividades pelo ID do local
    responses:
      200:
        description: Lista de atividades retornada com sucesso
        schema:
          type: array
          items:
            type: object
            properties:
              id:
                type: integer
                example: 1
              titulo:
                type: string
                example: "Palestra de Abertura: Carreiras em TI"
              tipo:
                type: string
                enum: [palestra, oficina, estande]
                example: palestra
              data_hora_inicio:
                type: string
                format: date-time
                example: "2026-12-15T19:00:00"
              data_hora_fim:
                type: string
                format: date-time
                example: "2026-12-15T20:30:00"
              vagas:
                type: integer
                example: 80
              curso_id:
                type: integer
                example: 1
              local_id:
                type: integer
                example: 1
              created_at:
                type: string
                format: date-time
      400:
        description: Parâmetro de filtro inválido
    """
    curso_id, erro_curso = _parse_int_query_param("curso_id")
    if erro_curso:
        return erro_curso

    local_id, erro_local = _parse_int_query_param("local_id")
    if erro_local:
        return erro_local

    query = db.select(Atividade)
    if curso_id is not None:
        query = query.filter_by(curso_id=curso_id)
    if local_id is not None:
        query = query.filter_by(local_id=local_id)

    atividades = db.session.scalars(query.order_by(Atividade.id)).all()
    return jsonify(atividades_schema.dump(atividades)), 200


@atividades_bp.get("/<int:atividade_id>")
def buscar_atividade(atividade_id):
    """
    Busca uma atividade específica pelo ID.
    ---
    tags:
      - Atividades
    parameters:
      - in: path
        name: atividade_id
        type: integer
        required: true
        description: ID da atividade
    responses:
      200:
        description: Atividade encontrada
        schema:
          type: object
          properties:
            id:
              type: integer
              example: 1
            titulo:
              type: string
              example: "Palestra de Abertura: Carreiras em TI"
            tipo:
              type: string
              enum: [palestra, oficina, estande]
              example: palestra
            data_hora_inicio:
              type: string
              format: date-time
              example: "2026-12-15T19:00:00"
            data_hora_fim:
              type: string
              format: date-time
              example: "2026-12-15T20:30:00"
            vagas:
              type: integer
              example: 80
            curso_id:
              type: integer
              example: 1
            local_id:
              type: integer
              example: 1
            created_at:
              type: string
              format: date-time
      404:
        description: Atividade não encontrada
    """
    atividade = db.session.get(Atividade, atividade_id)
    if not atividade:
        return jsonify({"erro": "Atividade não encontrada."}), 404

    return jsonify(atividade_schema.dump(atividade)), 200


@atividades_bp.post("")
@jwt_required()
def criar_atividade():
    """
    Cadastra uma nova atividade vinculada a um curso e a um local.
    ---
    tags:
      - Atividades
    security:
      - Bearer: []
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - titulo
            - tipo
            - data_hora_inicio
            - data_hora_fim
            - vagas
            - curso_id
            - local_id
          properties:
            titulo:
              type: string
              example: "Palestra de Abertura: Carreiras em TI"
            tipo:
              type: string
              enum: [palestra, oficina, estande]
              example: palestra
            data_hora_inicio:
              type: string
              format: date-time
              example: "2026-12-15T19:00:00"
            data_hora_fim:
              type: string
              format: date-time
              example: "2026-12-15T20:30:00"
            vagas:
              type: integer
              example: 80
            curso_id:
              type: integer
              example: 1
            local_id:
              type: integer
              example: 1
    responses:
      201:
        description: Atividade criada com sucesso
      400:
        description: Dados inválidos ou regras de negócio violadas
      401:
        description: Token JWT ausente ou inválido
      404:
        description: Curso ou local não encontrado
    """
    dados, erro_schema = _carregar_payload()
    if erro_schema:
        return erro_schema

    erro_regra = _validar_regras_atividade(
        dados["data_hora_inicio"],
        dados["data_hora_fim"],
        dados["vagas"],
        dados["curso_id"],
        dados["local_id"],
    )
    if erro_regra:
        return erro_regra

    atividade = Atividade(**dados)
    db.session.add(atividade)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"erro": "Erro de integridade ao cadastrar a atividade."}), 400

    return jsonify(atividade_schema.dump(atividade)), 201


@atividades_bp.put("/<int:atividade_id>")
@jwt_required()
def atualizar_atividade(atividade_id):
    """
    Atualiza todos os dados de uma atividade existente.
    ---
    tags:
      - Atividades
    security:
      - Bearer: []
    parameters:
      - in: path
        name: atividade_id
        type: integer
        required: true
        description: ID da atividade
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - titulo
            - tipo
            - data_hora_inicio
            - data_hora_fim
            - vagas
            - curso_id
            - local_id
          properties:
            titulo:
              type: string
              example: "Oficina de Python para Web"
            tipo:
              type: string
              enum: [palestra, oficina, estande]
              example: oficina
            data_hora_inicio:
              type: string
              format: date-time
              example: "2026-12-15T14:00:00"
            data_hora_fim:
              type: string
              format: date-time
              example: "2026-12-15T16:00:00"
            vagas:
              type: integer
              example: 40
            curso_id:
              type: integer
              example: 1
            local_id:
              type: integer
              example: 1
    responses:
      200:
        description: Atividade atualizada com sucesso
      400:
        description: Dados inválidos ou regras de negócio violadas
      401:
        description: Token JWT ausente ou inválido
      404:
        description: Atividade, curso ou local não encontrado
    """
    atividade = db.session.get(Atividade, atividade_id)
    if not atividade:
        return jsonify({"erro": "Atividade não encontrada."}), 404

    dados, erro_schema = _carregar_payload()
    if erro_schema:
        return erro_schema

    erro_regra = _validar_regras_atividade(
        dados["data_hora_inicio"],
        dados["data_hora_fim"],
        dados["vagas"],
        dados["curso_id"],
        dados["local_id"],
    )
    if erro_regra:
        return erro_regra

    for campo, valor in dados.items():
        setattr(atividade, campo, valor)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"erro": "Erro de integridade ao atualizar a atividade."}), 400

    return jsonify(atividade_schema.dump(atividade)), 200


@atividades_bp.patch("/<int:atividade_id>")
@jwt_required()
def atualizar_atividade_parcial(atividade_id):
    """
    Atualiza parcialmente os dados de uma atividade existente.
    ---
    tags:
      - Atividades
    security:
      - Bearer: []
    parameters:
      - in: path
        name: atividade_id
        type: integer
        required: true
        description: ID da atividade
      - in: body
        name: body
        required: true
        schema:
          type: object
          properties:
            titulo:
              type: string
              example: "Oficina Atualizada"
            tipo:
              type: string
              enum: [palestra, oficina, estande]
              example: oficina
            data_hora_inicio:
              type: string
              format: date-time
              example: "2026-12-15T14:00:00"
            data_hora_fim:
              type: string
              format: date-time
              example: "2026-12-15T16:00:00"
            vagas:
              type: integer
              example: 50
            curso_id:
              type: integer
              example: 1
            local_id:
              type: integer
              example: 1
    responses:
      200:
        description: Atividade atualizada com sucesso
      400:
        description: Dados inválidos ou regras de negócio violadas
      401:
        description: Token JWT ausente ou inválido
      404:
        description: Atividade, curso ou local não encontrado
    """
    atividade = db.session.get(Atividade, atividade_id)
    if not atividade:
        return jsonify({"erro": "Atividade não encontrada."}), 404

    dados, erro_schema = _carregar_payload(partial=True)
    if erro_schema:
        return erro_schema

    if not dados:
        return jsonify({
            "erro": "Dados inválidos",
            "detalhes": {"_schema": ["Informe ao menos um campo para atualização."]},
        }), 400

    erro_regra = _validar_regras_atividade(
        dados.get("data_hora_inicio", atividade.data_hora_inicio),
        dados.get("data_hora_fim", atividade.data_hora_fim),
        dados.get("vagas", atividade.vagas),
        dados.get("curso_id", atividade.curso_id),
        dados.get("local_id", atividade.local_id),
        verificar_curso="curso_id" in dados,
    )
    if erro_regra:
        return erro_regra

    for campo, valor in dados.items():
        setattr(atividade, campo, valor)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"erro": "Erro de integridade ao atualizar a atividade."}), 400

    return jsonify(atividade_schema.dump(atividade)), 200


@atividades_bp.delete("/<int:atividade_id>")
@jwt_required()
def deletar_atividade(atividade_id):
    """
    Remove uma atividade existente.
    ---
    tags:
      - Atividades
    security:
      - Bearer: []
    parameters:
      - in: path
        name: atividade_id
        type: integer
        required: true
        description: ID da atividade
    responses:
      200:
        description: Atividade removida com sucesso
      401:
        description: Token JWT ausente ou inválido
      404:
        description: Atividade não encontrada
    """
    atividade = db.session.get(Atividade, atividade_id)
    if not atividade:
        return jsonify({"erro": "Atividade não encontrada."}), 404

    try:
        db.session.delete(atividade)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"erro": "Não foi possível remover a atividade."}), 409

    return jsonify({"mensagem": "Atividade removida com sucesso."}), 200
