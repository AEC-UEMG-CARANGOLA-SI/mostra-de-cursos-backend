from marshmallow import Schema, fields, pre_load, validate


class LocalSchema(Schema):
    id = fields.Int(dump_only=True)
    nome = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=150),
    )
    bloco = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=50),
    )
    capacidade = fields.Int(
        required=True,
        strict=True,
        validate=validate.Range(min=1),
    )
    created_at = fields.DateTime(dump_only=True)

    @pre_load
    def strip_strings(self, data, **kwargs):
        if isinstance(data, dict):
            cleaned = dict(data)
            for field_name in ("nome", "bloco"):
                if field_name in cleaned and isinstance(cleaned[field_name], str):
                    cleaned[field_name] = cleaned[field_name].strip()
            return cleaned
        return data
