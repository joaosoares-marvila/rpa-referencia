import os
from contextlib import suppress
from pathlib import Path

from botcity.maestro import AlertType, AutomationTaskFinishStatus, BotMaestroSDK
from loguru import logger

from src.common.schemas import CredenciaisSchema, LogSchema, NivelLog, ResultadoLoteSchema


class BotcityMaestro:
    """Acesso ao Maestro da BotCity: parâmetros, credenciais, logs, artefatos, alertas e finalização da tarefa.

    Fora do ambiente da BotCity, os métodos que dependem do Maestro não fazem nada ou retornam valores locais.
    """

    conectado: bool | None = None
    _maestro: BotMaestroSDK | None = None
    _parametros: dict[str, str] | None = None
    _tarefa_finalizada: bool = False

    @classmethod
    def _conectar(cls) -> bool:
        """Conecta ao Maestro com os argumentos de sistema da execução. O resultado fica guardado em `conectado`, e a
        tentativa não se repete depois que ela devolve um resultado.

        Fora do ambiente da BotCity, `conectado` fica `False`. Se a tentativa lançar exceção, nada é guardado e a próxima
        chamada tenta de novo.

        Returns:
            bool: True se estiver conectado. False se estiver desconectado.
        Raises:
            Exception: Se ocorrer algum erro inesperado ao conectar ao Maestro.
        """
        if cls.conectado is not None:
            return cls.conectado

        try:
            maestro = BotMaestroSDK.from_sys_args()
            maestro.RAISE_NOT_CONNECTED = False
            cls.conectado = bool(maestro.task_id and maestro.access_token)
            cls._maestro = maestro if cls.conectado else None
            return cls.conectado
        except Exception as error:
            raise Exception(f"Erro inesperado ao conectar ao Maestro da BotCity | {error}") from error

    @classmethod
    def _obter_maestro(cls) -> BotMaestroSDK:
        """Retorna a conexão com o Maestro. Deve ser chamado somente depois de `_conectar` retornar True.

        Raises:
            Exception: Se a execução estiver fora do ambiente da BotCity e não houver conexão com o Maestro.

        Returns:
            BotMaestroSDK: Conexão ativa com o Maestro.
        """
        if cls._maestro is None:
            raise Exception("Execução fora do ambiente da BotCity, o Maestro não está conectado")
        return cls._maestro

    @classmethod
    def ler_parametro(cls, nome: str, padrao: str | None = None) -> str | None:
        """Lê um parâmetro da execução no Maestro. Fora do ambiente da BotCity, lê a variável de ambiente de mesmo nome.

        Args:
            nome (str): Nome do parâmetro.
            padrao (str | None, optional): Valor retornado quando o parâmetro não existe. Defaults to None.

        Raises:
            Exception: Se ocorrer algum erro inesperado ao ler o parâmetro.

        Returns:
            str | None: Valor do parâmetro, ou `padrao` quando o parâmetro não existir.
        """
        try:
            if not cls._conectar():
                return os.getenv(key=nome, default=padrao)

            if cls._parametros is None:
                cls._parametros = dict(cls._obter_maestro().get_execution().parameters or {})

            valor = cls._parametros.get(nome, padrao)
            return valor

        except Exception as error:
            raise Exception(f"Erro inesperado ao ler o parâmetro '{nome}' | {error}") from error

    @classmethod
    def obter_credenciais(cls, label: str) -> CredenciaisSchema:
        """Obtém login e senha de uma credencial no cofre do Maestro.

        Args:
            label (str): Label da credencial no cofre do Maestro.

        Raises:
            Exception: Se a execução estiver fora do ambiente da BotCity ou se a credencial não puder ser obtida.

        Returns:
            CredenciaisSchema: Login e senha da credencial.
        """
        if not cls._conectar():
            raise Exception("Execução fora do ambiente da BotCity, o cofre de credenciais não está disponível")

        try:
            return CredenciaisSchema(
                login=cls._obter_maestro().get_credential(label=label, key="login"),
                senha=cls._obter_maestro().get_credential(label=label, key="senha"),
            )

        except Exception as error:
            raise Exception(
                f"Erro inesperado ao obter credenciais para a label '{label}' no Maestro | {error}"
            ) from error

    @classmethod
    def registrar_log(cls, nome: str, nivel: NivelLog, mensagem: str, extra: dict[str, object] | None = None) -> None:
        """Registra uma linha, no formato de `LogSchema`, em um log de tabela do Maestro.
        Não faz nada fora do ambiente da BotCity.

        Uma falha é registrada como aviso no log e não interrompe o processo.

        Args:
            nome (str): Identificador do log no Maestro, o mesmo `label_processo` informado em `configurar_log`.
            nivel (NivelLog): Nível de severidade do log.
            mensagem (str): Mensagem do log.
            extra (dict[str, object] | None, optional): Informações adicionais do log (ex.: `{"cep": "01001000"}`),
                registradas no campo `extra`. Defaults to None.
        """
        try:
            if not cls._conectar():
                return

            log = LogSchema(nivel=nivel, mensagem=mensagem, extra=extra or {})
            cls._obter_maestro().new_log_entry(activity_label=nome, values=log.para_valores())
        except Exception as error:
            logger.warning(f"Não foi possível registrar a linha no log '{nome}' do Maestro | {error}")

    @classmethod
    def enviar_artefato(cls, caminho_arquivo: str | Path, nome: str | None = None) -> None:
        """Envia um arquivo para os artefatos da tarefa no Maestro. Não faz nada fora do ambiente da BotCity.

        Uma falha no envio é registrada como aviso no log e não interrompe o processo.

        Args:
            caminho_arquivo (str | Path): Caminho do arquivo que será enviado.
            nome (str | None): Nome exibido no Maestro. Usa o nome do arquivo quando não informado.
        """
        try:
            if not cls._conectar():
                return

            cls._obter_maestro().post_artifact(
                task_id=cls._obter_maestro().task_id,
                artifact_name=nome or os.path.basename(p=caminho_arquivo),
                filepath=str(caminho_arquivo),
            )
            logger.info(f"Arquivo enviado aos artefatos do Maestro | {caminho_arquivo}")

        except Exception as error:
            logger.warning(f"Não foi possível enviar o arquivo aos artefatos do Maestro | {caminho_arquivo} | {error}")

    @classmethod
    def finalizar_tarefa_sucesso(
        cls, mensagem: str, resultado: ResultadoLoteSchema | None = None, parcial: bool = False
    ) -> None:
        """Reporta ao Maestro que a tarefa terminou sem erro crítico. Não faz nada fora do ambiente da BotCity.

        O status é `PARTIALLY_COMPLETED` quando `parcial` for True ou quando o resultado tiver itens com falha, e `SUCCESS`
        caso contrário. A tarefa é finalizada uma única vez por execução; chamadas seguintes são ignoradas. Uma falha ao
        reportar é registrada como aviso no log e não interrompe o processo.

        Args:
            mensagem (str): Mensagem de finalização exibida na tarefa do Maestro.
            resultado (ResultadoLoteSchema | None): Contagem dos itens do lote, enviada ao Maestro quando informada.
            parcial (bool, optional): Indica que parte da tarefa não foi concluída, mesmo sem erro crítico. Defaults to False.
        """
        try:
            if cls._tarefa_finalizada or not cls._conectar():
                return
            cls._tarefa_finalizada = True

            status = AutomationTaskFinishStatus.SUCCESS
            if parcial or (resultado is not None and resultado.falhas > 0):
                status = AutomationTaskFinishStatus.PARTIALLY_COMPLETED

            cls._obter_maestro().finish_task(
                task_id=cls._obter_maestro().task_id,
                status=status,
                message=mensagem[:500],
                total_items=resultado.total if resultado is not None else None,
                processed_items=resultado.processados if resultado is not None else None,
                failed_items=resultado.falhas if resultado is not None else None,
            )
        except Exception as error:
            logger.warning(f"Não foi possível reportar o sucesso da tarefa ao Maestro | {error}")

    @classmethod
    def finalizar_tarefa_erro(
        cls,
        erro: Exception,
        tags: dict[str, str] | None = None,
        caminho_log: str | None = None,
        caminho_screenshot: str | None = None,
    ) -> None:
        """Reporta ao Maestro que a tarefa terminou com erro. Não faz nada fora do ambiente da BotCity.

        Nunca lança exceção, para não substituir o erro original que causou a falha da tarefa.

        Registra o erro com os anexos informados e finaliza a tarefa com status `FAILED`. O screenshot é removido do disco
        depois do envio. A tarefa é finalizada uma única vez por execução; chamadas seguintes são ignoradas. Uma falha ao
        reportar é registrada como aviso no log e não interrompe o processo.

        Args:
            erro (Exception): Exceção que causou a falha da tarefa.
            tags (dict[str, str] | None, optional): Tags adicionais do erro no Maestro. Defaults to None.
            caminho_log (str | None, optional): Arquivo de log anexado ao erro, quando existir. Defaults to None.
            caminho_screenshot (str | None, optional): Captura de tela anexada ao erro. Defaults to None.
        """
        if cls._tarefa_finalizada:
            return

        try:
            if not cls._conectar():
                return
        except Exception as error:
            logger.warning(f"Não foi possível conectar ao Maestro para reportar o erro da tarefa | {error}")
            return
        cls._tarefa_finalizada = True

        anexos = []
        if caminho_log:
            if os.path.isfile(path=caminho_log):
                anexos.append(caminho_log)
            else:
                logger.warning(f"Arquivo de log não encontrado para anexar ao erro no Maestro | {caminho_log}")

        try:
            cls._obter_maestro().error(
                task_id=cls._obter_maestro().task_id,
                exception=erro,
                screenshot=caminho_screenshot,
                attachments=anexos or None,
                tags=tags,
            )
        except Exception as error:
            logger.warning(f"Não foi possível registrar o erro ou anexar as evidências no Maestro | {error}")
        finally:
            if caminho_screenshot:
                with suppress(Exception):
                    os.remove(path=caminho_screenshot)

        try:
            cls._obter_maestro().finish_task(
                task_id=cls._obter_maestro().task_id,
                status=AutomationTaskFinishStatus.FAILED,
                message=str(erro)[:500],
            )
        except Exception as error:
            logger.warning(f"Não foi possível reportar o erro da tarefa ao Maestro | {error}")

    @classmethod
    def alertar(cls, titulo: str, mensagem: str, tipo: AlertType = AlertType.WARN) -> None:
        """Emite um alerta na tarefa do Maestro. Não faz nada fora do ambiente da BotCity.

        Uma falha é registrada como aviso no log e não interrompe o processo.

        Args:
            titulo (str): Título do alerta.
            mensagem (str): Mensagem do alerta, limitada a 500 caracteres.
            tipo (AlertType): Tipo do alerta (`INFO`, `WARN` ou `ERROR`). Padrão: `WARN`.
        """
        try:
            if not cls._conectar():
                return

            cls._obter_maestro().alert(
                task_id=cls._obter_maestro().task_id, title=titulo, message=mensagem[:500], alert_type=tipo
            )
        except Exception as error:
            logger.warning(f"Não foi possível emitir o alerta '{titulo}' no Maestro | {error}")
