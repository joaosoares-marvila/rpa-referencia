from pydantic import BaseModel

from .credenciais_schema import CredenciaisSchema


class CredenciaisCompartilhadasSchema(BaseModel):
    """Credenciais usadas por todos os processos.

    Attributes:
        smtp (CredenciaisSchema): Login e senha do servidor SMTP.
    """

    smtp: CredenciaisSchema
