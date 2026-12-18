"""Testes unitários do utilitário `mover_arquivo`."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from src.common.utils import mover_arquivo


def test_mover_arquivo_cria_destino_e_move(tmp_path: Path) -> None:
    """Garante criação da pasta de destino e movimentação do arquivo."""
    origem = tmp_path / "origem" / "relatorio.xlsx"
    origem.parent.mkdir()
    origem.write_text("dados", encoding="utf-8")
    destino = tmp_path / "destino"

    caminho_final = mover_arquivo(caminho_original=origem, pasta_destino=destino)

    assert Path(caminho_final) == destino / "relatorio.xlsx"
    assert Path(caminho_final).is_file()
    assert not origem.exists()


def test_mover_arquivo_inexistente_lanca_file_not_found(tmp_path: Path) -> None:
    """Garante que arquivo de origem ausente lança `FileNotFoundError`."""
    with pytest.raises(FileNotFoundError, match="não foi encontrado"):
        mover_arquivo(caminho_original=tmp_path / "ausente.txt", pasta_destino=tmp_path / "destino")


def test_mover_arquivo_erro_inesperado(tmp_path: Path) -> None:
    """Garante encapsulamento de erro inesperado durante a movimentação."""
    origem = tmp_path / "arquivo.txt"
    origem.write_text("dados", encoding="utf-8")

    with (
        patch("src.common.utils.mover_arquivo.shutil.move", side_effect=OSError("erro disco")),
        pytest.raises(Exception, match="Erro inesperado ao mover o arquivo"),
    ):
        mover_arquivo(caminho_original=origem, pasta_destino=tmp_path / "destino")
