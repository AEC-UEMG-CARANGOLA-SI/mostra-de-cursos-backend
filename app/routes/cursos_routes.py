from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from marshmallow import ValidationError
from sqlalchemy.exc import IntegrityError

from app import db
from app.models import Atividade, Curso
from app.schemas.curso_schema import (
    MODALIDADES_VALIDAS,
    TURNOS_VALIDOS,
    CursoSchema,
)

cursos_bp = Blueprint("cursos", __name__, url_prefix="/api/cursos")
curso_schema = CursoSchema()
cursos_schema = CursoSchema(many=True)

ERRO_CURSO_NAO_ENCONTRADO = "Curso não encontrado."
ERRO_NOME_DUPLICADO = "Já existe um curso cadastrado com esse nome."
ERRO_ATIVIDADES_VINCULADAS = (
    "Não é possível remover um curso que possui atividades vinculadas."
)


def _carregar_payload_curso(partial=False):
    payload = request.get_json(silent=True)
    if payload is None:
        payload = {}

    try:
        dados = curso_schema.load(payload, partial=partial)
    except ValidationError as err:
        return None, (jsonify({"erro": "Dados inválidos", "detalhes": err.messages}), 400)

    if partial and not dados:
        return None, (
            jsonify({
                "erro": "Dados inválidos",
                "detalhes": {"_schema": ["Informe ao menos um campo para atualização."]},
            }),
            400,
        )

    return dados, None


def _existe_curso_com_nome(nome, ignorar_id=None):
    curso_existente = db.session.scalar(db.select(Curso).filter_by(nome=nome))
    if not curso_existente:
        return False
    return ignorar_id is None or curso_existente.id != ignorar_id


def _possui_atividades_vinculadas(curso_id):
    return (
        db.session.scalar(
            db.select(Atividade.id).filter_by(curso_id=curso_id).limit(1)
        )
        is not None
    )


@cursos_bp.get("")
def listar_cursos():
    """
    Lista todos os cursos cadastrados, com filtros opcionais.
    ---
    tags:
      - Cursos
    parameters:
      - in: query
        name: modalidade
        type: string
        enum: [presencial, ead]
        required: false
        description: Filtra cursos pela modalidade
      - in: query
        name: turno
        type: string
        enum: [matutino, vespertino, noturno]
        required: false
        description: Filtra cursos pelo turno
      - in: query
        name: nome
        type: string
        required: false
        description: Filtra cursos por correspondência parcial no nome (case-insensitive)
    responses:
      200:
        description: Lista de cursos retornada com sucesso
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
                example: Sistemas de Informação
              modalidade:
                type: string
                enum: [presencial, ead]
                example: presencial
              turno:
                type: string
                enum: [matutino, vespertino, noturno]
                example: noturno
              coordenador:
                type: string
                example: Coordenação SI - Carangola
              descricao:
                type: string
                example: Bacharelado voltado ao desenvolvimento de software e gestão de TI.
              created_at:
                type: string
                format: date-time
      400:
        description: Parâmetro de filtro inválido
        schema:
          type: object
          properties:
            erro:
              type: string
              example: Dados inválidos
            detalhes:
              type: object
    """
    modalidade = request.args.get("modalidade", type=str)
    turno = request.args.get("turno", type=str)
    nome = request.args.get("nome", type=str)

    query = db.select(Curso)

    if modalidade is not None and modalidade.strip():
        modalidade_norm = modalidade.strip().lower()
        if modalidade_norm not in MODALIDADES_VALIDAS:
            return jsonify({
                "erro": "Dados inválidos",
                "detalhes": {
                    "modalidade": [
                        f"Deve ser um dos valores: {', '.join(MODALIDADES_VALIDAS)}."
                    ]
                },
            }), 400
        query = query.where(Curso.modalidade == modalidade_norm)

    if turno is not None and turno.strip():
        turno_norm = turno.strip().lower()
        if turno_norm not in TURNOS_VALIDOS:
            return jsonify({
                "erro": "Dados inválidos",
                "detalhes": {
                    "turno": [
                        f"Deve ser um dos valores: {', '.join(TURNOS_VALIDOS)}."
                    ]
                },
            }), 400
        query = query.where(Curso.turno == turno_norm)

    if nome is not None and nome.strip():
        query = query.where(Curso.nome.ilike(f"%{nome.strip()}%"))

    cursos = db.session.scalars(query.order_by(Curso.id)).all()
    return jsonify(cursos_schema.dump(cursos)), 200


