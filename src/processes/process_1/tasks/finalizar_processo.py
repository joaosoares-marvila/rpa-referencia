from pathlib import Path

from loguru import logger

from src.common.maestro import AlertType, BotcityMaestro
from src.common.schemas import ResultadoLoteSchema
from src.common.utils import enviar_email


def finalizar_processo(
    nome_processo: str,
    resultado: ResultadoLoteSchema,
    caminho_relatorio: str | Path,
    servidor: str,
    porta: int,
    remetente: str,
    senha: str,
    destinatarios: list[str],
    habilitado: bool,
) -> None:
    """Finaliza a execução de um processo: monta o corpo do e-mail, envia o relatório, registra o resultado no log e
    reporta a finalização ao Maestro.

    Uma falha no envio do e-mail não interrompe o processo. Ela é registrada no log, gera um alerta de erro no Maestro e
    faz a tarefa terminar como parcialmente concluída. Falhas de despesas também resultam em status parcial, conforme
    `ResultadoLoteSchema`. O status `SUCCESS` só é usado quando o e-mail é enviado e nenhuma despesa falhou.

    Args:
        nome_processo (str): Nome do processo usado nas mensagens, no assunto do e-mail e nos alertas (ex.: "Processo 1").
        resultado (ResultadoLoteSchema): Contagem de despesas do lote: total, processadas e com falha.
        caminho_relatorio (str | Path): Caminho do relatório de despesas, anexado ao e-mail.
        servidor (str): Endereço do servidor SMTP.
        porta (int): Porta do servidor SMTP.
        remetente (str): Endereço de e-mail usado para autenticar e como remetente.
        senha (str): Senha de autenticação no servidor SMTP.
        destinatarios (list[str]): Lista de e-mails que receberão a mensagem.
        habilitado (bool): Quando False, o e-mail não é enviado, conforme a regra de `enviar_email`.

    Raises:
        Exception: Se ocorrer algum erro inesperado ao finalizar o processo.
    """
    try:
        # ENVIO DO EMAIL
        email_enviado = False

        corpo_email = f"{nome_processo} finalizado | {resultado.processados} de {resultado.total} despesas registradas"
        if resultado.falhas > 0:
            corpo_email += f", {resultado.falhas} com falha"
        corpo_email += ". O relatório de despesas segue em anexo."

        try:
            enviar_email(
                servidor=servidor,
                porta=porta,
                remetente=remetente,
                senha=senha,
                destinatarios=destinatarios,
                assunto=f"{nome_processo} - Relatório de despesas",
                corpo=corpo_email,
                anexos=[caminho_relatorio],
                habilitado=habilitado,
            )
            email_enviado = True

        except Exception as error:
            logger.error(f"E-mail do relatório de despesas não enviado | {error}")
            BotcityMaestro.alertar(
                titulo=f"{nome_processo} - Falha ao enviar e-mail do relatório",
                mensagem=f"O relatório de despesas não foi enviado por e-mail. Verificar o envio manualmente | {error}",
                tipo=AlertType.ERROR,
            )

        # MENSAGEM FINALIZACAO BOTCITY
        mensagem_finalizacao = (
            f"{nome_processo} finalizado | {resultado.processados} de {resultado.total} despesas registradas, "
            f"{resultado.falhas} com falha"
        )
        if not email_enviado:
            mensagem_finalizacao += ". E-mail do relatório não enviado"

        BotcityMaestro.finalizar_tarefa_sucesso(
            mensagem=mensagem_finalizacao,
            resultado=resultado,
            parcial=not email_enviado,
        )

        # LOG FINAL
        if resultado.falhas > 0:
            logger.warning(
                f"{nome_processo} finalizado com falhas | {resultado.processados} de {resultado.total} despesas registradas, "
                f"{resultado.falhas} com falha"
            )
        elif not email_enviado:
            logger.warning(f"{nome_processo} finalizado parcialmente | o e-mail do relatório não foi enviado")
        else:
            logger.info(f"{nome_processo} finalizado com sucesso")

    except Exception as error:
        raise Exception(f"Erro inesperado ao finalizar o processo | {error}") from error
