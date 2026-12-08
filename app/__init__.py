from flask import Flask, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from flasgger import Swagger
from werkzeug.middleware.proxy_fix import ProxyFix

from config import Config

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()

SWAGGER_TEMPLATE = {
    "swagger": "2.0",
    "info": {
        "title": "API Mostra de Cursos - AEC UEMG",
        "description": "API RESTful para gerenciamento de cursos, locais, visitantes, atividades e inscrições.",
        "version": "1.0.0",
    },
    "securityDefinitions": {
        "Bearer": {
            "type": "apiKey",
            "name": "Authorization",
            "in": "header",
            "description": "Informe: Bearer <seu_token_jwt>",
        }
    },
}


def create_app(config_class=Config):
    app = Flask(__name__)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)
    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    CORS(app)
    Swagger(app, template=SWAGGER_TEMPLATE)

    # Garante que o Flask-Migrate/Alembic enxergue todas as tabelas
    from app import models  # noqa: F401

    # Registro de Blueprints
    from app.routes.auth_routes import auth_bp
    from app.routes.visitantes_routes import visitantes_bp
    from app.routes.cursos_routes import cursos_bp
    from app.routes.inscricoes_routes import inscricoes_bp
    from app.routes.locais_routes import locais_bp
    from app.routes.atividades_routes import atividades_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(visitantes_bp)
    app.register_blueprint(cursos_bp)
    app.register_blueprint(inscricoes_bp)
    app.register_blueprint(locais_bp)
    app.register_blueprint(atividades_bp)

    # TODO (Grupo): registrar aqui os blueprints de cada módulo:
    # from app.routes.cursos_routes import cursos_bp
    # app.register_blueprint(cursos_bp)

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"}), 200

    return app