"""Testes unitários da tarefa `finalizar_processo`."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from src.common.maestro import AlertType
from src.common.schemas import ResultadoLoteSchema
from src.processes.process_1.tasks import finalizar_processo


def test_finalizar_processo_sucesso_total(tmp_path: Path) -> None:
    """Garante envio de e-mail e finalização sem parcialidade quando não há falhas."""
    relatorio = tmp_path / "relatorio.xlsx"
    resultado = ResultadoLoteSchema(total=3, processados=3, falhas=0)

    with (
        patch("src.processes.process_1.tasks.finalizar_processo.enviar_email") as mock_email,
        patch("src.processes.process_1.tasks.finalizar_processo.BotcityMaestro.finalizar_tarefa_sucesso") as mock_fim,
        patch("src.processes.process_1.tasks.finalizar_processo.BotcityMaestro.alertar") as mock_alertar,
    ):
        finalizar_processo(
            nome_processo="Processo 1",
            resultado=resultado,
            caminho_relatorio=relatorio,
            servidor="smtp.exemplo.local",
            porta=587,
            remetente="bot@exemplo.local",
            senha="valor_ficticio_teste",
            destinatarios=["equipe@exemplo.local"],
            habilitado=True,
        )

    mock_email.assert_called_once()
    mock_alertar.assert_not_called()
    mock_fim.assert_called_once()
    assert mock_fim.call_args.kwargs["parcial"] is False
    assert mock_fim.call_args.kwargs["resultado"] == resultado


def test_finalizar_processo_com_falhas_no_lote(tmp_path: Path) -> None:
    """Garante menção das falhas no corpo do e-mail e finalização com `resultado` correspondente."""
    relatorio = tmp_path / "relatorio.xlsx"
    resultado = ResultadoLoteSchema(total=3, processados=2, falhas=1)

    with (
        patch("src.processes.process_1.tasks.finalizar_processo.enviar_email") as mock_email,
        patch("src.processes.process_1.tasks.finalizar_processo.BotcityMaestro.finalizar_tarefa_sucesso") as mock_fim,
    ):
        finalizar_processo(
            nome_processo="Processo 1",
            resultado=resultado,
            caminho_relatorio=relatorio,
            servidor="smtp.exemplo.local",
            porta=587,
            remetente="bot@exemplo.local",
            senha="valor_ficticio_teste",
            destinatarios=["equipe@exemplo.local"],
            habilitado=True,
        )

    assert "1 com falha" in mock_email.call_args.kwargs["corpo"]
    assert mock_fim.call_args.kwargs["parcial"] is False


def test_finalizar_processo_falha_email_alerta_e_finaliza_parcial(tmp_path: Path) -> None:
    """Garante que falha no envio de e-mail gera alerta `ERROR` e finaliza como parcial."""
    relatorio = tmp_path / "relatorio.xlsx"
    resultado = ResultadoLoteSchema(total=2, processados=2, falhas=0)

    with (
        patch("src.processes.process_1.tasks.finalizar_processo.enviar_email", side_effect=OSError("smtp fora")),
        patch("src.processes.process_1.tasks.finalizar_processo.BotcityMaestro.alertar") as mock_alertar,
        patch("src.processes.process_1.tasks.finalizar_processo.BotcityMaestro.finalizar_tarefa_sucesso") as mock_fim,
    ):
        finalizar_processo(
            nome_processo="Processo 1",
            resultado=resultado,
            caminho_relatorio=relatorio,
            servidor="smtp.exemplo.local",
            porta=587,
            remetente="bot@exemplo.local",
            senha="valor_ficticio_teste",
            destinatarios=["equipe@exemplo.local"],
            habilitado=True,
        )

    mock_alertar.assert_called_once()
    assert mock_alertar.call_args.kwargs["tipo"] == AlertType.ERROR
    assert mock_fim.call_args.kwargs["parcial"] is True
    assert "E-mail do relatório não enviado" in mock_fim.call_args.kwargs["mensagem"]


def test_finalizar_processo_erro_inesperado_relanca_excecao(tmp_path: Path) -> None:
    """Garante encapsulamento de erro inesperado fora do bloco de envio de e-mail."""
    relatorio = tmp_path / "relatorio.xlsx"
    resultado = ResultadoLoteSchema(total=1, processados=1, falhas=0)

    with (
        patch("src.processes.process_1.tasks.finalizar_processo.enviar_email"),
        patch(
            "src.processes.process_1.tasks.finalizar_processo.BotcityMaestro.finalizar_tarefa_sucesso",
            side_effect=RuntimeError("erro inesperado"),
        ),
        pytest.raises(Exception, match="Erro inesperado ao finalizar o processo"),
    ):
        finalizar_processo(
            nome_processo="Processo 1",
            resultado=resultado,
            caminho_relatorio=relatorio,
            servidor="smtp.exemplo.local",
            porta=587,
            remetente="bot@exemplo.local",
            senha="valor_ficticio_teste",
            destinatarios=["equipe@exemplo.local"],
            habilitado=True,
        )
