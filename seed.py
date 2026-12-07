from datetime import datetime, timezone
from werkzeug.security import generate_password_hash
from loguru import logger

from app import create_app, db
from app.models import Usuario, Curso, Local, Visitante, Atividade, Inscricao

app = create_app()


def seed_database():
    with app.app_context():
        logger.info("Iniciando seed da Mostra de Cursos...")

        # 1. Usuário Admin
        admin = db.session.scalar(db.select(Usuario).filter_by(email="admin@uemg.br"))
        if not admin:
            admin = Usuario(
                nome="Administrador Mostra UEMG",
                email="admin@uemg.br",
                senha_hash=generate_password_hash("Admin123"),
                role="admin",
            )
            db.session.add(admin)

        # 2. Curso exemplo
        curso = db.session.scalar(db.select(Curso).filter_by(nome="Sistemas de Informação"))
        if not curso:
            curso = Curso(
                nome="Sistemas de Informação",
                modalidade="presencial",
                turno="noturno",
                coordenador="Coordenação SI - Carangola",
                descricao="Bacharelado voltado ao desenvolvimento de software e gestão de TI.",
            )
            db.session.add(curso)

        # 3. Local exemplo
        local = db.session.scalar(db.select(Local).filter_by(nome="Auditório Principal"))
        if not local:
            local = Local(nome="Auditório Principal", bloco="Bloco A", capacidade=120)
            db.session.add(local)

        # 4. Visitante exemplo (com consentimento LGPD)
        visitante = db.session.scalar(db.select(Visitante).filter_by(email="visitante@escola.mg.gov.br"))
        if not visitante:
            visitante = Visitante(
                nome="Lucas Silva",
                email="visitante@escola.mg.gov.br",
                escola_origem="E.E. Melo Viana",
                consentimento_lgpd=True,
                data_consentimento=datetime.now(timezone.utc),
            )
            db.session.add(visitante)

        db.session.commit()

        # 5. Atividade exemplo
        atividade = db.session.scalar(db.select(Atividade).filter_by(titulo="Palestra de Abertura: Carreiras em TI"))
        if not atividade:
            atividade = Atividade(
                titulo="Palestra de Abertura: Carreiras em TI",
                tipo="palestra",
                data_hora_inicio=datetime(2026, 12, 15, 19, 0, 0),
                data_hora_fim=datetime(2026, 12, 15, 20, 30, 0),
                vagas=100,
                curso_id=curso.id,
                local_id=local.id,
            )
            db.session.add(atividade)
            db.session.commit()

        # 6. Inscrição exemplo
        inscricao = db.session.scalar(
            db.select(Inscricao).filter_by(visitante_id=visitante.id, atividade_id=atividade.id)
        )
        if not inscricao:
            inscricao = Inscricao(
                visitante_id=visitante.id,
                atividade_id=atividade.id,
                presente=False,
            )
            db.session.add(inscricao)
            db.session.commit()

        logger.success("Seed concluído! Login admin: admin@uemg.br / Admin123")


if __name__ == "__main__":
    seed_database()
    