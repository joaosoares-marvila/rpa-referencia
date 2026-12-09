from pydantic import BaseModel, ConfigDict


class ParametrosEstaticosCompartilhadosSchema(BaseModel):
    """Parâmetros estáticos compartilhados por todos os processos, lidos do YAML de `resources/common`.

    Attributes:
        label_credenciais_smtp (str): Label da credencial SMTP no cofre do Maestro.
    """

    model_config = ConfigDict(str_strip_whitespace=True, str_min_length=1)

    label_credenciais_smtp: str
