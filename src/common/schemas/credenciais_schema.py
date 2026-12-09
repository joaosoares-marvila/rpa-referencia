from pydantic import BaseModel, ConfigDict


class CredenciaisSchema(BaseModel):
    """Login e senha de uma credencial. O valor de entrada não aparece nas mensagens de erro de validação."""

    model_config = ConfigDict(hide_input_in_errors=True, str_min_length=1)

    login: str
    senha: str
