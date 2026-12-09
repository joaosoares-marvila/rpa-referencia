from pathlib import Path

import yaml


def ler_yaml(caminho_arquivo: str | Path) -> dict[str, object]:
    """
    Lê um arquivo YAML e retorna seu conteúdo como um dicionário.

    Args:
        caminho_arquivo (str | Path): O caminho para o arquivo YAML.

    Raises:
        FileNotFoundError: Se o arquivo não existir.
        yaml.YAMLError: Se o conteúdo não for um YAML válido.
        Exception: Se o conteúdo não for um dicionário (ex.: arquivo vazio ou lista)
            ou se ocorrer algum erro inesperado ao ler o arquivo.

    Returns:
        dict[str, object]: O conteúdo do arquivo YAML como um dicionário.
    """
    try:
        with open(file=caminho_arquivo, encoding="utf-8-sig") as arquivo:
            conteudo = yaml.safe_load(stream=arquivo)

        if not isinstance(conteudo, dict):
            raise ValueError(f"O conteúdo do arquivo '{caminho_arquivo}' não é um dicionário.")
        return conteudo

    except FileNotFoundError as error:
        raise FileNotFoundError(f"O arquivo '{caminho_arquivo}' não foi encontrado.") from error

    except yaml.YAMLError as yaml_error:
        raise yaml.YAMLError(f"Erro ao ler o arquivo YAML | {yaml_error}") from yaml_error

    except Exception as error:
        raise Exception(f"Erro inesperado ao ler o arquivo YAML | {error}") from error