@cursos_bp.get("/<int:curso_id>")
def buscar_curso(curso_id):
    """
    Busca um curso específico pelo ID.
    ---
    tags:
      - Cursos
    parameters:
      - in: path
        name: curso_id
        type: integer
        required: true
        description: ID do curso
    responses:
      200:
        description: Curso encontrado
        schema:
          type: object
          properties:
            id:
              type: integer
              example: 1
            nome:
              type: string
              example: Sistemas de Informação
            modalidade:
              type: string
              enum: [presencial, ead]
              example: presencial
            turno:
              type: string
              enum: [matutino, vespertino, noturno]
              example: noturno
            coordenador:
              type: string
              example: Coordenação SI - Carangola
            descricao:
              type: string
              example: Bacharelado voltado ao desenvolvimento de software e gestão de TI.
            created_at:
              type: string
              format: date-time
      404:
        description: Curso não encontrado
    """
    curso = db.session.get(Curso, curso_id)
    if not curso:
        return jsonify({"erro": ERRO_CURSO_NAO_ENCONTRADO}), 404

    return jsonify(curso_schema.dump(curso)), 200


@cursos_bp.post("")
@jwt_required()
def criar_curso():
    """
    Cadastra um novo curso.
    ---
    tags:
      - Cursos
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
            - modalidade
            - turno
            - coordenador
          properties:
            nome:
              type: string
              example: Sistemas de Informação
            modalidade:
              type: string
              enum: [presencial, ead]
              example: presencial
            turno:
              type: string
              enum: [matutino, vespertino, noturno]
              example: noturno
            coordenador:
              type: string
              example: Coordenação SI - Carangola
            descricao:
              type: string
              example: Bacharelado voltado ao desenvolvimento de software e gestão de TI.
    responses:
      201:
        description: Curso criado com sucesso
        schema:
          type: object
          properties:
            id:
              type: integer
              example: 1
            nome:
              type: string
              example: Sistemas de Informação
            modalidade:
              type: string
              enum: [presencial, ead]
              example: presencial
            turno:
              type: string
              enum: [matutino, vespertino, noturno]
              example: noturno
            coordenador:
              type: string
              example: Coordenação SI - Carangola
            descricao:
              type: string
              example: Bacharelado voltado ao desenvolvimento de software e gestão de TI.
            created_at:
              type: string
              format: date-time
      400:
        description: Dados inválidos
        schema:
          type: object
          properties:
            erro:
              type: string
              example: Dados inválidos
            detalhes:
              type: object
      401:
        description: Token JWT ausente ou inválido
      409:
        description: Já existe um curso cadastrado com esse nome
        schema:
          type: object
          properties:
            erro:
              type: string
              example: Já existe um curso cadastrado com esse nome.
    """
    dados, erro = _carregar_payload_curso()
    if erro:
        return erro

    if _existe_curso_com_nome(dados["nome"]):
        return jsonify({"erro": ERRO_NOME_DUPLICADO}), 409

    curso = Curso(**dados)
    db.session.add(curso)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"erro": ERRO_NOME_DUPLICADO}), 409

    return jsonify(curso_schema.dump(curso)), 201


