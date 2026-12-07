from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token
from marshmallow import ValidationError
from werkzeug.security import check_password_hash

from app import db
from app.models import Usuario
from app.schemas.auth_schema import LoginSchema

auth_bp = Blueprint("auth", __name__, url_prefix="/api")
login_schema = LoginSchema()


@auth_bp.post("/login")
def login():
    """
    Realiza login e retorna um token JWT.
    ---
    tags:
      - Autenticação
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - email
            - senha
          properties:
            email:
              type: string
              example: admin@uemg.br
            senha:
              type: string
              example: Admin123
    responses:
      200:
        description: Login realizado com sucesso
      400:
        description: Dados inválidos
      401:
        description: Credenciais incorretas
    """
    payload = request.get_json(silent=True) or {}

    try:
        dados = login_schema.load(payload)
    except ValidationError as err:
        return jsonify({"erro": "Dados inválidos", "detalhes": err.messages}), 400

    usuario = db.session.scalar(db.select(Usuario).filter_by(email=dados["email"]))
    if not usuario or not check_password_hash(usuario.senha_hash, dados["senha"]):
        return jsonify({"erro": "E-mail ou senha incorretos."}), 401

    token = create_access_token(
        identity=str(usuario.id),
        additional_claims={"role": usuario.role, "email": usuario.email},
    )

    return jsonify({
        "mensagem": "Login realizado com sucesso!",
        "access_token": token,
        "usuario": {
            "id": usuario.id,
            "nome": usuario.nome,
            "email": usuario.email,
            "role": usuario.role,
        },
    }), 200
