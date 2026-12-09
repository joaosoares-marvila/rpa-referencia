"""Schema dos parâmetros estáticos do processo (YAML)."""

from pathlib import Path

from pydantic import BaseModel, ConfigDict


class ParametrosEstaticosProcessoSchema(BaseModel):
    """Parâmetros estáticos do processo, lidos de `resources/process_1/processo_1.yaml.example`.

    Attributes:
        destinatarios_email (list[str]): Destinatários do e-mail de encerramento.
        diretorio_download (Path): Pasta dos arquivos baixados.
        diretorio_saida (Path): Pasta dos arquivos de saída.
        diretorio_logs (Path): Pasta dos arquivos de log.
        label_processo (str): Identificador do log de tabela no Maestro e prefixo do arquivo de log.
        nome_processo (str): Nome do processo. Ainda não é usado nas mensagens de início e fim.
        label_credenciais_iprocess_web (str): Label da credencial do iProcess Web no cofre do Maestro.
    """

    model_config = ConfigDict(str_strip_whitespace=True, str_min_length=1)

    destinatarios_email: list[str]
    diretorio_download: Path
    diretorio_saida: Path
    diretorio_logs: Path
    label_processo: str
    nome_processo: str
    label_credenciais_iprocess_web: str
