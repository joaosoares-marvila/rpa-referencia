"""Testes unitários do schema `ParametrosEstaticosProcessoSchema`."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from src.processes.process_1.schemas import ParametrosEstaticosProcessoSchema


def test_parametros_estaticos_processo_schema_valido(tmp_path: Path) -> None:
    """Garante que `ParametrosEstaticosProcessoSchema` aceita caminhos e strings válidos."""
    params = ParametrosEstaticosProcessoSchema(
        destinatarios_email=["equipe@exemplo.local"],
        diretorio_download=tmp_path / "downloads",
        diretorio_saida=tmp_path / "saida",
        diretorio_logs=tmp_path / "logs",
        label_processo="processo_1",
        nome_processo="Registro de Despesas",
        label_credenciais_iprocess_web="cred_iprocess",
    )

    assert params.label_processo == "processo_1"
    assert params.diretorio_download == tmp_path / "downloads"


def test_parametros_estaticos_processo_schema_rejeita_string_vazia(tmp_path: Path) -> None:
    """Garante que `ParametrosEstaticosProcessoSchema` rejeita `label_processo` vazio."""
    with pytest.raises(ValidationError):
        ParametrosEstaticosProcessoSchema(
            destinatarios_email=["equipe@exemplo.local"],
            diretorio_download=tmp_path / "downloads",
            diretorio_saida=tmp_path / "saida",
            diretorio_logs=tmp_path / "logs",
            label_processo="   ",
            nome_processo="Registro de Despesas",
            label_credenciais_iprocess_web="cred_iprocess",
        )
