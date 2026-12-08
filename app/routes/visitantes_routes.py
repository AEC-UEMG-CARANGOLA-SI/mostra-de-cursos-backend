from datetime import datetime, timezone

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from marshmallow import ValidationError
from sqlalchemy.exc import IntegrityError

from app import db
from app.models import Visitante
from app.schemas.visitante_schema import VisitanteSchema, VisitanteUpdateSchema

visitantes_bp = Blueprint("visitantes", __name__, url_prefix="/api")

visitante_schema = VisitanteSchema()
visitantes_schema = VisitanteSchema(many=True)
visitante_update_schema = VisitanteUpdateSchema()


@visitantes_bp.get("/visitantes")
@jwt_required()
def listar_visitantes():
    """
    Lista todos os visitantes cadastrados (rota protegida - LGPD).
    ---
    tags:
      - Visitantes
    security:
      - Bearer: []
    responses:
      200:
        description: Lista de visitantes retornada com sucesso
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
                example: Lucas Silva
              email:
                type: string
                example: lucas@escola.mg.gov.br
              escola_origem:
                type: string
                example: E.E. Melo Viana
              consentimento_lgpd:
                type: boolean
                example: true
              data_consentimento:
                type: string
                format: date-time
              created_at:
                type: string
                format: date-time
      401:
        description: Token JWT ausente ou inválido
    """
    visitantes = db.session.scalars(
        db.select(Visitante).order_by(Visitante.id)
    ).all()
    return jsonify(visitantes_schema.dump(visitantes)), 200


@visitantes_bp.get("/visitantes/<int:visitante_id>")
@jwt_required()
def obter_visitante(visitante_id):
    """
    Busca um visitante pelo ID (rota protegida - LGPD).
    ---
    tags:
      - Visitantes
    security:
      - Bearer: []
    parameters:
      - in: path
        name: visitante_id
        type: integer
        required: true
        description: ID do visitante
    responses:
      200:
        description: Dados do visitante retornados com sucesso
      401:
        description: Token JWT ausente ou inválido
      404:
        description: Visitante não encontrado
    """
    visitante = db.session.get(Visitante, visitante_id)
    if not visitante:
        return jsonify({"erro": "Visitante não encontrado."}), 404

    return jsonify(visitante_schema.dump(visitante)), 200


@visitantes_bp.post("/visitantes")
def criar_visitante():
    """
    Cadastra um novo visitante mediante consentimento explícito da LGPD.
    ---
    tags:
      - Visitantes
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - nome
            - email
            - consentimento_lgpd
          properties:
            nome:
              type: string
              example: Maria Oliveira
            email:
              type: string
              example: maria@escola.mg.gov.br
            escola_origem:
              type: string
              example: E.E. Melo Viana
            consentimento_lgpd:
              type: boolean
              example: true
    responses:
      201:
        description: Visitante cadastrado com sucesso
      400:
        description: Dados inválidos ou consentimento LGPD não fornecido
      409:
        description: E-mail já cadastrado
    """
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        payload = {}

    try:
        dados = visitante_schema.load(payload)
    except ValidationError as err:
        return jsonify({"erro": "Dados inválidos", "detalhes": err.messages}), 400

    if not dados.get("consentimento_lgpd"):
        return (
            jsonify(
                {
                    "erro": "Dados inválidos",
                    "detalhes": {
                        "consentimento_lgpd": [
                            "O consentimento LGPD é obrigatório para realizar o cadastro."
                        ]
                    },
                }
            ),
            400,
        )

    existente = db.session.scalar(
        db.select(Visitante).filter_by(email=dados["email"])
    )
    if existente:
        return jsonify({"erro": "E-mail já cadastrado."}), 409

    visitante = Visitante(
        nome=dados["nome"],
        email=dados["email"],
        escola_origem=dados.get("escola_origem"),
        consentimento_lgpd=True,
        data_consentimento=datetime.now(timezone.utc),
    )

    try:
        db.session.add(visitante)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"erro": "E-mail já cadastrado."}), 409

    return jsonify(visitante_schema.dump(visitante)), 201


