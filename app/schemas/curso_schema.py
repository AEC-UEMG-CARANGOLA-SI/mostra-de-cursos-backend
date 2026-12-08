from marshmallow import Schema, fields, pre_load, validate

MODALIDADES_VALIDAS = ("presencial", "ead")
TURNOS_VALIDOS = ("matutino", "vespertino", "noturno")


class CursoSchema(Schema):
    id = fields.Int(dump_only=True)
    nome = fields.Str(required=True, validate=validate.Length(min=1, max=150))
    modalidade = fields.Str(required=True, validate=validate.OneOf(MODALIDADES_VALIDAS))
    turno = fields.Str(required=True, validate=validate.OneOf(TURNOS_VALIDOS))
    coordenador = fields.Str(required=True, validate=validate.Length(min=1, max=150))
    descricao = fields.Str(required=False, allow_none=True)
    created_at = fields.DateTime(dump_only=True)

    @pre_load
    def strip_strings(self, data, **kwargs):
        if isinstance(data, dict):
            return {
                chave: valor.strip() if isinstance(valor, str) else valor
                for chave, valor in data.items()
            }
        return data
