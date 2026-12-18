"""Testes unitários do utilitário `obter_driver`."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.common.utils import obter_driver


def test_obter_driver_sem_headless_maximiza_janela() -> None:
    """Garante que no modo padrão o navegador é maximizado e não usa flags headless."""
    driver_mock = MagicMock()

    with patch("src.common.utils.obter_driver.Chrome", return_value=driver_mock) as mock_chrome:
        driver = obter_driver(headless=False)

    assert driver is driver_mock
    driver_mock.maximize_window.assert_called_once()
    options = mock_chrome.call_args.kwargs["options"]
    assert "--headless=new" not in options.arguments


def test_obter_driver_headless_com_diretorio_download(tmp_path: Path) -> None:
    """Garante configuração de flags headless e preferências de download no Chrome."""
    driver_mock = MagicMock()
    pasta_download = tmp_path / "downloads"

    with patch("src.common.utils.obter_driver.Chrome", return_value=driver_mock) as mock_chrome:
        driver = obter_driver(headless=True, diretorio_download=pasta_download)

    assert driver is driver_mock
    driver_mock.maximize_window.assert_not_called()
    assert pasta_download.is_dir()

    options = mock_chrome.call_args.kwargs["options"]
    assert "--headless=new" in options.arguments
    assert "--disable-gpu" in options.arguments
    prefs = options.experimental_options["prefs"]
    assert prefs["download.default_directory"] == str(pasta_download.resolve())
    assert prefs["download.prompt_for_download"] is False


def test_obter_driver_erro_inesperado() -> None:
    """Garante que falhas ao instanciar o Chrome são encapsuladas com contexto."""
    with (
        patch("src.common.utils.obter_driver.Chrome", side_effect=RuntimeError("chromedriver ausente")),
        pytest.raises(Exception, match="Erro inesperado ao obter o driver do Chrome"),
    ):
        obter_driver()
