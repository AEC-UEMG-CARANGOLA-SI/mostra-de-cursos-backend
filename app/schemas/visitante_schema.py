from marshmallow import Schema, fields, pre_load, validate


class _BaseVisitanteSchema(Schema):
    @pre_load
    def strip_strings(self, data, **kwargs):
        if not isinstance(data, dict):
            return data

        cleaned = dict(data)
        for campo in ("nome", "email", "escola_origem"):
            if isinstance(cleaned.get(campo), str):
                cleaned[campo] = cleaned[campo].strip()
        return cleaned


class VisitanteSchema(_BaseVisitanteSchema):
    id = fields.Int(dump_only=True)
    nome = fields.Str(required=True, validate=validate.Length(min=1, max=150))
    email = fields.Email(required=True, validate=validate.Length(max=150))
    escola_origem = fields.Str(
        required=False,
        allow_none=True,
        load_default=None,
        validate=validate.Length(max=150),
    )
    consentimento_lgpd = fields.Bool(
        required=True,
        validate=validate.Equal(
            True,
            error="O consentimento LGPD é obrigatório para realizar o cadastro.",
        ),
    )
    data_consentimento = fields.DateTime(dump_only=True)
    created_at = fields.DateTime(dump_only=True)


class VisitanteUpdateSchema(_BaseVisitanteSchema):
    nome = fields.Str(required=True, validate=validate.Length(min=1, max=150))
    email = fields.Email(required=True, validate=validate.Length(max=150))
    escola_origem = fields.Str(
        required=False,
        allow_none=True,
        validate=validate.Length(max=150),
    )
    consentimento_lgpd = fields.Bool(
        required=False,
        validate=validate.Equal(
            True,
            error="O consentimento LGPD não pode ser definido como falso; utilize a exclusão (DELETE) para remover os dados.",
        ),
    )
