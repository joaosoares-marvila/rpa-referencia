from contextlib import suppress

from loguru import logger

from src.common.configs import carregar_parametros_credenciais_compartilhados, configurar_log
from src.common.maestro import BotcityMaestro
from src.common.utils import limpar_pasta, mover_arquivo, obter_driver
from src.processes.process_1.apps import IprocessWeb
from src.processes.process_1.configs import carregar_parametros_credenciais_processo
from src.processes.process_1.files import RelatorioDespesasExcel
from src.processes.process_1.tasks import finalizar_processo, registrar_despesas


def executar_processo_1() -> None:
    """Executa o processo 1 de ponta a ponta: baixa o relatório de despesas, registra cada despesa no iProcess Web,
    envia o relatório por e-mail e reporta o resultado ao Maestro.

    Qualquer erro é reportado ao Maestro, registrado no log e relançado. Ao final, o driver do Chrome é encerrado e as
    pastas de download e de logs são limpas, mesmo em caso de erro.

    Raises:
        Exception: Se ocorrer algum erro durante a execução do processo.
    """

    caminho_log = None
    try:
        # CONFIGURAÇÕES
        PARAMETROS_EXECUCAO_COMPARTILHADOS, _, CREDENCIAIS_COMPARTILHADAS = (  # noqa: N806
            carregar_parametros_credenciais_compartilhados()
        )
        PARAMETROS_ESTATICOS_PROCESSO, CREDENCIAIS_PROCESSO = carregar_parametros_credenciais_processo()  # noqa: N806

        caminho_log = configurar_log(
            diretorio_logs=PARAMETROS_ESTATICOS_PROCESSO.diretorio_logs,
            label_processo=PARAMETROS_ESTATICOS_PROCESSO.label_processo,
        )

        logger.info("Iniciando processo 1")

        # LIMPEZA DE EXECUÇÕES ANTERIORES
        limpar_pasta(caminho_pasta=PARAMETROS_ESTATICOS_PROCESSO.diretorio_download, recursivo=True)
        limpar_pasta(caminho_pasta=PARAMETROS_ESTATICOS_PROCESSO.diretorio_saida, recursivo=True)

        # IPROCESS WEB
        driver = obter_driver(
            headless=PARAMETROS_EXECUCAO_COMPARTILHADOS.headless,
            diretorio_download=PARAMETROS_ESTATICOS_PROCESSO.diretorio_download,
        )
        iprocess_web = IprocessWeb(
            driver=driver,
            login=CREDENCIAIS_PROCESSO.iprocess_web.login,
            senha=CREDENCIAIS_PROCESSO.iprocess_web.senha,
            ambiente_prd=PARAMETROS_EXECUCAO_COMPARTILHADOS.ambiente_prd,
        )
        caminho_arquivo_relatorio_despesas = iprocess_web.baixar_relatorio_despesas(
            diretorio_download=PARAMETROS_ESTATICOS_PROCESSO.diretorio_download
        )

        # RELATORIO DE DESPESAS
        relatorio_despesas_excel = RelatorioDespesasExcel(caminho_arquivo=caminho_arquivo_relatorio_despesas)
        despesas = relatorio_despesas_excel.ler()

        # REGISTRO DE DESPENSAS
        resultado = registrar_despesas(
            iprocess_web=iprocess_web,
            despesas=despesas,
            relatorio_despesas_excel=relatorio_despesas_excel,
            nome_processo=PARAMETROS_ESTATICOS_PROCESSO.nome_processo,
        )
        caminho_arquivo_relatorio_despesas = mover_arquivo(
            caminho_original=caminho_arquivo_relatorio_despesas,
            pasta_destino=PARAMETROS_ESTATICOS_PROCESSO.diretorio_saida,
        )
        BotcityMaestro.enviar_artefato(caminho_arquivo=caminho_arquivo_relatorio_despesas)

        # FINALIZAÇÃO
        finalizar_processo(
            nome_processo=PARAMETROS_ESTATICOS_PROCESSO.nome_processo,
            resultado=resultado,
            caminho_relatorio=caminho_arquivo_relatorio_despesas,
            servidor=PARAMETROS_EXECUCAO_COMPARTILHADOS.smtp_servidor,
            porta=PARAMETROS_EXECUCAO_COMPARTILHADOS.smtp_porta,
            remetente=CREDENCIAIS_COMPARTILHADAS.smtp.login,
            senha=CREDENCIAIS_COMPARTILHADAS.smtp.senha,
            destinatarios=PARAMETROS_ESTATICOS_PROCESSO.destinatarios_email,
            habilitado=PARAMETROS_EXECUCAO_COMPARTILHADOS.enviar_email,
        )

    except Exception as error:
        erro_critico = Exception(f"Erro crítico e inesperado ao executar o processo 1 | {error}")
        logger.error(str(erro_critico))
        BotcityMaestro.finalizar_tarefa_erro(
            erro=erro_critico,
            tags={"processo": "1"},
            caminho_log=caminho_log,
        )
        raise erro_critico from error

    finally:
        with suppress(Exception):
            driver.quit()
        try:
            limpar_pasta(caminho_pasta=PARAMETROS_ESTATICOS_PROCESSO.diretorio_logs, dias_retencao=7, recursivo=True)
        except Exception as error:
            logger.warning(f"Não foi possível limpar a pasta de logs | {error}")
