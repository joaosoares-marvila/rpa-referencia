"""Testes unitários do utilitário `limpar_pasta`."""

from __future__ import annotations

import os
import time
from pathlib import Path
from unittest.mock import patch

import pytest

from src.common.utils import limpar_pasta


def test_limpar_pasta_cria_quando_inexistente(tmp_path: Path) -> None:
    """Garante que `limpar_pasta` cria o diretório caso ele ainda não exista."""
    pasta = tmp_path / "nova_pasta"

    limpar_pasta(caminho_pasta=pasta)

    assert pasta.is_dir()


def test_limpar_pasta_remove_arquivos_nao_recursivo(tmp_path: Path) -> None:
    """Garante remoção apenas dos arquivos da raiz quando `recursivo=False`."""
    pasta = tmp_path / "dados"
    subpasta = pasta / "sub"
    subpasta.mkdir(parents=True)
    arquivo_raiz = pasta / "a.txt"
    arquivo_sub = subpasta / "b.txt"
    arquivo_raiz.write_text("1", encoding="utf-8")
    arquivo_sub.write_text("2", encoding="utf-8")

    limpar_pasta(caminho_pasta=pasta, recursivo=False)

    assert not arquivo_raiz.exists()
    assert arquivo_sub.exists()


def test_limpar_pasta_remove_arquivos_recursivo(tmp_path: Path) -> None:
    """Garante remoção de arquivos em subpastas quando `recursivo=True`."""
    pasta = tmp_path / "dados"
    subpasta = pasta / "sub"
    subpasta.mkdir(parents=True)
    arquivo_raiz = pasta / "a.txt"
    arquivo_sub = subpasta / "b.txt"
    arquivo_raiz.write_text("1", encoding="utf-8")
    arquivo_sub.write_text("2", encoding="utf-8")

    limpar_pasta(caminho_pasta=pasta, recursivo=True)

    assert not arquivo_raiz.exists()
    assert not arquivo_sub.exists()


def test_limpar_pasta_respeita_dias_retencao(tmp_path: Path) -> None:
    """Garante preservação de arquivos recentes e remoção de arquivos anteriores à retenção."""
    pasta = tmp_path / "retencao"
    pasta.mkdir()
    antigo = pasta / "antigo.txt"
    recente = pasta / "recente.txt"
    antigo.write_text("old", encoding="utf-8")
    recente.write_text("new", encoding="utf-8")

    dez_dias_atras = time.time() - (10 * 24 * 60 * 60)
    os.utime(antigo, (dez_dias_atras, dez_dias_atras))

    limpar_pasta(caminho_pasta=pasta, dias_retencao=5)

    assert not antigo.exists()
    assert recente.exists()


def test_limpar_pasta_rejeita_arquivo_como_pasta(tmp_path: Path) -> None:
    """Garante que informar um arquivo em vez de diretório lança `NotADirectoryError`."""
    arquivo = tmp_path / "arquivo.txt"
    arquivo.write_text("x", encoding="utf-8")

    with pytest.raises(NotADirectoryError, match="não é uma pasta"):
        limpar_pasta(caminho_pasta=arquivo)


def test_limpar_pasta_rejeita_retencao_negativa(tmp_path: Path) -> None:
    """Garante que `dias_retencao` negativo lança `ValueError`."""
    pasta = tmp_path / "pasta"
    pasta.mkdir()

    with pytest.raises(ValueError, match="não podem ser negativos"):
        limpar_pasta(caminho_pasta=pasta, dias_retencao=-1)


def test_limpar_pasta_propaga_file_not_found(tmp_path: Path) -> None:
    """Garante propagação de `FileNotFoundError` se o arquivo sumir durante a remoção."""
    pasta = tmp_path / "pasta"
    pasta.mkdir()
    (pasta / "item.txt").write_text("x", encoding="utf-8")

    with (
        patch("src.common.utils.limpar_pasta.os.remove", side_effect=FileNotFoundError("sumiu")),
        pytest.raises(FileNotFoundError),
    ):
        limpar_pasta(caminho_pasta=pasta)


def test_limpar_pasta_erro_inesperado(tmp_path: Path) -> None:
    """Garante encapsulamento de erros inesperados durante a limpeza."""
    pasta = tmp_path / "pasta"
    pasta.mkdir()
    (pasta / "item.txt").write_text("x", encoding="utf-8")

    with (
        patch("src.common.utils.limpar_pasta.os.remove", side_effect=PermissionError("bloqueado")),
        pytest.raises(Exception, match="Erro inesperado ao limpar a pasta"),
    ):
        limpar_pasta(caminho_pasta=pasta)
