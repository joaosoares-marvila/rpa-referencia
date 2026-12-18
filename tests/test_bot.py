"""Testes unitários do ponto de entrada `bot.py`."""

from __future__ import annotations

from unittest.mock import patch

import pytest

import bot


def test_bot_main_executa_processo_1() -> None:
    """Garante que `main` despacha para `executar_processo_1` quando `processo == '1'`."""
    with (
        patch("bot.load_dotenv"),
        patch("bot.BotcityMaestro.ler_parametro", return_value="1"),
        patch("src.processes.process_1.executar_processo_1") as mock_executar,
    ):
        bot.main()

    mock_executar.assert_called_once()


def test_bot_main_processo_nao_mapeado_reporta_erro_ao_maestro() -> None:
    """Garante que processo não mapeado reporta erro ao Maestro e relança exceção."""
    with (
        patch("bot.load_dotenv"),
        patch("bot.BotcityMaestro.ler_parametro", return_value="99"),
        patch("bot.BotcityMaestro.finalizar_tarefa_erro") as mock_erro,
        pytest.raises(Exception, match="Erro inesperado ao executar RPA Exemplo"),
    ):
        bot.main()

    mock_erro.assert_called_once()
    assert mock_erro.call_args.kwargs["tags"] == {"processo": "99"}
