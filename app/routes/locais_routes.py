from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from marshmallow import ValidationError
from sqlalchemy.exc import IntegrityError

from app import db
from app.models import Atividade, Local
from app.schemas.local_schema import LocalSchema

locais_bp = Blueprint("locais", __name__, url_prefix="/api/locais")
local_schema = LocalSchema()
locais_schema = LocalSchema(many=True)


def _atualizar_local(local_id: int, partial: bool):
    local = db.session.get(Local, local_id)
    if not local:
        return jsonify({"erro": "Local não encontrado."}), 404

    payload = request.get_json(silent=True)
    if payload is None:
        payload = {}

    if partial and isinstance(payload, dict) and not payload:
        return jsonify({
            "erro": "Dados inválidos",
            "detalhes": {"_schema": ["Informe ao menos um campo para atualização."]},
        }), 400

    try:
        dados = local_schema.load(payload, partial=partial)
    except ValidationError as err:
        return jsonify({"erro": "Dados inválidos", "detalhes": err.messages}), 400

    if "nome" in dados:
        existente = db.session.scalar(
            db.select(Local).where(Local.nome == dados["nome"], Local.id != local.id)
        )
        if existente:
            return jsonify({"erro": "Já existe um local cadastrado com este nome."}), 409

    for campo, valor in dados.items():
        setattr(local, campo, valor)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"erro": "Já existe um local cadastrado com este nome."}), 409

    return jsonify(local_schema.dump(local)), 200


@locais_bp.get("")
def listar_locais():
    """
    Lista todos os locais cadastrados.
    ---
    tags:
      - Locais
    responses:
      200:
        description: Lista de locais retornada com sucesso
        schema:
          type: array
          items:
            type: object
            properties:
              id:
                type: integer
                example: 1
              nome:
                type: string
                example: Auditório Principal
              bloco:
                type: string
                example: Bloco A
              capacidade:
                type: integer
                example: 120
              created_at:
                type: string
                format: date-time
    """
    locais = db.session.scalars(db.select(Local).order_by(Local.id)).all()
    return jsonify(locais_schema.dump(locais)), 200


@locais_bp.get("/<int:local_id>")
def buscar_local(local_id):
    """
    Busca um local específico pelo ID.
    ---
    tags:
      - Locais
    parameters:
      - name: local_id
        in: path
        type: integer
        required: true
        description: ID do local
    responses:
      200:
        description: Local encontrado com sucesso
        schema:
          type: object
          properties:
            id:
              type: integer
              example: 1
            nome:
              type: string
              example: Auditório Principal
            bloco:
              type: string
              example: Bloco A
            capacidade:
              type: integer
              example: 120
            created_at:
              type: string
              format: date-time
      404:
        description: Local não encontrado
    """
    local = db.session.get(Local, local_id)
    if not local:
        return jsonify({"erro": "Local não encontrado."}), 404

    return jsonify(local_schema.dump(local)), 200


@locais_bp.post("")
@jwt_required()
def criar_local():
    """
    Cadastra um novo local.
    ---
    tags:
      - Locais
    security:
      - Bearer: []
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - nome
            - bloco
            - capacidade
          properties:
            nome:
              type: string
              example: Auditório Principal
            bloco:
              type: string
              example: Bloco A
            capacidade:
              type: integer
              minimum: 1
              example: 120
    responses:
      201:
        description: Local criado com sucesso
      400:
        description: Dados inválidos
      401:
        description: Token JWT ausente ou inválido
      409:
        description: Já existe um local cadastrado com este nome
    """
    payload = request.get_json(silent=True)
    if payload is None:
        payload = {}

    try:
        dados = local_schema.load(payload)
    except ValidationError as err:
        return jsonify({"erro": "Dados inválidos", "detalhes": err.messages}), 400

    existente = db.session.scalar(db.select(Local).filter_by(nome=dados["nome"]))
    if existente:
        return jsonify({"erro": "Já existe um local cadastrado com este nome."}), 409

    novo_local = Local(
        nome=dados["nome"],
        bloco=dados["bloco"],
        capacidade=dados["capacidade"],
    )

    try:
        db.session.add(novo_local)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"erro": "Já existe um local cadastrado com este nome."}), 409

    return jsonify(local_schema.dump(novo_local)), 201


@locais_bp.put("/<int:local_id>")
@jwt_required()
def atualizar_local_completo(local_id):
    """
    Atualiza todos os dados de um local existente.
    ---
    tags:
      - Locais
    security:
      - Bearer: []
    parameters:
      - name: local_id
        in: path
        type: integer
        required: true
        description: ID do local
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - nome
            - bloco
            - capacidade
          properties:
            nome:
              type: string
              example: Auditório Principal
            bloco:
              type: string
              example: Bloco A
            capacidade:
              type: integer
              minimum: 1
              example: 150
    responses:
      200:
        description: Local atualizado com sucesso
      400:
        description: Dados inválidos
      401:
        description: Token JWT ausente ou inválido
      404:
        description: Local não encontrado
      409:
        description: Já existe um local cadastrado com este nome
    """
    return _atualizar_local(local_id, partial=False)


@locais_bp.patch("/<int:local_id>")
@jwt_required()
def atualizar_local_parcial(local_id):
    """
    Atualiza parcialmente os dados de um local existente.
    ---
    tags:
      - Locais
    security:
      - Bearer: []
    parameters:
      - name: local_id
        in: path
        type: integer
        required: true
        description: ID do local
      - in: body
        name: body
        required: true
        schema:
          type: object
          properties:
            nome:
              type: string
              example: Laboratório de Informática 01
            bloco:
              type: string
              example: Bloco B
            capacidade:
              type: integer
              minimum: 1
              example: 40
    responses:
      200:
        description: Local atualizado com sucesso
      400:
        description: Dados inválidos
      401:
        description: Token JWT ausente ou inválido
      404:
        description: Local não encontrado
      409:
        description: Já existe um local cadastrado com este nome
    """
    return _atualizar_local(local_id, partial=True)


@locais_bp.delete("/<int:local_id>")
@jwt_required()
def remover_local(local_id):
    """
    Remove um local pelo ID.
    ---
    tags:
      - Locais
    security:
      - Bearer: []
    parameters:
      - name: local_id
        in: path
        type: integer
        required: true
        description: ID do local
    responses:
      200:
        description: Local removido com sucesso
      401:
        description: Token JWT ausente ou inválido
      404:
        description: Local não encontrado
      409:
        description: Não é possível remover um local vinculado a atividades
    """
    local = db.session.get(Local, local_id)
    if not local:
        return jsonify({"erro": "Local não encontrado."}), 404

    possui_atividades = db.session.scalar(
        db.select(Atividade.id).filter_by(local_id=local.id).limit(1)
    )
    if possui_atividades is not None:
        return jsonify({
            "erro": "Não é possível remover um local vinculado a atividades.",
        }), 409

    try:
        db.session.delete(local)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({
            "erro": "Não é possível remover um local vinculado a atividades.",
        }), 409

    return jsonify({"mensagem": "Local removido com sucesso."}), 200
