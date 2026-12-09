from datetime import date, datetime
from pathlib import Path

import pandas as pd
from loguru import logger
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_fixed

from src.processes.process_1.schemas import DespesaSchema


class RelatorioDespesasExcel:
    """Planilha de despesas (`expenses.xlsx`): leitura das despesas e gravação do status de cada uma."""

    def __init__(self, caminho_arquivo: Path | str) -> None:
        self.__caminho_arquivo = Path(caminho_arquivo)

    def ler(self) -> list[DespesaSchema]:
        """Lê o relatório de despesas e converte cada linha em um DespesaSchema.

        Raises:
            Exception: Se ocorrer algum erro durante a leitura ou validação, uma exceção será lançada com a mensagem de erro.

        Returns:
            list[DespesaSchema]: Despesas contidas no arquivo.
        """
        try:
            logger.info(f"Lendo relatório de despesas | {self.__caminho_arquivo}")

            tabela = pd.read_excel(io=self.__caminho_arquivo, dtype=str, keep_default_na=False)

            ids = tabela["Id"].str.strip()
            ids_repetidos = sorted(ids[ids.duplicated()].unique())
            if ids_repetidos:
                raise ValueError(f"Ids repetidos no relatório de despesas | {', '.join(ids_repetidos)}")

            despesas = [DespesaSchema(**linha) for linha in tabela.to_dict(orient="records")]

            logger.info(f"Relatório de despesas lido com sucesso | {len(despesas)} despesas")
            return despesas

        except Exception as error:
            raise Exception(f"Erro inesperado ao ler relatório de despesas | {error}") from error

    @retry(
        retry=retry_if_exception_type(OSError),
        stop=stop_after_attempt(max_attempt_number=5),
        wait=wait_fixed(wait=10),
        before_sleep=lambda estado: logger.warning(
            f"Falha ao gravar o relatório de despesas, tentativa {estado.attempt_number} | {estado.outcome.exception()}"
        ),
        reraise=True,
    )
    def atualizar_despesas(self, despesas: list[DespesaSchema]) -> None:
        """Atualiza na planilha a linha de cada despesa, identificada pelo Id, e grava o arquivo uma única vez.

        Args:
            despesas (list[DespesaSchema]): Despesas com as informações atualizadas.

        Raises:
            Exception: Se alguma despesa não for encontrada ou ocorrer algum erro ao salvar o arquivo.
        """
        try:
            logger.info(f"Atualizando {len(despesas)} despesas no relatório de despesas")

            with pd.ExcelFile(path_or_buffer=self.__caminho_arquivo) as arquivo:
                nome_aba = arquivo.sheet_names[0]

            tabela = pd.read_excel(io=self.__caminho_arquivo, dtype=str, keep_default_na=False)

            if "Id" not in tabela.columns:
                raise ValueError("Coluna 'Id' não encontrada no relatório")

            for despesa in despesas:
                linhas = tabela["Id"].str.strip() == despesa.id.strip()
                if not linhas.any():
                    raise ValueError(f"Despesa com Id {despesa.id} não encontrada no relatório")

                for coluna, valor in despesa.model_dump(by_alias=True).items():
                    if valor is None:
                        valor = ""
                    elif isinstance(valor, datetime):
                        valor = valor.strftime(format="%Y-%m-%d %H:%M:%S")
                    elif isinstance(valor, date):
                        valor = valor.strftime(format="%Y-%m-%d 00:00:00")
                    tabela.loc[linhas, coluna] = str(valor)

            tabela.to_excel(excel_writer=self.__caminho_arquivo, sheet_name=nome_aba, index=False)

            logger.info("Relatório de despesas atualizado com sucesso")

        except OSError:
            raise

        except Exception as error:
            raise Exception(f"Erro inesperado ao atualizar despesas no relatório de despesas | {error}") from error
