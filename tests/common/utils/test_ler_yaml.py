"""Testes unitários do utilitário `ler_yaml`."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from unittest.mock import patch

import pytest
import yaml

from src.common.utils import ler_yaml


def test_ler_yaml_retorna_dicionario(arquivo_yaml_temporario: Callable[[str, str], Path]) -> None:
    """Garante leitura de arquivo YAML válido com suporte a acentuação e retorno em dicionário."""
    caminho = arquivo_yaml_temporario("chave: valor\nnumero: 42\n", "valido.yaml")

    conteudo = ler_yaml(caminho_arquivo=caminho)

    assert conteudo == {"chave": "valor", "numero": 42}


def test_ler_yaml_arquivo_inexistente_lanca_file_not_found(tmp_path: Path) -> None:
    """Garante que arquivo ausente lança `FileNotFoundError`."""
    with pytest.raises(FileNotFoundError, match="não foi encontrado"):
        ler_yaml(caminho_arquivo=tmp_path / "ausente.yaml")


def test_ler_yaml_invalido_lanca_yaml_error(arquivo_yaml_temporario: Callable[[str, str], Path]) -> None:
    """Garante que sintaxe YAML inválida lança `yaml.YAMLError`."""
    caminho = arquivo_yaml_temporario("chave: [1, 2\n", "invalido.yaml")

    with pytest.raises(yaml.YAMLError, match="Erro ao ler o arquivo YAML"):
        ler_yaml(caminho_arquivo=caminho)


def test_ler_yaml_nao_dicionario_lanca_erro(arquivo_yaml_temporario: Callable[[str, str], Path]) -> None:
    """Garante que YAML cujo conteúdo raiz não é dicionário gera exceção contextualizada."""
    caminho = arquivo_yaml_temporario("- item1\n- item2\n", "lista.yaml")

    with pytest.raises(Exception, match="Erro inesperado ao ler o arquivo YAML"):
        ler_yaml(caminho_arquivo=caminho)


def test_ler_yaml_erro_inesperado_leitura() -> None:
    """Garante encapsulamento de erro inesperado durante abertura do arquivo."""
    with (
        patch("builtins.open", side_effect=PermissionError("sem permissao")),
        pytest.raises(Exception, match="Erro inesperado ao ler o arquivo YAML"),
    ):
        ler_yaml(caminho_arquivo="qualquer.yaml")
