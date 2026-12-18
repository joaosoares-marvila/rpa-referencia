"""Testes unitários do utilitário `aguardar_arquivo_criado`."""

from __future__ import annotations

import importlib
from pathlib import Path
from unittest.mock import patch

import pytest

from src.common.utils import aguardar_arquivo_criado

modulo_aguardar = importlib.import_module("src.common.utils.aguardar_arquivo_criado")


def test_aguardar_arquivo_criado_existente(tmp_path: Path) -> None:
    """Garante que retorna `True` imediatamente quando o arquivo já existe."""
    arquivo = tmp_path / "pronto.txt"
    arquivo.write_text("ok", encoding="utf-8")

    assert aguardar_arquivo_criado(caminho_arquivo=arquivo, tempo_maximo=1, intervalo=0.1) is True


def test_aguardar_arquivo_criado_aparece_apos_espera(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Garante que retorna `True` quando o arquivo surge durante o polling."""
    arquivo = tmp_path / "tardio.txt"
    instantes = iter([0.0, 0.2, 0.4])
    chamadas_sleep: list[float] = []

    def fake_sleep(segundos: float) -> None:
        chamadas_sleep.append(segundos)
        if len(chamadas_sleep) == 1:
            arquivo.write_text("criado", encoding="utf-8")

    monkeypatch.setattr(modulo_aguardar.time, "monotonic", lambda: next(instantes))
    monkeypatch.setattr(modulo_aguardar.time, "sleep", fake_sleep)

    assert aguardar_arquivo_criado(caminho_arquivo=arquivo, tempo_maximo=2.0, intervalo=0.5) is True
    assert chamadas_sleep == [0.5]


def test_aguardar_arquivo_criado_timeout(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Garante que retorna `False` ao esgotar o tempo máximo sem criação do arquivo."""
    arquivo = tmp_path / "ausente.txt"
    instantes = iter([0.0, 0.5, 1.1])

    monkeypatch.setattr(modulo_aguardar.time, "monotonic", lambda: next(instantes))
    monkeypatch.setattr(modulo_aguardar.time, "sleep", lambda _: None)

    assert aguardar_arquivo_criado(caminho_arquivo=arquivo, tempo_maximo=1.0, intervalo=0.5) is False


def test_aguardar_arquivo_criado_erro_inesperado(tmp_path: Path) -> None:
    """Garante que erros inesperados ao checar o arquivo são encapsulados com contexto."""
    with (
        patch("src.common.utils.aguardar_arquivo_criado.os.path.isfile", side_effect=OSError("erro io")),
        pytest.raises(Exception, match="Erro inesperado ao aguardar o arquivo"),
    ):
        aguardar_arquivo_criado(caminho_arquivo=tmp_path / "erro.txt")
