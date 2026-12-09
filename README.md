# RPA Exemplo

Exemplo de RPAs em Python e base da arquitetura de referência. O repositório automatiza, de ponta a ponta, o registro de despesas no iProcess Web: baixa o relatório de despesas do site, registra cada despesa, grava o status de cada uma na própria planilha e reporta o resultado ao BotCity Maestro.

Hoje há um processo: o [processo 1](src/processes/process_1/README.md), de registro de despesas.

## Sumário

- [Stack](#stack)
- [Pré-requisitos e plataforma](#pré-requisitos-e-plataforma)
- [Instalação de dependências](#instalação-de-dependências)
- [Estrutura do repositório](#estrutura-do-repositório)
- [Ponto de entrada e carga de processo](#ponto-de-entrada-e-carga-de-processo)
- [Pacotes compartilhados](#pacotes-compartilhados)
- [Configuração compartilhada](#configuração-compartilhada)
- [Índice dos processos](#índice-dos-processos)
- [Como criar um novo processo](#como-criar-um-novo-processo)
- [Como executar](#como-executar)
- [Convenções observadas](#convenções-observadas)
- [Testes](#testes)
- [Pontos de atenção](#pontos-de-atenção)
- [Pendências `[A confirmar]`](#pendências-a-confirmar)

## Stack

Versões declaradas em [pyproject.toml](pyproject.toml) e versões travadas em [requirements.txt](requirements.txt).

| Tecnologia | Função no projeto | Declarada (`pyproject.toml`) | Travada (`requirements.txt`) |
|---|---|---|---|
| Python | Linguagem do projeto | `>=3.13` | não se aplica |
| botcity-maestro-sdk | Comunicação com o BotCity Maestro: parâmetros, credenciais, logs, artefatos, alertas e finalização da tarefa | `>=0.9.1` | `0.9.1` |
| selenium | Automação do navegador Chrome | `>=4.51.0` | `4.51.0` |
| pandas | Leitura e gravação da planilha de despesas | `>=3.0.6` | `3.0.6` |
| openpyxl | Engine de leitura e escrita de `.xlsx` usada pelo pandas (sem import direto no código) | `>=3.1.5` | `3.1.5` |
| pydantic | Schemas e validação dos dados | `>=2.14.1` | `2.14.1` |
| loguru | Logging | `>=0.7.3` | `0.7.3` |
| pyyaml | Leitura dos arquivos YAML de parâmetros | `>=6.0.3` | `6.0.3` |
| ruff | Lint, configurado em `[tool.ruff]` (listado também no grupo `dev`) | `>=0.17.2` | ausente |
| python-dotenv | Carrega o `.env` com `load_dotenv()` em [bot.py](bot.py) | `>=1.2.4` | `1.2.4` |
| tenacity | Repete a gravação da planilha em caso de `OSError`, até 5 tentativas ([relatorio_despesas_excel.py](src/processes/process_1/files/relatorio_despesas_excel.py)) | `>=9.2.1` | `9.2.1` |
| requests | Declarado, sem `import` em `src/` nem em `bot.py` | `>=2.34.2` | `2.34.2` |

## Pré-requisitos e plataforma

- **Python 3.13**, conforme `requires-python` em [pyproject.toml](pyproject.toml) e [.python-version](.python-version).
- **Google Chrome**, usado por `Chrome(options=...)` em [obter_driver.py](src/common/utils/obter_driver.py). A versão não é declarada.
- **Windows**: o script [gerar_zip_botcity.bat](gerar_zip_botcity.bat) usa comandos de `cmd` (`where`, `tar`, `%TEMP%`), e os caminhos de exemplo dos YAML são `C:\...`.
- **Git** no PATH, exigido por [gerar_zip_botcity.bat](gerar_zip_botcity.bat) (`git ls-files`).
- **BotCity Maestro**: o [botcity_maestro.py](src/common/maestro/botcity_maestro.py) conecta com `BotMaestroSDK.from_sys_args()`. Fora do Maestro, as operações que dependem dele não fazem nada ou falham (ver [Pontos de atenção](#pontos-de-atenção)).
- **Site iProcess Web**: produção, em `https://www.iprocess.com.br/treinamento/rpa/login.html`, ou homologação, em `https://www.iprocess-hml.com.br/treinamento/rpa/login.html`. A escolha depende de `ambiente_prd` ([iprocess_web.py](src/processes/process_1/apps/iprocess_web.py)).
- **Servidor SMTP**, somente quando `enviar_email` estiver habilitado. O host e a porta vêm dos parâmetros `smtp_servidor` e `smtp_porta`.
- **Credenciais**, no cofre do Maestro (labels `iprocess_web` e `smtp` nos YAML de exemplo) ou nas variáveis de ambiente `login_iprocess_web`, `senha_iprocess_web`, `login_smtp` e `senha_smtp`.

## Instalação de dependências

O repositório não documenta um comando de instalação. As fontes disponíveis são:

- [pyproject.toml](pyproject.toml): dependências declaradas.
- [uv.lock](uv.lock): versões travadas pelo uv.
- [requirements.txt](requirements.txt): exportado pelo uv, conforme o cabeçalho do próprio arquivo (`uv export --no-dev --no-hashes -o requirements.txt`).

Comandos possíveis, a confirmar com o responsável pelo repositório:

```bash
uv sync                            # [A confirmar] instala a partir do pyproject.toml e do uv.lock
pip install -r requirements.txt    # [A confirmar] instala a versão exportada
```

Divergência: o `pyproject.toml` lista `ruff` em `dependencies`, mas o `requirements.txt` não o contém. Ver [Pendências](#pendências-a-confirmar).

## Estrutura do repositório

```text
rpa-exemplo-master/
├── bot.py                                  # Ponto de entrada: escolhe o processo pelo parâmetro `processo`
├── pyproject.toml                          # Metadados, dependências e configuração do ruff
├── requirements.txt                        # Dependências exportadas pelo uv (sem ruff)
├── uv.lock                                 # Versões travadas pelo uv
├── .python-version                         # Versão do Python: 3.13
├── .env.example                            # Modelo de variáveis de ambiente, lido por load_dotenv()
├── .gitignore                              # Itens ignorados pelo git (.env, *.xlsx, *.zip, logs/, etc.)
├── gerar_zip_botcity.bat                   # Gera rpa-exemplo.zip com os arquivos versionados e não ignorados
├── rpa-exemplo.zip                         # Pacote gerado pelo .bat
├── docs/
│   ├── arquitetura-referencia.md           # Arquitetura de referência RPA (documento normativo)
│   ├── analise-codigo/                     # Relatório de análise do código do repositório
│   ├── especificacao/                      # Especificação da tarefa robotizada do processo 1 (.md, .docx, BPMN, diagramas)
│   └── superpowers/                        # Planos e design da arquitetura de referência
├── resources/
│   ├── common/
│   │   └── compartilhado.yaml.example      # Parâmetros estáticos compartilhados (label da credencial SMTP)
│   └── process_1/
│       └── processo_1.yaml.example         # Parâmetros estáticos do processo 1
└── src/
    ├── common/                             # Código compartilhado por todos os processos
    │   ├── configs/                        # Funções que carregam parâmetros e credenciais, e configuram o log
    │   ├── maestro/                        # BotcityMaestro: wrapper sobre o SDK da BotCity
    │   ├── schemas/                        # Modelos pydantic: credenciais, parâmetros, log e resultado de lote
    │   └── utils/                          # Funções de Chrome, e-mail, YAML, arquivos e pastas
    └── processes/
        └── process_1/                      # Processo 1: registro de despesas no iProcess Web
            ├── apps/                       # Automação do site (IprocessWeb)
            ├── configs/                    # Parâmetros e credenciais do processo
            ├── files/                      # Leitura e escrita da planilha (RelatorioDespesasExcel)
            ├── schemas/                    # Modelos do processo (DespesaSchema, parâmetros, credenciais)
            ├── tasks/                      # Registro do lote de despesas e finalização do processo
            ├── processo.py                 # Orquestração: executar_processo_1
            └── README.md                   # Design técnico do processo
```

Não estão listados `.venv/`, `.ruff_cache/` e os `__pycache__/`, que são ambiente local ou saída de ferramenta.

## Ponto de entrada e carga de processo

O processo é escolhido pelo parâmetro `processo`, lido em [bot.py](bot.py). O `match` mapeia cada valor a um processo. Hoje só o valor `"1"` está mapeado.

```mermaid
flowchart TD
    A["bot.py: main()"] --> B["BotcityMaestro.ler_parametro('processo')"]
    B --> C{"match processo"}
    C -->|"'1'"| D["import executar_processo_1<br/>(só depois da escolha)"]
    C -->|outro valor| E["Exception: Processo não mapeado"]
    D --> F["executar_processo_1()"]
    F -->|erro| G["BotcityMaestro.finalizar_tarefa_erro<br/>e raise"]
    E --> G
```

Pontos da carga:

- O import do processo acontece dentro do `try`, depois da escolha. Assim, falhas de inicialização também são reportadas ao Maestro.
- A importação de `src.processes.process_1` não lê arquivos nem credenciais. O YAML e as credenciais são lidos quando `executar_processo_1` chama `carregar_parametros_credenciais_processo`. Ver [configs/__init__.py](src/processes/process_1/configs/__init__.py).
- Na falha, `bot.py` chama `finalizar_tarefa_erro` com a tag `processo` e relança a exceção.

## Pacotes compartilhados

| Pacote | Responsabilidade | Principais itens | Usado por |
|---|---|---|---|
| [src/common/configs/](src/common/configs/) | Funções que carregam os parâmetros de execução, os parâmetros estáticos e as credenciais compartilhados, e configuram o log. Nada é lido na importação | `carregar_parametros_credenciais_compartilhados`, `configurar_log` | process_1 |
| [src/common/maestro/](src/common/maestro/) | Acesso ao BotCity Maestro | `BotcityMaestro`, `AlertType` | bot.py, configs, process_1 |
| [src/common/schemas/](src/common/schemas/) | Modelos pydantic compartilhados | `CredenciaisSchema`, `NivelLog`, `LogSchema`, `ResultadoLoteSchema`, `ParametrosExecucaoCompartilhadosSchema`, `ParametrosEstaticosCompartilhadosSchema`, `CredenciaisCompartilhadasSchema` | configs, maestro, process_1 |
| [src/common/utils/](src/common/utils/) | Funções utilitárias e exceção de regra de negócio | `obter_driver`, `enviar_email`, `ler_yaml`, `limpar_pasta`, `mover_arquivo`, `aguardar_arquivo_criado`, `RegraNegocioError` | process_1 |

Detalhes:

- `configurar_log` substitui os handlers anteriores. O console e o arquivo recebem todos os níveis. O log de tabela do Maestro recebe somente `INFO` e acima.
- `BotcityMaestro` tem métodos que não fazem nada fora do ambiente da BotCity: `registrar_log`, `enviar_artefato`, `finalizar_tarefa_sucesso`, `finalizar_tarefa_erro` e `alertar`.

## Configuração compartilhada

### Variáveis de ambiente

Lidas por `os.getenv`, fora do Maestro. O [.env](.env.example) é carregado por `load_dotenv()`, chamado em [bot.py](bot.py) antes de qualquer leitura.

| Variável | Lida em | Padrão na leitura local | Observação |
|---|---|---|---|
| `processo` | [botcity_maestro.py](src/common/maestro/botcity_maestro.py), via `ler_parametro` | nenhum | Valor `"1"` escolhe o processo 1 |
| `ambiente_prd` | [carregar_parametros_credenciais_compartilhados.py](src/common/configs/carregar_parametros_credenciais_compartilhados.py) | nenhum: ausente ou vazia, a validação falha | Valor verdadeiro (ex.: `True`) usa o site de produção. Valor falso (ex.: `False`), o de homologação |
| `headless` | mesmo arquivo | `"False"`, quando a variável não existe | Vazia falha a validação |
| `enviar_email` | mesmo arquivo | nenhum: ausente ou vazia, a validação falha | Valor booleano |
| `smtp_servidor` | mesmo arquivo | `None` | Host do SMTP |
| `smtp_porta` | mesmo arquivo | nenhum: ausente ou vazia, a validação falha | Porta do SMTP. O [.env.example](.env.example) traz `587` |
| `login_smtp`, `senha_smtp` | mesmo arquivo | nenhum | Usados somente fora do Maestro. Dentro dele, a credencial vem do cofre pela label `smtp` |
| `login_iprocess_web`, `senha_iprocess_web` | [carregar_parametros_credenciais_processo.py](src/processes/process_1/configs/carregar_parametros_credenciais_processo.py) | nenhum | Usados somente fora do Maestro. Dentro dele, a credencial vem do cofre pela label `iprocess_web` |

Dentro do Maestro, `ler_parametro` lê os parâmetros da execução, e as variáveis de ambiente não são usadas. Ver [Pontos de atenção](#pontos-de-atenção).

### Arquivos YAML

Os caminhos são calculados a partir do próprio arquivo `.py`, e não do diretório de execução. Os arquivos são lidos com o sufixo `.example`:

- [compartilhado.yaml.example](resources/common/compartilhado.yaml.example): `label_credenciais_smtp: smtp`.
- [processo_1.yaml.example](resources/process_1/processo_1.yaml.example): parâmetros do processo 1. Detalhes no [README do processo](src/processes/process_1/README.md).

## Índice dos processos

| Processo | Pasta | Descrição | README |
|---|---|---|---|
| process_1 | [src/processes/process_1/](src/processes/process_1/) | Registro de despesas no iProcess Web (`nome_processo` do YAML de exemplo) | [README do processo 1](src/processes/process_1/README.md) |

Os processos foram identificados pelo `match` em [bot.py](bot.py), que é o único registro explícito. Não há outro mecanismo de registro no repositório.

## Como criar um novo processo

Não há modelo de processo no repositório. Pelo que o código mostra, a estrutura do processo 1 é o padrão de referência:

1. Criar o pacote `src/processes/<nome_do_processo>/`, com um `__init__.py` que exporte a função de entrada, como faz [src/processes/process_1/__init__.py](src/processes/process_1/__init__.py).
2. Adicionar um `case` ao `match processo` em [bot.py](bot.py), com o valor do parâmetro `processo` correspondente.
3. Se o processo tiver parâmetros próprios, seguir a estrutura de `configs/` e de `resources/<nome_do_processo>/`. Os caminhos e as labels estão fixos no código do processo 1 e não há um carregador genérico. `[A confirmar]` se essa é a convenção desejada.

## Como executar

- **Pelo Maestro:** o Maestro executa [bot.py](bot.py). O parâmetro `processo` deve valer `"1"` para executar o processo 1.
- **Gerar o pacote:** executar [gerar_zip_botcity.bat](gerar_zip_botcity.bat) em um repositório git. O script lista os arquivos versionados e não ignorados, e gera `rpa-exemplo.zip`. A pasta atual não é um repositório git, então o script não gera o pacote aqui (ver [Pontos de atenção](#pontos-de-atenção)).
- **Execução local:** não há comando documentado. A execução local não foi validada. `[A confirmar]`

## Convenções observadas

- Nomes, mensagens e docstrings em português (pt-BR).
- Chamadas com argumentos nomeados, por exemplo `open(file=...)`, `os.getenv(key=...)` e `WebDriverWait(driver=..., timeout=10)`.
- Docstrings no formato Google (`Args`, `Raises`, `Returns`).
- Funções públicas encapsulam o corpo em `try/except` e relançam `Exception` com a mensagem `"Erro inesperado ... | {error}"`. O separador ` | ` é o padrão das mensagens.
- Logs com `loguru`. Não há `logger.bind` no código.
- Ruff configurado com `line-length = 120`, `target-version = "py313"` e as regras `E`, `F`, `I`, `B`, `UP`, `N` e `SIM`.

## Testes

A busca não encontrou testes automatizados. Foram buscados, fora de `.venv/`: arquivos `test_*.py` e `*_test.py`, pastas `tests/` ou `test/`, `conftest.py`, `pytest.ini`, `tox.ini` e `Makefile`. Também não há comando de teste em [pyproject.toml](pyproject.toml) ou em [requirements.txt](requirements.txt).

## Pontos de atenção

Os itens abaixo foram verificados pela leitura do código. Nenhum deles foi reproduzido com execução nesta atualização.

1. **`ler_parametro` fora do Maestro lê variáveis de ambiente.** Sem conexão ao Maestro, [botcity_maestro.py](src/common/maestro/botcity_maestro.py) devolve `os.getenv(nome)`, ou `padrao` quando a variável não existe. Dentro do Maestro, o valor vem de `get_execution().parameters`.
2. **`_conectar` guarda o resultado da tentativa.** Quando a tentativa devolve um resultado, `conectado` é preenchido e não há nova tentativa. Quando `BotMaestroSDK.from_sys_args()` lança exceção, nada é guardado e a próxima chamada tenta de novo. `[A confirmar]` qual dos dois casos ocorre fora do Maestro com o SDK 0.9.1.
3. **Valores ausentes ou vazios nas variáveis de ambiente.** `ambiente_prd`, `enviar_email` e `smtp_porta` não têm padrão na leitura local. Ausentes ou vazios, a validação falha. `headless` tem padrão `"False"` quando a variável não existe, mas vazia também falha. O [.env.example](.env.example) deixa `headless`, `enviar_email` e `ambiente_prd` vazios, então copiar o modelo sem preencher esses valores faz a execução falhar.
4. **YAML de exemplo usado como configuração real.** O código lê `*.yaml.example`, e não os YAMLs reais de `resources/`.
5. **Código sem uso.** Em `processo_1`, `nome_processo` é lido, mas a docstring informa que ainda não é usado nas mensagens.
6. **Dependências divergentes.** `ruff` está em `[project].dependencies` e fora do `requirements.txt`, que foi exportado com `--no-dev`. `requests` está declarado e não é importado em nenhum arquivo de `src/` nem em `bot.py`.
7. **Arquivos da raiz que não são código de processo.** `rpa-exemplo.zip` é o pacote gerado pelo `.bat`, ignorado pelo `.gitignore` (`*.zip`).
8. **Script de pacote depende de git.** [gerar_zip_botcity.bat](gerar_zip_botcity.bat) usa `git ls-files`. Fora de um repositório git, a lista de arquivos fica vazia e o script termina com "Nenhum arquivo encontrado para zipar".
9. **Caminhos fixos do Windows nos exemplos.** `diretorio_download`, `diretorio_saida` e `diretorio_logs` são `C:\caminho\para\...` nos YAML de exemplo.
10. **Especificação do processo 1 diverge do código.** As divergências estão listadas no [README do processo](src/processes/process_1/README.md#pontos-de-atenção).

## Pendências `[A confirmar]`

- Comando de instalação preferido: `uv sync` ou `pip install -r requirements.txt`.
- Fonte da verdade das dependências: `ruff` deve constar no `requirements.txt` ou só no `pyproject.toml`? Ruff deve continuar sendo dependência de execução?
- `requests` é para uso futuro ou deve ser removido?
- Caminho esperado dos YAML: `resources/<processo>/*.yaml.example`, como está no código, ou `resources/configs/*.yaml`, como está no `.gitignore`?
- Existe um comando de execução local esperado? Hoje a execução fora do Maestro depende das variáveis de ambiente (ponto 3).
- Qual valor de `ambiente_prd` deve ser usado na execução local?
- A especificação do processo 1 ou o código deve prevalecer nas divergências listadas no [README do processo](src/processes/process_1/README.md#pontos-de-atenção)?
