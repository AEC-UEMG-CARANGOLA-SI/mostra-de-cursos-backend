from datetime import datetime, timezone
from sqlalchemy import UniqueConstraint
from app import db


class Usuario(db.Model):
    __tablename__ = "usuario"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), nullable=False, unique=True)
    senha_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(30), nullable=False, default="organizador")  # admin | organizador
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class Curso(db.Model):
    __tablename__ = "curso"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(150), nullable=False, unique=True)
    modalidade = db.Column(db.String(50), nullable=False)  # presencial | ead
    turno = db.Column(db.String(50), nullable=False)  # matutino | vespertino | noturno
    coordenador = db.Column(db.String(150), nullable=False)
    descricao = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    atividades = db.relationship("Atividade", backref="curso", lazy=True)


class Local(db.Model):
    __tablename__ = "local"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(150), nullable=False, unique=True)
    bloco = db.Column(db.String(50), nullable=False)
    capacidade = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    atividades = db.relationship("Atividade", backref="local", lazy=True)


class Visitante(db.Model):
    __tablename__ = "visitante"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), nullable=False, unique=True)
    escola_origem = db.Column(db.String(150), nullable=True)
    consentimento_lgpd = db.Column(db.Boolean, nullable=False, default=False)
    data_consentimento = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    inscricoes = db.relationship("Inscricao", backref="visitante", lazy=True, cascade="all, delete-orphan")


class Atividade(db.Model):
    __tablename__ = "atividade"

    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(150), nullable=False)
    tipo = db.Column(db.String(50), nullable=False)  # palestra | oficina | estande
    data_hora_inicio = db.Column(db.DateTime, nullable=False)
    data_hora_fim = db.Column(db.DateTime, nullable=False)
    vagas = db.Column(db.Integer, nullable=False)
    curso_id = db.Column(db.Integer, db.ForeignKey("curso.id"), nullable=False)
    local_id = db.Column(db.Integer, db.ForeignKey("local.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    inscricoes = db.relationship("Inscricao", backref="atividade", lazy=True, cascade="all, delete-orphan")


class Inscricao(db.Model):
    __tablename__ = "inscricao"

    id = db.Column(db.Integer, primary_key=True)
    visitante_id = db.Column(db.Integer, db.ForeignKey("visitante.id"), nullable=False)
    atividade_id = db.Column(db.Integer, db.ForeignKey("atividade.id"), nullable=False)
    presente = db.Column(db.Boolean, nullable=False, default=False)
    data_inscricao = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("visitante_id", "atividade_id", name="uq_inscricao_visitante_atividade"),
    )
    