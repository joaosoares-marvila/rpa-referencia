"""Testes unitários do orquestrador `executar_processo_1`."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.common.schemas import (
    CredenciaisCompartilhadasSchema,
    CredenciaisSchema,
    ParametrosEstaticosCompartilhadosSchema,
    ParametrosExecucaoCompartilhadosSchema,
    ResultadoLoteSchema,
)
from src.processes.process_1 import executar_processo_1
from src.processes.process_1.schemas import (
    CredenciaisProcessoSchema,
    DespesaSchema,
    ParametrosEstaticosProcessoSchema,
)


def _configs_falsas(
    tmp_path: Path,
) -> tuple[
    tuple[ParametrosExecucaoCompartilhadosSchema, ParametrosEstaticosCompartilhadosSchema, CredenciaisCompartilhadasSchema],
    tuple[ParametrosEstaticosProcessoSchema, CredenciaisProcessoSchema],
]:
    """Cria tuplas de configuração e credenciais fictícias para os testes do processo 1."""
    compartilhados = (
        ParametrosExecucaoCompartilhadosSchema(
            processo="1",
            headless=True,
            ambiente_prd=False,
            enviar_email=True,
            smtp_servidor="smtp.exemplo.local",
            smtp_porta=587,
        ),
        ParametrosEstaticosCompartilhadosSchema(label_credenciais_smtp="cred_smtp"),
        CredenciaisCompartilhadasSchema(
            smtp=CredenciaisSchema(login="bot@exemplo.local", senha="valor_ficticio_smtp")
        ),
    )
    processo = (
        ParametrosEstaticosProcessoSchema(
            destinatarios_email=["equipe@exemplo.local"],
            diretorio_download=tmp_path / "downloads",
            diretorio_saida=tmp_path / "saida",
            diretorio_logs=tmp_path / "logs",
            label_processo="processo_1",
            nome_processo="Processo 1",
            label_credenciais_iprocess_web="cred_iprocess",
        ),
        CredenciaisProcessoSchema(
            iprocess_web=CredenciaisSchema(login="usuario_web", senha="valor_ficticio_web")
        ),
    )
    return compartilhados, processo


def test_executar_processo_1_fluxo_feliz(
    tmp_path: Path,
    despesa_factory: Callable[..., DespesaSchema],
) -> None:
    """Garante execução completa do processo 1, envio de artefato e limpeza no `finally`."""
    compartilhados, processo = _configs_falsas(tmp_path)
    driver_mock = MagicMock()
    app_mock = MagicMock()
    arquivo_baixado = tmp_path / "downloads" / "expenses.xlsx"
    app_mock.baixar_relatorio_despesas.return_value = arquivo_baixado
    relatorio_mock = MagicMock()
    relatorio_mock.ler.return_value = [despesa_factory()]
    resultado_lote = ResultadoLoteSchema(total=1, processados=1, falhas=0)

    with (
        patch(
            "src.processes.process_1.processo.carregar_parametros_credenciais_compartilhados",
            return_value=compartilhados,
        ),
        patch(
            "src.processes.process_1.processo.carregar_parametros_credenciais_processo",
            return_value=processo,
        ),
        patch("src.processes.process_1.processo.configurar_log", return_value=str(tmp_path / "logs" / "p1.log")),
        patch("src.processes.process_1.processo.limpar_pasta") as mock_limpar,
        patch("src.processes.process_1.processo.obter_driver", return_value=driver_mock),
        patch("src.processes.process_1.processo.IprocessWeb", return_value=app_mock),
        patch("src.processes.process_1.processo.RelatorioDespesasExcel", return_value=relatorio_mock),
        patch("src.processes.process_1.processo.registrar_despesas", return_value=resultado_lote),
        patch("src.processes.process_1.processo.mover_arquivo", return_value=str(tmp_path / "saida" / "expenses.xlsx")),
        patch("src.processes.process_1.processo.BotcityMaestro.enviar_artefato") as mock_artefato,
        patch("src.processes.process_1.processo.finalizar_processo") as mock_finalizar,
    ):
        executar_processo_1()

    mock_artefato.assert_called_once()
    mock_finalizar.assert_called_once()
    driver_mock.quit.assert_called_once()
    assert mock_limpar.call_count == 3


def test_executar_processo_1_erro_critico_reporta_maestro_e_executa_finally(tmp_path: Path) -> None:
    """Garante reporte de erro crítico ao Maestro e limpeza garantida no `finally` mesmo em falha."""
    compartilhados, processo = _configs_falsas(tmp_path)
    driver_mock = MagicMock()
    caminho_log = str(tmp_path / "logs" / "p1.log")

    with (
        patch(
            "src.processes.process_1.processo.carregar_parametros_credenciais_compartilhados",
            return_value=compartilhados,
        ),
        patch(
            "src.processes.process_1.processo.carregar_parametros_credenciais_processo",
            return_value=processo,
        ),
        patch("src.processes.process_1.processo.configurar_log", return_value=caminho_log),
        patch(
            "src.processes.process_1.processo.limpar_pasta",
            side_effect=[None, None, OSError("erro limpeza final")],
        ),
        patch("src.processes.process_1.processo.obter_driver", return_value=driver_mock),
        patch("src.processes.process_1.processo.IprocessWeb", side_effect=RuntimeError("falha login")),
        patch("src.processes.process_1.processo.BotcityMaestro.finalizar_tarefa_erro") as mock_erro,
        pytest.raises(Exception, match="Erro crítico e inesperado ao executar o processo 1"),
    ):
        executar_processo_1()

    mock_erro.assert_called_once()
    assert mock_erro.call_args.kwargs["tags"] == {"processo": "1"}
    assert mock_erro.call_args.kwargs["caminho_log"] == caminho_log
    driver_mock.quit.assert_called_once()