@cursos_bp.put("/<int:curso_id>")
@jwt_required()
def atualizar_curso(curso_id):
    """
    Atualiza todos os dados de um curso existente.
    ---
    tags:
      - Cursos
    security:
      - Bearer: []
    parameters:
      - in: path
        name: curso_id
        type: integer
        required: true
        description: ID do curso
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - nome
            - modalidade
            - turno
            - coordenador
          properties:
            nome:
              type: string
              example: Sistemas de Informação
            modalidade:
              type: string
              enum: [presencial, ead]
              example: presencial
            turno:
              type: string
              enum: [matutino, vespertino, noturno]
              example: noturno
            coordenador:
              type: string
              example: Coordenação SI - Carangola
            descricao:
              type: string
              example: Bacharelado voltado ao desenvolvimento de software e gestão de TI.
    responses:
      200:
        description: Curso atualizado com sucesso
      400:
        description: Dados inválidos
      401:
        description: Token JWT ausente ou inválido
      404:
        description: Curso não encontrado
      409:
        description: Já existe um curso cadastrado com esse nome
    """
    curso = db.session.get(Curso, curso_id)
    if not curso:
        return jsonify({"erro": ERRO_CURSO_NAO_ENCONTRADO}), 404

    dados, erro = _carregar_payload_curso()
    if erro:
        return erro

    if _existe_curso_com_nome(dados["nome"], ignorar_id=curso.id):
        return jsonify({"erro": ERRO_NOME_DUPLICADO}), 409

    curso.nome = dados["nome"]
    curso.modalidade = dados["modalidade"]
    curso.turno = dados["turno"]
    curso.coordenador = dados["coordenador"]
    curso.descricao = dados.get("descricao")

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"erro": ERRO_NOME_DUPLICADO}), 409

    return jsonify(curso_schema.dump(curso)), 200


@cursos_bp.patch("/<int:curso_id>")
@jwt_required()
def atualizar_curso_parcial(curso_id):
    """
    Atualiza parcialmente os dados de um curso existente.
    ---
    tags:
      - Cursos
    security:
      - Bearer: []
    parameters:
      - in: path
        name: curso_id
        type: integer
        required: true
        description: ID do curso
      - in: body
        name: body
        required: true
        schema:
          type: object
          properties:
            nome:
              type: string
              example: Sistemas de Informação
            modalidade:
              type: string
              enum: [presencial, ead]
              example: ead
            turno:
              type: string
              enum: [matutino, vespertino, noturno]
              example: matutino
            coordenador:
              type: string
              example: Nova Coordenação
            descricao:
              type: string
              example: Descrição atualizada do curso.
    responses:
      200:
        description: Curso atualizado com sucesso
      400:
        description: Dados inválidos
      401:
        description: Token JWT ausente ou inválido
      404:
        description: Curso não encontrado
      409:
        description: Já existe um curso cadastrado com esse nome
    """
    curso = db.session.get(Curso, curso_id)
    if not curso:
        return jsonify({"erro": ERRO_CURSO_NAO_ENCONTRADO}), 404

    dados, erro = _carregar_payload_curso(partial=True)
    if erro:
        return erro

    if "nome" in dados and _existe_curso_com_nome(dados["nome"], ignorar_id=curso.id):
        return jsonify({"erro": ERRO_NOME_DUPLICADO}), 409

    for campo, valor in dados.items():
        setattr(curso, campo, valor)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"erro": ERRO_NOME_DUPLICADO}), 409

    return jsonify(curso_schema.dump(curso)), 200


@cursos_bp.delete("/<int:curso_id>")
@jwt_required()
def deletar_curso(curso_id):
    """
    Remove um curso existente.
    ---
    tags:
      - Cursos
    security:
      - Bearer: []
    parameters:
      - in: path
        name: curso_id
        type: integer
        required: true
        description: ID do curso
    responses:
      200:
        description: Curso removido com sucesso
        schema:
          type: object
          properties:
            mensagem:
              type: string
              example: Curso removido com sucesso.
      401:
        description: Token JWT ausente ou inválido
      404:
        description: Curso não encontrado
        schema:
          type: object
          properties:
            erro:
              type: string
              example: Curso não encontrado.
      409:
        description: Não é possível remover um curso que possua atividades vinculadas
        schema:
          type: object
          properties:
            erro:
              type: string
              example: Não é possível remover um curso que possui atividades vinculadas.
    """
    curso = db.session.get(Curso, curso_id)
    if not curso:
        return jsonify({"erro": ERRO_CURSO_NAO_ENCONTRADO}), 404

    if _possui_atividades_vinculadas(curso.id):
        return jsonify({"erro": ERRO_ATIVIDADES_VINCULADAS}), 409

    try:
        db.session.delete(curso)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"erro": ERRO_ATIVIDADES_VINCULADAS}), 409

    return jsonify({"mensagem": "Curso removido com sucesso."}), 200
