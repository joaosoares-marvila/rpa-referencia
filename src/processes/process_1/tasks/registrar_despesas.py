from loguru import logger

from src.common.maestro import AlertType, BotcityMaestro
from src.common.schemas import ResultadoLoteSchema
from src.common.utils.exceptions import RegraNegocioError
from src.processes.process_1.apps import IprocessWeb
from src.processes.process_1.files import RelatorioDespesasExcel
from src.processes.process_1.schemas import DespesaSchema


def registrar_despesas(
    iprocess_web: IprocessWeb,
    despesas: list[DespesaSchema],
    relatorio_despesas_excel: RelatorioDespesasExcel,
    nome_processo: str,
) -> ResultadoLoteSchema:
    """Registra cada despesa no iProcess Web, reporta as falhas no log do Maestro e grava o status de todas na planilha.

    Falha em uma despesa é registrada (log e alerta no Maestro) e o lote segue. A planilha é gravada uma única vez, ao
    final do lote. Se a gravação falhar, a quantidade de despesas já registradas é informada no log e no alerta do
    Maestro, e o erro é relançado.

    Args:
        iprocess_web (IprocessWeb): Automação do iProcess Web, já autenticada.
        despesas (list[DespesaSchema]): Despesas que serão registradas.
        relatorio_despesas_excel (RelatorioDespesasExcel): Planilha onde o status de cada despesa é gravado.
        nome_processo (str): Nome do processo usado nos títulos dos alertas (ex.: "Registro de despesas no iProcess Web").

    Raises:
        Exception: Se ocorrer algum erro inesperado fora do registro de uma despesa, ou se a planilha não puder ser gravada,
            uma exceção será lançada com a mensagem de erro.

    Returns:
        ResultadoLoteSchema: Quantidade de despesas, de despesas registradas com sucesso e de despesas com falha.
    """
    try:
        logger.info("Iniciando registro de despesas")

        processados = 0
        falhas = 0

        for despesa in despesas:
            try:
                despesa.status = iprocess_web.registrar_despesa(despesa=despesa)
                processados += 1
                logger.success(despesa)

            except Exception as error:
                falhas += 1
                if isinstance(error, RegraNegocioError):
                    despesa.status = str(error)
                    tipo_alerta = AlertType.WARN
                    logger.warning(despesa)

                else:
                    despesa.status = f"Erro inesperado | {str(error)}"
                    logger.error(despesa)
                    tipo_alerta = AlertType.ERROR

                BotcityMaestro.alertar(
                    titulo=f"{nome_processo} - Falha ao registrar despesa",
                    mensagem=f"ID Despesa: {despesa.id} | {despesa.status}. Conferir manualmente.",
                    tipo=tipo_alerta,
                )

        resultado = ResultadoLoteSchema(total=len(despesas), processados=processados, falhas=falhas)

        try:
            relatorio_despesas_excel.atualizar_despesas(despesas=despesas)

        except Exception as error:
            logger.error(
                f"Relatório de despesas não gravado | {processados} de {resultado.total} despesas registradas "
                f"no iProcess Web | {error}"
            )
            BotcityMaestro.alertar(
                titulo=f"{nome_processo} - Falha ao gravar relatório de despesas",
                mensagem=(
                    f"{processados} de {resultado.total} despesas registradas no iProcess Web, mas o relatório "
                    "não foi gravado. Conferir manualmente."
                ),
            )
            raise

        logger.info(
            f"Registro de despesas finalizado | {processados} de {resultado.total} despesas registradas, {falhas} com falha"
        )
        return resultado

    except Exception as error:
        raise Exception(f"Erro inesperado ao registrar despesas | {error}") from error
