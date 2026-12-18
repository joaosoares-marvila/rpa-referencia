"""Testes unitários da configuração de logs (`configurar_log`)."""

from __future__ import annotations

import sys
from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from loguru import logger

from src.common.configs.configurar_log import (
    _enviar_ao_maestro,
    _estado_envio,
    _fora_do_envio_ao_maestro,
    configurar_log,
)
from src.common.schemas import NivelLog


@pytest.fixture(autouse=True)
def restaurar_logger() -> Iterator[None]:
    """Restaura os handlers padrão do `loguru` após cada teste deste módulo.

    Yields:
        Iterator[None]: Controle de ciclo de vida da fixture pelo pytest.
    """
    yield
    logger.remove()
    logger.add(sys.stderr)


def test_configurar_log_cria_pasta_e_arquivo(tmp_path: Path) -> None:
    """Garante criação da pasta de logs, gravação em arquivo e envio ao sink do Maestro."""
    pasta_logs = tmp_path / "logs"

    with patch("src.common.configs.configurar_log.BotcityMaestro.registrar_log") as mock_registrar:
        caminho_log = configurar_log(diretorio_logs=pasta_logs, label_processo="processo_1")
        logger.info("Mensagem de teste")

    assert pasta_logs.is_dir()
    assert Path(caminho_log).is_file()
    assert "Mensagem de teste" in Path(caminho_log).read_text(encoding="utf-8")
    mock_registrar.assert_called_once()
    assert mock_registrar.call_args.kwargs["nome"] == "processo_1"
    assert mock_registrar.call_args.kwargs["nivel"] is NivelLog.INFO


def test_configurar_log_erro_inesperado(tmp_path: Path) -> None:
    """Garante encapsulamento de erro inesperado durante a configuração do log."""
    with (
        patch("src.common.configs.configurar_log.os.makedirs", side_effect=OSError("disco cheio")),
        pytest.raises(Exception, match="Erro inesperado ao configurar o log"),
    ):
        configurar_log(diretorio_logs=tmp_path / "logs", label_processo="processo_1")


def test_fora_do_envio_ao_maestro_respeita_flag() -> None:
    """Garante que o filtro de reentrância bloqueia logs enquanto um envio está em andamento."""
    _estado_envio.enviando = False
    assert _fora_do_envio_ao_maestro({}) is True

    _estado_envio.enviando = True
    assert _fora_do_envio_ao_maestro({}) is False


def test_enviar_ao_maestro_nao_lanca_erro_e_reseta_flag(capsys: pytest.CaptureFixture[str]) -> None:
    """Garante que falhas no sink do Maestro não interrompem o fluxo e resetam `enviando`."""
    mensagem_fake = MagicMock()
    mensagem_fake.record = {
        "level": SimpleNamespace(name="CRITICAL"),
        "message": "Erro grave",
        "extra": {"chave": "valor"},
    }

    with patch(
        "src.common.configs.configurar_log.BotcityMaestro.registrar_log",
        side_effect=RuntimeError("maestro fora"),
    ):
        _enviar_ao_maestro(message=mensagem_fake, nome_log_maestro="processo_1")

    assert _estado_envio.enviando is False
    assert "Não foi possível enviar o log ao Maestro" in capsys.readouterr().err


def test_fora_do_envio_ao_maestro_erro_inesperado() -> None:
    """Garante que `_fora_do_envio_ao_maestro` propaga exceção contextualizada em erro inesperado."""

    class EstadoComErro:
        """Objeto auxiliar que simula falha ao ler o atributo `enviando`."""

        @property
        def enviando(self) -> bool:
            """Lança erro simulado ao acessar o estado de envio."""
            raise RuntimeError("falha thread local")

    with (
        patch("src.common.configs.configurar_log._estado_envio", EstadoComErro()),
        pytest.raises(Exception, match="Erro inesperado ao verificar o envio de log ao Maestro"),
    ):
        _fora_do_envio_ao_maestro({})
