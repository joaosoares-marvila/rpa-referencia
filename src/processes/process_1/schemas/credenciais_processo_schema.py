from pydantic import BaseModel

from src.common.schemas import CredenciaisSchema


class CredenciaisProcessoSchema(BaseModel):
    """Credenciais usadas somente pelo processo 1.

    Attributes:
        iprocess_web (CredenciaisSchema): Login e senha do iProcess Web.
    """

    iprocess_web: CredenciaisSchema
