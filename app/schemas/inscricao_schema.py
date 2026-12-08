from marshmallow import Schema, fields, validate


class InscricaoSchema(Schema):
    id = fields.Int(dump_only=True)
    visitante_id = fields.Int(required=True, validate=validate.Range(min=1))
    atividade_id = fields.Int(required=True, validate=validate.Range(min=1))
    presente = fields.Bool(required=False, load_default=False)
    data_inscricao = fields.DateTime(dump_only=True)


class InscricaoPresencaSchema(Schema):
    presente = fields.Bool(required=True)


class InscricaoFiltroSchema(Schema):
    atividade_id = fields.Int(required=False, validate=validate.Range(min=1))
    visitante_id = fields.Int(required=False, validate=validate.Range(min=1))
