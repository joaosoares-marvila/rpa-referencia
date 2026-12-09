import json
from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class NivelLog(StrEnum):
    """Nível de severidade de um log registrado no Maestro."""

    INFO = "INFO"
    SUCCESS = "SUCCESS"
    WARNING = "WARNING"
    ERROR = "ERROR"

    @classmethod
    def _missing_(cls, value: object) -> "NivelLog | None":
        try:
            if value == "CRITICAL":
                return cls.ERROR
            return None

        except Exception as error:
            raise Exception(f"Erro inesperado ao converter o nível de log | {error}") from error


class LogSchema(BaseModel):
    """Estrutura padrão de uma linha de log registrada no Maestro, comum a todos os processos.

    Attributes:
        nivel (NivelLog): Nível de severidade do log.
        mensagem (str): Mensagem do log.
        horario (datetime): Data e hora do log. Padrão: momento da criação.
        extra (dict[str, object]): Informações adicionais do log (ex.: `{"cep": "01001000"}`).
    """

    nivel: NivelLog
    mensagem: str
    horario: datetime = Field(default_factory=datetime.now)
    extra: dict[str, object] = Field(default_factory=dict)

    def para_valores(self) -> dict[str, str]:
        """Converte o log para os valores de uma linha do log de tabela do Maestro.

        Raises:
            Exception: Se ocorrer algum erro inesperado ao converter o log.

        Returns:
            dict[str, str]: Valores no formato `{identificador da coluna: valor como texto}`. O `extra` é serializado em JSON.
        """
        try:
            return {
                "horario": f"{self.horario:%Y-%m-%d %H:%M:%S}",
                "nivel": self.nivel.name,
                "mensagem": self.mensagem,
                "extra": json.dumps(obj=self.extra, ensure_ascii=False, default=str),
            }

        except Exception as error:
            raise Exception(f"Erro inesperado ao converter o log para o Maestro | {error}") from error
