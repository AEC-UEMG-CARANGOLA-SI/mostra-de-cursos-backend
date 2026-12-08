from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from marshmallow import ValidationError
from sqlalchemy.exc import IntegrityError

from app import db
from app.models import Atividade, Inscricao, Visitante
from app.schemas.inscricao_schema import (
    InscricaoFiltroSchema,
    InscricaoPresencaSchema,
    InscricaoSchema,
)

inscricoes_bp = Blueprint("inscricoes", __name__, url_prefix="/api/inscricoes")
inscricao_schema = InscricaoSchema()
inscricoes_schema = InscricaoSchema(many=True)
inscricao_presenca_schema = InscricaoPresencaSchema()
inscricao_filtro_schema = InscricaoFiltroSchema()


@inscricoes_bp.get("")
@jwt_required()
def listar_inscricoes():
    """
    Lista as inscrições cadastradas, com filtros opcionais por atividade e visitante.
    ---
    tags:
      - Inscrições
    security:
      - Bearer: []
    parameters:
      - in: query
        name: atividade_id
        type: integer
        required: false
        description: Filtra inscrições pelo ID da atividade
      - in: query
        name: visitante_id
        type: integer
        required: false
        description: Filtra inscrições pelo ID do visitante
    responses:
      200:
        description: Lista de inscrições retornada com sucesso
        schema:
          type: array
          items:
            type: object
            properties:
              id:
                type: integer
                example: 1
              visitante_id:
                type: integer
                example: 1
              atividade_id:
                type: integer
                example: 1
              presente:
                type: boolean
                example: false
              data_inscricao:
                type: string
                format: date-time
      400:
        description: Parâmetros de filtro inválidos
      401:
        description: Token JWT ausente ou inválido
    """
    filtros_raw = {
        chave: request.args.get(chave)
        for chave in ("atividade_id", "visitante_id")
        if chave in request.args
    }

    try:
        filtros = inscricao_filtro_schema.load(filtros_raw)
    except ValidationError as err:
        return jsonify({"erro": "Dados inválidos", "detalhes": err.messages}), 400

    query = db.select(Inscricao)
    if "atividade_id" in filtros:
        query = query.filter_by(atividade_id=filtros["atividade_id"])
    if "visitante_id" in filtros:
        query = query.filter_by(visitante_id=filtros["visitante_id"])

    inscricoes = db.session.scalars(query.order_by(Inscricao.id)).all()
    return jsonify(inscricoes_schema.dump(inscricoes)), 200


@inscricoes_bp.get("/<int:inscricao_id>")
@jwt_required()
def buscar_inscricao(inscricao_id):
    """
    Busca uma inscrição específica pelo ID.
    ---
    tags:
      - Inscrições
    security:
      - Bearer: []
    parameters:
      - in: path
        name: inscricao_id
        type: integer
        required: true
        description: ID da inscrição
    responses:
      200:
        description: Inscrição encontrada
        schema:
          type: object
          properties:
            id:
              type: integer
              example: 1
            visitante_id:
              type: integer
              example: 1
            atividade_id:
              type: integer
              example: 1
            presente:
              type: boolean
              example: false
            data_inscricao:
              type: string
              format: date-time
      401:
        description: Token JWT ausente ou inválido
      404:
        description: Inscrição não encontrada
    """
    inscricao = db.session.get(Inscricao, inscricao_id)
    if not inscricao:
        return jsonify({"erro": "Inscrição não encontrada."}), 404

    return jsonify(inscricao_schema.dump(inscricao)), 200


@inscricoes_bp.post("")
@jwt_required()
def criar_inscricao():
    """
    Realiza uma nova inscrição de visitante em uma atividade.
    ---
    tags:
      - Inscrições
    security:
      - Bearer: []
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - visitante_id
            - atividade_id
          properties:
            visitante_id:
              type: integer
              example: 1
            atividade_id:
              type: integer
              example: 1
            presente:
              type: boolean
              example: false
    responses:
      201:
        description: Inscrição criada com sucesso
      400:
        description: Dados inválidos
      401:
        description: Token JWT ausente ou inválido
      404:
        description: Visitante ou atividade não encontrado
      409:
        description: Inscrição duplicada ou vagas esgotadas
    """
    payload = request.get_json(silent=True)
    if payload is None:
        payload = {}

    try:
        dados = inscricao_schema.load(payload)
    except ValidationError as err:
        return jsonify({"erro": "Dados inválidos", "detalhes": err.messages}), 400

    visitante = db.session.get(Visitante, dados["visitante_id"])
    if not visitante:
        return jsonify({"erro": "Visitante não encontrado."}), 404

    atividade = db.session.get(Atividade, dados["atividade_id"])
    if not atividade:
        return jsonify({"erro": "Atividade não encontrada."}), 404

    inscricao_existente = db.session.scalar(
        db.select(Inscricao).filter_by(
            visitante_id=visitante.id,
            atividade_id=atividade.id,
        )
    )
    if inscricao_existente:
        return jsonify({"erro": "Já existe inscrição deste visitante nesta atividade."}), 409

    total_inscritos = db.session.scalar(
        db.select(db.func.count(Inscricao.id)).filter_by(atividade_id=atividade.id)
    )
    if total_inscritos >= atividade.vagas:
        return jsonify({"erro": "Vagas esgotadas"}), 409

    inscricao = Inscricao(
        visitante_id=visitante.id,
        atividade_id=atividade.id,
        presente=dados.get("presente", False),
    )
    db.session.add(inscricao)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"erro": "Já existe inscrição deste visitante nesta atividade."}), 409

    return jsonify(inscricao_schema.dump(inscricao)), 201


@inscricoes_bp.patch("/<int:inscricao_id>")
@jwt_required()
def atualizar_presenca_inscricao(inscricao_id):
    """
    Atualiza o status de presença de uma inscrição.
    ---
    tags:
      - Inscrições
    security:
      - Bearer: []
    parameters:
      - in: path
        name: inscricao_id
        type: integer
        required: true
        description: ID da inscrição
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - presente
          properties:
            presente:
              type: boolean
              example: true
    responses:
      200:
        description: Presença da inscrição atualizada com sucesso
      400:
        description: Dados inválidos
      401:
        description: Token JWT ausente ou inválido
      404:
        description: Inscrição não encontrada
    """
    inscricao = db.session.get(Inscricao, inscricao_id)
    if not inscricao:
        return jsonify({"erro": "Inscrição não encontrada."}), 404

    payload = request.get_json(silent=True)
    if payload is None:
        payload = {}

    try:
        dados = inscricao_presenca_schema.load(payload)
    except ValidationError as err:
        return jsonify({"erro": "Dados inválidos", "detalhes": err.messages}), 400

    inscricao.presente = dados["presente"]
    db.session.commit()

    return jsonify(inscricao_schema.dump(inscricao)), 200


@inscricoes_bp.delete("/<int:inscricao_id>")
@jwt_required()
def deletar_inscricao(inscricao_id):
    """
    Remove uma inscrição existente.
    ---
    tags:
      - Inscrições
    security:
      - Bearer: []
    parameters:
      - in: path
        name: inscricao_id
        type: integer
        required: true
        description: ID da inscrição
    responses:
      200:
        description: Inscrição removida com sucesso
      401:
        description: Token JWT ausente ou inválido
      404:
        description: Inscrição não encontrada
    """
    inscricao = db.session.get(Inscricao, inscricao_id)
    if not inscricao:
        return jsonify({"erro": "Inscrição não encontrada."}), 404

    db.session.delete(inscricao)
    db.session.commit()

    return jsonify({"mensagem": "Inscrição removida com sucesso."}), 200
