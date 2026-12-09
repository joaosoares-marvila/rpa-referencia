from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

FORMATOS_DATA = ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%d/%m/%Y")


class DespesaSchema(BaseModel):
    """Uma linha do relatório de despesas. Cada campo tem como alias a coluna correspondente da planilha.

    Attributes:
        id (str): Identificador da despesa (coluna `Id`).
        data (date): Data da despesa (coluna `Date`), obrigatória. Aceita `DD/MM/AAAA`, `AAAA-MM-DD` e
            `AAAA-MM-DD HH:MM:SS`.
        solicitante (str): Nome de quem solicitou a despesa (coluna `Requester`).
        categoria (str): Categoria da despesa (coluna `Category`).
        valor (Decimal): Valor da despesa (coluna `Value`).
        descricao (str | None): Descrição da despesa (coluna `Description`).
        status (str | None): Resultado do registro no iProcess Web (coluna `Status`).
    """

    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(alias="Id")
    data: date = Field(alias="Date")
    solicitante: str = Field(alias="Requester")
    categoria: str = Field(alias="Category")
    valor: Decimal = Field(alias="Value")
    descricao: str | None = Field(default=None, alias="Description")
    status: str | None = Field(default=None, alias="Status")

    @field_validator("data", mode="before")
    @classmethod
    def converter_data(cls, valor: Any) -> Any:
        """Converte o texto da data em `date`, testando os formatos de `FORMATOS_DATA` em ordem.
        Texto vazio é rejeitado, pois a data é obrigatória. Valores que não são texto seguem sem alteração.

        Args:
            valor (Any): Valor informado para o campo `data`.

        Raises:
            ValueError: Se o texto estiver vazio, só com espaços ou em nenhum dos formatos aceitos.

        Returns:
            Any: `date` quando o texto for convertido, ou o valor original quando não for texto. O pydantic valida o retorno.
        """
        if isinstance(valor, str):
            valor = valor.strip()
            if not valor:
                raise ValueError("A data da despesa é obrigatória.")
            for formato in FORMATOS_DATA:
                try:
                    return datetime.strptime(valor, formato).date()
                except ValueError:
                    continue
            raise ValueError(f"Data em formato não reconhecido | {valor}")
        return valor

    @field_validator("descricao", "status", mode="before")
    @classmethod
    def opcional_vazio_para_none(cls, valor: Any) -> Any:
        """Trata texto vazio ou só com espaços como ausência de valor. Valores que não são texto seguem sem alteração.

        Args:
            valor (Any): Valor informado para o campo opcional.

        Returns:
            Any: `None` quando o texto estiver vazio, ou o valor original caso contrário. O pydantic valida o retorno.
        """
        if isinstance(valor, str) and not valor.strip():
            return None
        return valor

    @field_validator("id", "solicitante", "categoria")
    @classmethod
    def validar_obrigatorio(cls, valor: str) -> str:
        """Garante que o campo obrigatório não está vazio nem só com espaços.

        Args:
            valor (str): Valor informado para o campo.

        Raises:
            ValueError: Se o campo estiver vazio ou só com espaços.

        Returns:
            str: O valor informado, sem alteração.
        """
        if not valor.strip():
            raise ValueError("O campo não pode estar vazio.")
        return valor
