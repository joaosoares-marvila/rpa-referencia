"""Testes unitários do encapsulador `BotcityMaestro`."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from botcity.maestro import AlertType, AutomationTaskFinishStatus

from src.common.maestro import BotcityMaestro
from src.common.schemas import NivelLog, ResultadoLoteSchema


def _criar_sdk_conectado(task_id: str = "task-123", token_sessao: str | None = None) -> MagicMock:
    """Cria um mock do SDK do Maestro com identificadores de tarefa e sessão preenchidos.

    Args:
        task_id (str): Identificador fictício da tarefa no Maestro.
        token_sessao (str | None): Token fictício de sessão; usa valor padrão quando omitido.

    Returns:
        MagicMock: Instância simulada do SDK conectada.
    """
    sdk = MagicMock()
    sdk.task_id = task_id
    sdk.access_token = "valor_ficticio_sessao" if token_sessao is None else token_sessao
    return sdk


def test_conectar_retorna_true_e_cacheia_resultado() -> None:
    """Garante que `_conectar` retorna True na conexão válida e reutiliza o estado em cache."""
    sdk = _criar_sdk_conectado()

    with patch("src.common.maestro.botcity_maestro.BotMaestroSDK.from_sys_args", return_value=sdk) as mock_from_args:
        assert BotcityMaestro._conectar() is True
        assert BotcityMaestro._conectar() is True

    mock_from_args.assert_called_once()
    assert sdk.RAISE_NOT_CONNECTED is False
    assert BotcityMaestro._obter_maestro() is sdk


def test_conectar_desconectado_quando_sem_task_ou_token() -> None:
    """Garante que `_conectar` retorna False quando faltam `task_id` ou `access_token`."""
    sdk = _criar_sdk_conectado(task_id="", token_sessao="")

    with patch("src.common.maestro.botcity_maestro.BotMaestroSDK.from_sys_args", return_value=sdk):
        assert BotcityMaestro._conectar() is False

    with pytest.raises(Exception, match="Maestro não está conectado"):
        BotcityMaestro._obter_maestro()


def test_conectar_erro_nao_cacheia_estado() -> None:
    """Garante que erro em `_conectar` lança exceção e não deixa `conectado` em cache."""
    with (
        patch(
            "src.common.maestro.botcity_maestro.BotMaestroSDK.from_sys_args",
            side_effect=RuntimeError("falha sdk"),
        ),
        pytest.raises(Exception, match="Erro inesperado ao conectar ao Maestro da BotCity"),
    ):
        BotcityMaestro._conectar()

    assert BotcityMaestro.conectado is None


def test_ler_parametro_local_e_padrao(monkeypatch: pytest.MonkeyPatch) -> None:
    """Garante leitura de variáveis de ambiente locais quando desconectado do Maestro."""
    BotcityMaestro.conectado = False
    monkeypatch.setenv("PROCESSO_TESTE", "1")
    monkeypatch.delenv("AUSENTE_TESTE", raising=False)

    assert BotcityMaestro.ler_parametro(nome="PROCESSO_TESTE") == "1"
    assert BotcityMaestro.ler_parametro(nome="AUSENTE_TESTE", padrao="padrao") == "padrao"


def test_ler_parametro_conectado_cacheia_parametros() -> None:
    """Garante que `ler_parametro` conectado consulta `get_execution` uma única vez."""
    sdk = _criar_sdk_conectado()
    sdk.get_execution.return_value.parameters = {"processo": "1"}
    BotcityMaestro.conectado = True
    BotcityMaestro._maestro = sdk

    assert BotcityMaestro.ler_parametro(nome="processo") == "1"
    assert BotcityMaestro.ler_parametro(nome="inexistente", padrao="fallback") == "fallback"
    sdk.get_execution.assert_called_once()


def test_ler_parametro_erro_inesperado() -> None:
    """Garante encapsulamento de erro inesperado em `ler_parametro`."""
    BotcityMaestro.conectado = True
    sdk = _criar_sdk_conectado()
    sdk.get_execution.side_effect = RuntimeError("erro api")
    BotcityMaestro._maestro = sdk

    with pytest.raises(Exception, match="Erro inesperado ao ler o parâmetro 'processo'"):
        BotcityMaestro.ler_parametro(nome="processo")


def test_obter_credenciais_desconectado_lanca_erro() -> None:
    """Garante que `obter_credenciais` falha quando executado fora da BotCity."""
    BotcityMaestro.conectado = False

    with pytest.raises(Exception, match="cofre de credenciais não está disponível"):
        BotcityMaestro.obter_credenciais(label="cred_teste")


def test_obter_credenciais_conectado_retorna_schema() -> None:
    """Garante que `obter_credenciais` retorna `CredenciaisSchema` preenchido pelo cofre."""
    sdk = _criar_sdk_conectado()
    sdk.get_credential.side_effect = ["usuario_cofre", "valor_ficticio_cofre"]
    BotcityMaestro.conectado = True
    BotcityMaestro._maestro = sdk

    credencial = BotcityMaestro.obter_credenciais(label="cred_teste")

    assert credencial.login == "usuario_cofre"
    assert credencial.senha == "valor_ficticio_cofre"


def test_obter_credenciais_erro_no_cofre() -> None:
    """Garante encapsulamento de erro quando o cofre do Maestro falha."""
    sdk = _criar_sdk_conectado()
    sdk.get_credential.side_effect = RuntimeError("cofre indisponivel")
    BotcityMaestro.conectado = True
    BotcityMaestro._maestro = sdk

    with pytest.raises(Exception, match="Erro inesperado ao obter credenciais para a label 'cred_teste'"):
        BotcityMaestro.obter_credenciais(label="cred_teste")


def test_registrar_log_desconectado_nao_faz_nada() -> None:
    """Garante que `registrar_log` é inócuo fora do ambiente da BotCity."""
    BotcityMaestro.conectado = False

    BotcityMaestro.registrar_log(nome="proc_1", nivel=NivelLog.INFO, mensagem="Teste")


def test_registrar_log_conectado_e_tolera_erro() -> None:
    """Garante envio de entrada de log e tolerância a falhas do SDK."""
    sdk = _criar_sdk_conectado()
    BotcityMaestro.conectado = True
    BotcityMaestro._maestro = sdk

    BotcityMaestro.registrar_log(nome="proc_1", nivel=NivelLog.INFO, mensagem="Sucesso", extra={"id": "1"})
    sdk.new_log_entry.assert_called_once()

    sdk.new_log_entry.side_effect = RuntimeError("falha log")
    BotcityMaestro.registrar_log(nome="proc_1", nivel=NivelLog.ERROR, mensagem="Erro tolerado")


def test_enviar_artefato_desconectado_conectado_e_tolera_erro(tmp_path: Path) -> None:
    """Garante envio de artefato quando conectado, no-op desconectado e tolerância a falhas."""
    arquivo = tmp_path / "saida.xlsx"
    arquivo.write_text("ok", encoding="utf-8")

    BotcityMaestro.conectado = False
    BotcityMaestro.enviar_artefato(caminho_arquivo=arquivo)

    sdk = _criar_sdk_conectado()
    BotcityMaestro.conectado = True
    BotcityMaestro._maestro = sdk

    BotcityMaestro.enviar_artefato(caminho_arquivo=arquivo, nome="Relatorio")
    sdk.post_artifact.assert_called_once_with(
        task_id="task-123",
        artifact_name="Relatorio",
        filepath=str(arquivo),
    )

    sdk.post_artifact.side_effect = RuntimeError("erro upload")
    BotcityMaestro.enviar_artefato(caminho_arquivo=arquivo)


def test_finalizar_tarefa_sucesso_status_e_idempotencia() -> None:
    """Garante escolha correta de status (`SUCCESS` vs `PARTIALLY_COMPLETED`) e idempotência."""
    BotcityMaestro.conectado = False
    BotcityMaestro.finalizar_tarefa_sucesso(mensagem="Sem maestro")

    sdk = _criar_sdk_conectado()
    BotcityMaestro.conectado = True
    BotcityMaestro._maestro = sdk

    resultado_ok = ResultadoLoteSchema(total=2, processados=2, falhas=0)
    BotcityMaestro.finalizar_tarefa_sucesso(mensagem="m" * 600, resultado=resultado_ok, parcial=False)
    BotcityMaestro.finalizar_tarefa_sucesso(mensagem="segunda chamada")

    sdk.finish_task.assert_called_once_with(
        task_id="task-123",
        status=AutomationTaskFinishStatus.SUCCESS,
        message="m" * 500,
        total_items=2,
        processed_items=2,
        failed_items=0,
    )

    BotcityMaestro._tarefa_finalizada = False
    sdk.finish_task.reset_mock()
    resultado_parcial = ResultadoLoteSchema(total=3, processados=2, falhas=1)
    BotcityMaestro.finalizar_tarefa_sucesso(mensagem="Com falhas", resultado=resultado_parcial, parcial=False)
    assert sdk.finish_task.call_args.kwargs["status"] == AutomationTaskFinishStatus.PARTIALLY_COMPLETED


def test_finalizar_tarefa_sucesso_tolera_erro() -> None:
    """Garante que `finalizar_tarefa_sucesso` não propaga exceções do SDK."""
    sdk = _criar_sdk_conectado()
    sdk.finish_task.side_effect = RuntimeError("erro finish")
    BotcityMaestro.conectado = True
    BotcityMaestro._maestro = sdk

    BotcityMaestro.finalizar_tarefa_sucesso(mensagem="Fim")


def test_finalizar_tarefa_erro_envia_anexos_e_remove_screenshot(tmp_path: Path) -> None:
    """Garante envio de log e screenshot, remoção do screenshot e finalização como `FAILED`."""
    log_file = tmp_path / "exec.log"
    log_file.write_text("log", encoding="utf-8")
    screenshot = tmp_path / "erro.png"
    screenshot.write_bytes(b"png")

    sdk = _criar_sdk_conectado()
    BotcityMaestro.conectado = True
    BotcityMaestro._maestro = sdk

    erro = RuntimeError("falha critica")
    BotcityMaestro.finalizar_tarefa_erro(
        erro=erro,
        tags={"processo": "1"},
        caminho_log=str(log_file),
        caminho_screenshot=str(screenshot),
    )
    BotcityMaestro.finalizar_tarefa_erro(erro=erro)

    sdk.error.assert_called_once_with(
        task_id="task-123",
        exception=erro,
        screenshot=str(screenshot),
        attachments=[str(log_file)],
        tags={"processo": "1"},
    )
    sdk.finish_task.assert_called_once_with(
        task_id="task-123",
        status=AutomationTaskFinishStatus.FAILED,
        message="falha critica",
    )
    assert not screenshot.exists()


def test_finalizar_tarefa_erro_tolera_falhas_sem_lancar_excecao(tmp_path: Path) -> None:
    """Garante que `finalizar_tarefa_erro` tolera falha de conexão, desconexão e falhas do SDK."""
    with patch(
        "src.common.maestro.botcity_maestro.BotMaestroSDK.from_sys_args",
        side_effect=RuntimeError("erro conexao"),
    ):
        BotcityMaestro.finalizar_tarefa_erro(erro=RuntimeError("original"))

    BotcityMaestro.conectado = False
    BotcityMaestro.finalizar_tarefa_erro(erro=RuntimeError("original"))

    sdk = _criar_sdk_conectado()
    sdk.error.side_effect = RuntimeError("falha error")
    sdk.finish_task.side_effect = RuntimeError("falha finish")
    BotcityMaestro.conectado = True
    BotcityMaestro._maestro = sdk
    BotcityMaestro._tarefa_finalizada = False

    BotcityMaestro.finalizar_tarefa_erro(
        erro=RuntimeError("original"),
        caminho_log=str(tmp_path / "nao_existe.log"),
    )

    sdk.error.assert_called_once()
    assert sdk.error.call_args.kwargs["attachments"] is None
    sdk.finish_task.assert_called_once()


def test_finalizar_tarefa_erro_sem_caminho_log() -> None:
    """Garante que `finalizar_tarefa_erro` envia `attachments=None` quando `caminho_log` não é informado."""
    sdk = _criar_sdk_conectado()
    BotcityMaestro.conectado = True
    BotcityMaestro._maestro = sdk
    BotcityMaestro._tarefa_finalizada = False

    BotcityMaestro.finalizar_tarefa_erro(erro=RuntimeError("falha sem log"), caminho_log=None)

    sdk.error.assert_called_once()
    assert sdk.error.call_args.kwargs["attachments"] is None
    sdk.finish_task.assert_called_once()


def test_alertar_desconectado_conectado_e_tolera_erro() -> None:
    """Garante emissão de alerta truncado em 500 caracteres e tolerância a falhas."""
    BotcityMaestro.conectado = False
    BotcityMaestro.alertar(titulo="Aviso", mensagem="Sem conexao")

    sdk = _criar_sdk_conectado()
    BotcityMaestro.conectado = True
    BotcityMaestro._maestro = sdk

    BotcityMaestro.alertar(titulo="Aviso", mensagem="m" * 600, tipo=AlertType.ERROR)
    sdk.alert.assert_called_once_with(
        task_id="task-123",
        title="Aviso",
        message="m" * 500,
        alert_type=AlertType.ERROR,
    )

    sdk.alert.side_effect = RuntimeError("falha alerta")
    BotcityMaestro.alertar(titulo="Aviso", mensagem="Erro tolerado")
