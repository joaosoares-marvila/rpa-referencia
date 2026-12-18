"""Fixtures compartilhadas da suíte de testes unitários."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import pandas as pd
import pytest

from src.common.maestro import BotcityMaestro
from src.processes.process_1.schemas import DespesaSchema


@pytest.fixture(autouse=True)
def resetar_estado_maestro() -> Iterator[None]:
    """Reseta os atributos de classe de `BotcityMaestro` antes e depois de cada teste.

    Yields:
        Iterator[None]: Controle de ciclo de vida da fixture pelo pytest.
    """
    BotcityMaestro.conectado = None
    BotcityMaestro._maestro = None
    BotcityMaestro._parametros = None
    BotcityMaestro._tarefa_finalizada = False
    yield
    BotcityMaestro.conectado = None
    BotcityMaestro._maestro = None
    BotcityMaestro._parametros = None
    BotcityMaestro._tarefa_finalizada = False


@pytest.fixture
def arquivo_yaml_temporario(tmp_path: Path) -> Callable[[str, str], Path]:
    """Fornece fábrica para criar arquivos YAML temporários em `tmp_path`.

    Args:
        tmp_path (Path): Diretório temporário isolado fornecido pelo pytest.

    Returns:
        Callable[[str, str], Path]: Função auxiliar que grava o conteúdo YAML e retorna o caminho.
    """

    def _criar(conteudo: str, nome_arquivo: str = "config.yaml") -> Path:
        caminho_arquivo = tmp_path / nome_arquivo
        caminho_arquivo.write_text(conteudo, encoding="utf-8")
        return caminho_arquivo

    return _criar


@pytest.fixture
def despesa_factory() -> Callable[..., DespesaSchema]:
    """Fornece fábrica de instâncias válidas de `DespesaSchema` para os testes.

    Returns:
        Callable[..., DespesaSchema]: Função auxiliar que cria `DespesaSchema` com valores padrão ou sobrescritos.
    """

    def _criar(**sobrescritas: Any) -> DespesaSchema:
        dados: dict[str, Any] = {
            "id": "EXP-001",
            "data": date(2026, 3, 15),
            "solicitante": "Ana Silva",
            "categoria": "Travel",
            "valor": Decimal("150.75"),
            "descricao": "Passagem aérea",
            "status": None,
        }
        dados.update(sobrescritas)
        return DespesaSchema(**dados)

    return _criar


@pytest.fixture
def planilha_despesas_factory(tmp_path: Path) -> Callable[..., Path]:
    """Fornece fábrica de planilhas Excel temporárias no formato esperado pelo relatório de despesas.

    Args:
        tmp_path (Path): Diretório temporário isolado fornecido pelo pytest.

    Returns:
        Callable[..., Path]: Função auxiliar que gera um arquivo `.xlsx` e retorna seu caminho.
    """

    def _criar(
        linhas: list[dict[str, str]] | None = None,
        nome_arquivo: str = "despesas.xlsx",
        sheet_name: str = "Despesas",
    ) -> Path:
        registros = linhas or [
            {
                "Id": "EXP-001",
                "Date": "2026-03-15",
                "Requester": "Ana Silva",
                "Category": "Travel",
                "Value": "150.75",
                "Description": "Passagem aérea",
                "Status": "",
            }
        ]
        caminho_arquivo = tmp_path / nome_arquivo
        pd.DataFrame(registros).to_excel(excel_writer=caminho_arquivo, sheet_name=sheet_name, index=False)
        return caminho_arquivo

    return _criar
