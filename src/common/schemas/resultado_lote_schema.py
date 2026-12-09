from pydantic import BaseModel, Field, model_validator


class ResultadoLoteSchema(BaseModel):
    """Contagem dos itens de um lote processado por uma tarefa.

    Attributes:
        total (int): Quantidade de itens do lote.
        processados (int): Quantidade de itens processados com sucesso.
        falhas (int): Quantidade de itens que falharam.
    """

    total: int = Field(default=0, ge=0)
    processados: int = Field(default=0, ge=0)
    falhas: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def validar_soma(self) -> "ResultadoLoteSchema":
        """Valida que o total é igual à soma dos itens processados e com falha.

        Raises:
            ValueError: Se o total for diferente da soma de processados e falhas.

        Returns:
            ResultadoLoteSchema: O próprio resultado validado.
        """
        if self.total != self.processados + self.falhas:
            raise ValueError(
                f"O total ({self.total}) deve ser igual à soma de processados ({self.processados}) e falhas ({self.falhas})."
            )
        return self
