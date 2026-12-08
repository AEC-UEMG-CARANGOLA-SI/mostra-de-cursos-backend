from datetime import timezone
from marshmallow import (
    Schema,
    ValidationError,
    fields,
    post_load,
    pre_load,
    validate,
    validates_schema,
)

TIPOS_VALIDOS = ("palestra", "oficina", "estande")


def _normalizar_datetime(valor):
    """Converte datetimes com fuso horário para UTC naive para compatibilidade com o banco."""
    if valor is not None and valor.tzinfo is not None:
        return valor.astimezone(timezone.utc).replace(tzinfo=None)
    return valor


class AtividadeSchema(Schema):
    """Schema de validação e serialização da entidade Atividade."""

    id = fields.Int(dump_only=True)
    titulo = fields.Str(required=True, validate=validate.Length(min=1, max=150))
    tipo = fields.Str(required=True, validate=validate.OneOf(TIPOS_VALIDOS))
    data_hora_inicio = fields.DateTime(required=True)
    data_hora_fim = fields.DateTime(required=True)
    vagas = fields.Int(required=True, strict=True, validate=validate.Range(min=1))
    curso_id = fields.Int(required=True, strict=True)
    local_id = fields.Int(required=True, strict=True)
    created_at = fields.DateTime(dump_only=True)

    @pre_load
    def strip_strings(self, data, **kwargs):
        if isinstance(data, dict):
            return {
                chave: valor.strip() if isinstance(valor, str) else valor
                for chave, valor in data.items()
            }
        return data

    @validates_schema
    def validar_datas(self, data, **kwargs):
        inicio = data.get("data_hora_inicio")
        fim = data.get("data_hora_fim")
        if inicio is not None and fim is not None:
            if _normalizar_datetime(fim) <= _normalizar_datetime(inicio):
                raise ValidationError(
                    "A data_hora_fim deve ser posterior à data_hora_inicio.",
                    field_name="data_hora_fim",
                )

    @post_load
    def normalizar_datas(self, data, **kwargs):
        for campo in ("data_hora_inicio", "data_hora_fim"):
            if campo in data and data[campo] is not None:
                data[campo] = _normalizar_datetime(data[campo])
        return data