@visitantes_bp.put("/visitantes/<int:visitante_id>")
@jwt_required()
def atualizar_visitante_put(visitante_id):
    """
    Atualiza os dados completos de um visitante existente (rota protegida - LGPD).
    ---
    tags:
      - Visitantes
    security:
      - Bearer: []
    parameters:
      - in: path
        name: visitante_id
        type: integer
        required: true
        description: ID do visitante
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - nome
            - email
          properties:
            nome:
              type: string
              example: Maria Oliveira Atualizada
            email:
              type: string
              example: maria.nova@escola.mg.gov.br
            escola_origem:
              type: string
              example: E.E. João Belo
            consentimento_lgpd:
              type: boolean
              example: true
    responses:
      200:
        description: Visitante atualizado com sucesso
      400:
        description: Dados inválidos
      401:
        description: Token JWT ausente ou inválido
      404:
        description: Visitante não encontrado
      409:
        description: E-mail já cadastrado para outro visitante
    """
    return _atualizar_visitante(visitante_id, partial=False)


@visitantes_bp.patch("/visitantes/<int:visitante_id>")
@jwt_required()
def atualizar_visitante_patch(visitante_id):
    """
    Atualiza parcialmente os dados de um visitante existente (rota protegida - LGPD).
    ---
    tags:
      - Visitantes
    security:
      - Bearer: []
    parameters:
      - in: path
        name: visitante_id
        type: integer
        required: true
        description: ID do visitante
      - in: body
        name: body
        required: true
        schema:
          type: object
          properties:
            nome:
              type: string
              example: Maria Oliveira
            email:
              type: string
              example: maria.parcial@escola.mg.gov.br
            escola_origem:
              type: string
              example: E.E. João Belo
            consentimento_lgpd:
              type: boolean
              example: true
    responses:
      200:
        description: Visitante atualizado com sucesso
      400:
        description: Dados inválidos
      401:
        description: Token JWT ausente ou inválido
      404:
        description: Visitante não encontrado
      409:
        description: E-mail já cadastrado para outro visitante
    """
    return _atualizar_visitante(visitante_id, partial=True)


def _atualizar_visitante(visitante_id, partial=False):
    visitante = db.session.get(Visitante, visitante_id)
    if not visitante:
        return jsonify({"erro": "Visitante não encontrado."}), 404

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        payload = {}

    if partial and not payload:
        return (
            jsonify(
                {
                    "erro": "Dados inválidos",
                    "detalhes": {
                        "body": ["Informe ao menos um campo para atualização."]
                    },
                }
            ),
            400,
        )

    try:
        dados = visitante_update_schema.load(payload, partial=partial)
    except ValidationError as err:
        return jsonify({"erro": "Dados inválidos", "detalhes": err.messages}), 400

    novo_email = dados.get("email")
    if novo_email and novo_email != visitante.email:
        existente = db.session.scalar(
            db.select(Visitante).filter_by(email=novo_email)
        )
        if existente:
            return jsonify({"erro": "E-mail já cadastrado."}), 409

    if "nome" in dados:
        visitante.nome = dados["nome"]
    if "email" in dados:
        visitante.email = dados["email"]
    if "escola_origem" in dados:
        visitante.escola_origem = dados["escola_origem"]
    if "consentimento_lgpd" in dados and dados["consentimento_lgpd"] is True:
        visitante.consentimento_lgpd = True
        if visitante.data_consentimento is None:
            visitante.data_consentimento = datetime.now(timezone.utc)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"erro": "E-mail já cadastrado."}), 409

    return jsonify(visitante_schema.dump(visitante)), 200


@visitantes_bp.delete("/visitantes/<int:visitante_id>")
@jwt_required()
def deletar_visitante(visitante_id):
    """
    Exclui um visitante e todas as suas inscrições vinculadas (direito de exclusão - LGPD).
    ---
    tags:
      - Visitantes
    security:
      - Bearer: []
    parameters:
      - in: path
        name: visitante_id
        type: integer
        required: true
        description: ID do visitante
    responses:
      200:
        description: Visitante e suas inscrições excluídos com sucesso
      401:
        description: Token JWT ausente ou inválido
      404:
        description: Visitante não encontrado
    """
    visitante = db.session.get(Visitante, visitante_id)
    if not visitante:
        return jsonify({"erro": "Visitante não encontrado."}), 404

    db.session.delete(visitante)
    db.session.commit()

    return jsonify({"mensagem": "Visitante e suas inscrições excluídos com sucesso."}), 200
