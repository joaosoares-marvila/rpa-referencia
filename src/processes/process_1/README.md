# Processo 1: registro de despesas no iProcess Web

Design técnico do processo 1, descrito a partir do código deste pacote. O [README da raiz](../../../README.md) descreve o repositório e os pacotes compartilhados.

## Sumário

- [Contexto e objetivo](#contexto-e-objetivo)
- [Entradas e saídas](#entradas-e-saídas)
- [Decomposição](#decomposição)
- [Fluxo de execução](#fluxo-de-execução)
- [Regras de negócio](#regras-de-negócio)
- [Exceções e tratamento de erros](#exceções-e-tratamento-de-erros)
- [Dados](#dados)
- [Configuração](#configuração)
- [Como executar](#como-executar)
- [Pontos de atenção](#pontos-de-atenção)
- [Especificação de negócio](#especificação-de-negócio)

## Contexto e objetivo

Baixa do iProcess Web o relatório de despesas (`expenses.xlsx`), registra no site cada despesa da planilha, grava o status de cada uma na própria planilha, envia a planilha ao Maestro como artefato e, se o envio estiver habilitado, a envia por e-mail. Ao final, reporta o resultado ao Maestro. O site usado (produção ou homologação) é escolhido por `ambiente_prd`. Ver [executar_processo_1](processo.py).

## Entradas e saídas

### Entradas

| Entrada | Origem | Como é usada |
|---|---|---|
| Site iProcess Web | Produção, `https://www.iprocess.com.br/treinamento/rpa/login.html`, ou homologação, `https://www.iprocess-hml.com.br/treinamento/rpa/login.html`, conforme `ambiente_prd`, em [iprocess_web.py](apps/iprocess_web.py) | Login, download do relatório e registro das despesas |
| Credenciais do iProcess Web | Cofre do Maestro, label `iprocess_web`, ou variáveis `login_iprocess_web` e `senha_iprocess_web` | Login no site |
| Relatório `expenses.xlsx` | Baixado pelo próprio site, para `diretorio_download` | Lido em [relatorio_despesas_excel.py](files/relatorio_despesas_excel.py) |
| Parâmetros do processo | [processo_1.yaml.example](../../../resources/process_1/processo_1.yaml.example) | Pastas, destinatários e labels |

### Saídas

| Saída | Destino | Condição |
|---|---|---|
| Planilha `expenses.xlsx` com a coluna `Status` preenchida | Movida para `diretorio_saida` | Sempre, ao fim do lote, depois da gravação única |
| Artefato no Maestro | Tarefa do Maestro, com o nome do arquivo | Sempre, após mover a planilha |
| E-mail com a planilha em anexo | `destinatarios_email`, com assunto `Processo 1 - Relatório de despesas` | Somente quando `enviar_email` estiver habilitado |
| Arquivo de log | `diretorio_logs`, nome `<label_processo>_<AAAA-MM-DD_HH-MM-SS>.log` | Sempre |
| Log de tabela no Maestro | Tabela `despesas_iprocess_web` | Níveis `INFO` e acima |
| Alerta no Maestro (`WARN`) | Título "Processo 1 - Falha ao registrar despesa" | Uma vez para cada despesa com falha |
| Alerta no Maestro (`WARN`) | Título "Processo 1 - Falha ao gravar relatório de despesas" | Quando a gravação da planilha falha |
| Alerta no Maestro (`ERROR`) | Título "Processo 1 - Falha ao enviar e-mail do relatório" | Quando o envio de e-mail falha |
| Finalização da tarefa no Maestro | `SUCCESS` ou `PARTIALLY_COMPLETED`, pela finalização do processo. `FAILED` em erro não tratado | Ao fim do processo |

## Decomposição

| Módulo | Responsabilidade | Interface pública |
|---|---|---|
| [processo.py](processo.py) | Orquestra o processo de ponta a ponta | `executar_processo_1() -> None` |
| [apps/iprocess_web.py](apps/iprocess_web.py) | Automação do site: login, download do relatório e registro de cada despesa | `IprocessWeb(driver, login, senha, ambiente_prd)`, com `baixar_relatorio_despesas(diretorio_download)` e `registrar_despesa(despesa)` |
| [files/relatorio_despesas_excel.py](files/relatorio_despesas_excel.py) | Leitura da planilha e gravação do status de todas as despesas | `RelatorioDespesasExcel(caminho_arquivo)`, com `ler()` e `atualizar_despesas(despesas)` |
| [tasks/registrar_despesas.py](tasks/registrar_despesas.py) | Registra o lote, alerta as falhas, grava a planilha uma vez ao fim e conta processados e falhas | `registrar_despesas(iprocess_web, despesas, relatorio_despesas_excel) -> ResultadoLoteSchema` |
| [tasks/finalizar_processo.py](tasks/finalizar_processo.py) | Envia o e-mail, se habilitado, alerta falha de envio e reporta a finalização ao Maestro | `finalizar_processo(...) -> None` |
| [schemas/despesa_schema.py](schemas/despesa_schema.py) | Modelo de uma linha da planilha, com validação | `DespesaSchema` |
| [schemas/parametros_estaticos_processo_schema.py](schemas/parametros_estaticos_processo_schema.py) | Modelo dos parâmetros do YAML | `ParametrosEstaticosProcessoSchema` |
| [schemas/credenciais_processo_schema.py](schemas/credenciais_processo_schema.py) | Modelo das credenciais do processo | `CredenciaisProcessoSchema` |
| [configs/carregar_parametros_credenciais_processo.py](configs/carregar_parametros_credenciais_processo.py) | Lê e valida o YAML do processo e obtém as credenciais do Maestro ou das variáveis de ambiente | `carregar_parametros_credenciais_processo() -> (ParametrosEstaticosProcessoSchema, CredenciaisProcessoSchema)` |
| [configs/__init__.py](configs/__init__.py) | Expõe a função de carregamento. Nenhuma leitura acontece na importação | `carregar_parametros_credenciais_processo` |

Dependências do pacote `common`, em `src/common/`:

- `configs`: `carregar_parametros_credenciais_compartilhados` e `configurar_log`.
- `maestro`: `BotcityMaestro`.
- `schemas`: `ResultadoLoteSchema`.
- `utils`: `obter_driver`, `limpar_pasta`, `mover_arquivo`, `enviar_email`, `aguardar_arquivo_criado` e `RegraNegocioError`.

Dependências externas: Selenium (Chrome), pandas (com openpyxl como engine), pydantic, loguru, PyYAML, tenacity (repetição da gravação da planilha) e botcity-maestro-sdk (alertas e finalização).

Não há classe base nem método obrigatório de interface. O ponto de entrada real é `executar_processo_1()`, chamado por [bot.py](../../../bot.py).

## Fluxo de execução

```mermaid
flowchart TD
    A["executar_processo_1()"] --> B["carregar parâmetros e credenciais<br/>(compartilhados e do processo)"]
    B --> C["configurar_log"]
    C --> D["limpar_pasta: diretorio_download e diretorio_saida"]
    D --> E["obter_driver"]
    E --> F["IprocessWeb(...): autentica no site"]
    F --> G["baixar_relatorio_despesas: expenses.xlsx"]
    G --> H["RelatorioDespesasExcel.ler()"]
    H --> I["registrar_despesas(): uma despesa por vez"]
    I --> J["atualizar_despesas(): grava a planilha uma vez"]
    J --> K["mover_arquivo para diretorio_saida"]
    K --> L["BotcityMaestro.enviar_artefato"]
    L --> M["finalizar_processo: e-mail, se habilitado, e finalizar_tarefa_sucesso"]
    A -.->|erro| N["finalizar_tarefa_erro e raise"]
    M --> O["finally: driver.quit() e limpeza de logs com mais de 7 dias"]
    N --> O
```

Observações sobre a ordem:

- A limpeza de `diretorio_download` e de `diretorio_saida` acontece no início da execução.
- A planilha é gravada uma única vez, ao fim do lote, no arquivo de `diretorio_download`. Só depois é movida para `diretorio_saida`.
- O artefato é enviado antes do e-mail.
- Falha no e-mail não interrompe o processo. Ver [Exceções e tratamento de erros](#exceções-e-tratamento-de-erros).

## Regras de negócio

### Registro de uma despesa

Em [iprocess_web.py](apps/iprocess_web.py), `registrar_despesa`:

1. Clica no link "Register Expense".
2. Preenche os campos pelo `id`: `Id`, `Date`, `Requester`, `Category` (seleção pelo texto visível), `Value` e `Description`. O campo `Date` recebe `str(data)`, no formato `AAAA-MM-DD`.
3. Se `descricao` estiver vazia, envia o texto `"Nenhuma descrição fornecida"`.
4. Clica em `btnRegister`.
5. Lê o texto de `//div[@class='content']//div`:
   - Se contiver `"Despesa cadastrada com sucesso!"`, o retorno é `"OK"`.
   - Caso contrário, lança `RegraNegocioError` com a mensagem `"Erro ao registrar despesa no IprocessWeb | <texto exibido pelo site>"`, que vira o status da despesa.
6. Qualquer outra exceção durante o cadastro é embrulhada em `"Erro inesperado ao registrar despesa no iProcess Web | ..."`. No lote, o status vira `"Erro inesperado | <mensagem>"`.

### Validação de cada linha

Cada linha da planilha vira um `DespesaSchema`, em [despesa_schema.py](schemas/despesa_schema.py). Todas as colunas são lidas como texto.

| Campo | Coluna | Tipo | Obrigatório | Regra |
|---|---|---|---|---|
| `id` | `Id` | `str` | Sim | Não pode ser vazio nem só espaços |
| `data` | `Date` | `date` | Sim | Texto vazio ou só com espaços é rejeitado. Formatos aceitos, nesta ordem: `AAAA-MM-DD HH:MM:SS`, `AAAA-MM-DD` e `DD/MM/AAAA`. Outro formato falha |
| `solicitante` | `Requester` | `str` | Sim | Não pode ser vazio nem só espaços |
| `categoria` | `Category` | `str` | Sim | Não pode ser vazia nem só espaços. Deve ser igual ao texto de uma opção do select `Category` do site |
| `valor` | `Value` | `Decimal` | Sim | Convertido para `Decimal`. Não há regra de faixa de valor |
| `descricao` | `Description` | `str` | Não | Texto vazio ou só com espaços vira `None` |
| `status` | `Status` | `str` | Não | Texto vazio vira `None`. É preenchido pelo processo |

### Leitura da planilha

Em [relatorio_despesas_excel.py](files/relatorio_despesas_excel.py), `ler()` lê a primeira aba e, antes de validar as linhas, procura `Id` repetidos depois de `strip`. Se houver, lança `ValueError` com a mensagem `"Ids repetidos no relatório de despesas | <ids>"`. Com isso, o processo para antes de qualquer cadastro.

### Resultado por despesa

Em [registrar_despesas.py](tasks/registrar_despesas.py):

- Retorno `"OK"`: conta como processada e registra log de `SUCCESS`.
- Qualquer outro caso: conta como falha, grava o motivo no status e emite alerta `WARN` no Maestro, com o título `"Processo 1 - Falha ao registrar despesa"` e a mensagem `"Despesa <id> | <status>"`.
- Em ambos os casos o lote segue para a próxima despesa.

### Resultado do lote e finalização

`ResultadoLoteSchema` valida que `total` é igual a `processados + falhas`.

Em [finalizar_processo.py](tasks/finalizar_processo.py), a tarefa é finalizada no Maestro com:

- `PARTIALLY_COMPLETED` quando há ao menos uma falha de despesa, ou quando o e-mail não foi enviado.
- `SUCCESS` nos demais casos.

A regra de status está em [botcity_maestro.py](../../common/maestro/botcity_maestro.py), método `finalizar_tarefa_sucesso`. O corpo do e-mail é montado com a contagem do lote, por exemplo `"Processo 1 finalizado | 8 de 10 despesas registradas, 2 com falha. O relatório de despesas segue em anexo."`.

### Download do relatório

O arquivo é esperado com o nome fixo `expenses.xlsx`, na pasta `diretorio_download`, pelo tempo máximo de 60 segundos, contado depois dos cliques em "Expenses Report" e em "Download Expenses Report".

### Gravação do status

[relatorio_despesas_excel.py](files/relatorio_despesas_excel.py), `atualizar_despesas`:

- Lê a planilha de novo e confere se a coluna `Id` existe.
- Para cada despesa, localiza a linha pelo `Id` (com `strip` nos dois lados) e grava todas as colunas do modelo.
- Valores de data são gravados como `"%Y-%m-%d 00:00:00"`. Datetime, como `"%Y-%m-%d %H:%M:%S"`. `None`, como texto vazio.
- Grava o arquivo inteiro uma vez, no fim do lote.
- Se a gravação lançar `OSError`, a função é repetida até 5 tentativas, com 10 segundos entre elas, pelo tenacity. Os demais erros não são repetidos.

## Exceções e tratamento de erros

| Situação | Tratamento | Exceção ou mensagem |
|---|---|---|
| Campo de login, senha ou botão não fica clicável em 10 s, ou o link `home.html` não aparece | Relança. O processo para | `"Erro inesperado ao autenticar no iProcess | <erro>"` |
| Relatório não aparece em 60 s | `FileNotFoundError` embrulhado. O processo para | `"Erro inesperado ao baixar relatório de despesas | O arquivo '<caminho>' não foi baixado no tempo esperado."` |
| Planilha com linha inválida, coluna ausente ou `Id` repetido | `ler()` falha para a planilha inteira. O processo para antes de qualquer cadastro | `"Erro inesperado ao ler relatório de despesas | <erro>"`, ou `"Ids repetidos no relatório de despesas | <ids>"` dentro dela |
| Exceção ao registrar uma despesa | Status vira `"Erro inesperado | <mensagem>"`, o alerta é emitido e o lote segue | Alerta `"Processo 1 - Falha ao registrar despesa"` |
| Mensagem de sucesso ausente no site | Status vira `"Erro ao registrar despesa no IprocessWeb | <texto>"`, o alerta é emitido e o lote segue | Alerta, como acima |
| Falha ao gravar a planilha ao fim do lote | Repete até 5 vezes, se for `OSError`. Depois disso, emite alerta com quantas despesas foram registradas, e o processo para | Alerta `"Processo 1 - Falha ao gravar relatório de despesas"`. Mensagem `"Erro inesperado ao registrar despesas | ..."` |
| Coluna `Id` ausente ou `Id` não encontrado na planilha | `ValueError` em `atualizar_despesas`, sem repetição. Nenhuma linha é gravada. Segue o caminho da linha acima | `"Coluna 'Id' não encontrada no relatório"` ou `"Despesa com Id <id> não encontrada no relatório"` |
| Falha ao enviar o e-mail (anexo não encontrado ou falha SMTP) | Registra erro no log, emite alerta de erro e finaliza a tarefa como parcial. O processo não para | Log `"E-mail do relatório de despesas não enviado | <erro>"`. Alerta `"Processo 1 - Falha ao enviar e-mail do relatório"` |
| E-mail desabilitado | `enviar_email` registra aviso e retorna sem erro. A finalização trata o e-mail como enviado (ver [Pontos de atenção](#pontos-de-atenção)) | `"Envio de e-mail desabilitado. O e-mail '<assunto>' não será enviado."` |
| Falha ao limpar a pasta de logs | Registra aviso. O processo não falha | `"Não foi possível limpar a pasta de logs | <erro>"` |
| Erro não tratado em `executar_processo_1` | Registra no log, chama `finalizar_tarefa_erro` com a tag `processo: "1"` e o arquivo de log anexado, e relança | `"Erro crítico e inesperado ao executar o processo 1 | <erro>"` |

Os tempos de espera são: 10 s em cada `WebDriverWait`, 60 s para o download, 10 s entre as tentativas de gravação da planilha e 30 s de timeout do SMTP.

## Dados

### Planilha `expenses.xlsx`

As colunas são as aliases de `DespesaSchema`: `Id`, `Date`, `Requester`, `Category`, `Value`, `Description` e `Status`. A coluna `Status` é criada ou atualizada pelo processo.

### Arquivos de log

- Nome: `despesas_iprocess_web_<AAAA-MM-DD_HH-MM-SS>.log`, em `diretorio_logs`. O prefixo vem de `label_processo`.
- Ao fim de cada execução, são removidos os arquivos com mais de 7 dias da pasta de logs.

### Log de tabela no Maestro

Tabela `despesas_iprocess_web`, com as colunas do `LogSchema.para_valores`:

| Coluna | Conteúdo |
|---|---|
| `horario` | Data e hora do registro, `AAAA-MM-DD HH:MM:SS` |
| `nivel` | `INFO`, `SUCCESS`, `WARNING` ou `ERROR` |
| `mensagem` | Texto do log. Nas despesas, é a representação textual do `DespesaSchema` (`str(despesa)`) |
| `extra` | JSON com os dados vinculados ao log. Nas despesas, fica vazio (`{}`), porque o código não vincula dados com `logger.bind` |

Somente registros de nível `INFO` e acima são enviados ao Maestro.

### Pastas limpas

| Pasta | Quando | Como |
|---|---|---|
| `diretorio_download` | No início da execução | Remove todos os arquivos, de forma recursiva |
| `diretorio_saida` | No início da execução | Remove todos os arquivos, de forma recursiva |
| `diretorio_logs` | No fim, mesmo em caso de erro | Remove arquivos com mais de 7 dias, de forma recursiva |

## Configuração

### Parâmetros estáticos

Lidos de [processo_1.yaml.example](../../../resources/process_1/processo_1.yaml.example), pelo caminho calculado a partir do próprio arquivo `.py`, na raiz do repositório. Todos são obrigatórios pelo schema, pois não têm padrão.

| Chave | Tipo | Uso |
|---|---|---|
| `destinatarios_email` | `list[str]` | Destinatários do e-mail de encerramento |
| `diretorio_download` | `Path` | Pasta onde o navegador salva o relatório |
| `diretorio_saida` | `Path` | Pasta da planilha final |
| `diretorio_logs` | `Path` | Pasta dos arquivos de log |
| `label_processo` | `str` | Prefixo do arquivo de log e nome da tabela no Maestro |
| `nome_processo` | `str` | Lido, mas não usado nas mensagens de início e fim |
| `label_credenciais_iprocess_web` | `str` | Label da credencial no cofre do Maestro |

Exemplo do arquivo de referência:

```yaml
destinatarios_email:
  - email@exemplo.com.br
diretorio_download: C:\caminho\para\downloads
diretorio_saida: C:\caminho\para\saida
diretorio_logs: C:\caminho\para\logs
label_processo: despesas_iprocess_web
nome_processo: Registro de despesas no iProcess Web
label_credenciais_iprocess_web: iprocess_web
```

### Credenciais

| Credencial | Dentro do Maestro | Fora do Maestro |
|---|---|---|
| `iprocess_web` (login e senha) | Cofre do Maestro, label `label_credenciais_iprocess_web` | Variáveis `login_iprocess_web` e `senha_iprocess_web` |

Parâmetros compartilhados usados pelo processo, como `ambiente_prd`, `headless`, `enviar_email`, `smtp_servidor` e `smtp_porta`, estão no [README da raiz](../../../README.md#configuração-compartilhada).

## Como executar

O processo é executado pelo [bot.py](../../../bot.py), com o parâmetro `processo` igual a `"1"`. Não há comando local documentado. `[A confirmar]`

## Pontos de atenção

1. **Data obrigatória no código, opcional na especificação.** A especificação (seção 1.1 e o passo "Ler o relatório de despesas") diz que `Date` pode ficar vazia. O código rejeita texto vazio em `DespesaSchema.converter_data`, e a planilha inteira falha.
2. **Uma linha inválida interrompe o lote inteiro.** A leitura em `ler()` não trata erros por linha. Valor vazio, data em formato inesperado, coluna ausente ou `Id` repetido fazem o processo parar antes do primeiro registro.
3. **A planilha é gravada uma vez, ao fim do lote.** Se a execução for interrompida no meio do lote (por exemplo, encerrada pelo Maestro), nenhum status é gravado na planilha, mesmo com despesas já cadastradas no site. A especificação descreve a gravação a cada despesa.
4. **Categoria precisa coincidir com o texto do site.** `select_by_visible_text` exige texto exato. Uma diferença de grafia gera `"Erro inesperado | ..."` para a despesa.
5. **Textos, seletores e ambiente do site estão no código.** Os IDs (`Login`, `Senha`, `btnLogin`, `Id`, `Date`, `Requester`, `Category`, `Value`, `Description`, `btnRegister`), os textos de link e botão em inglês e a mensagem de sucesso em português são fixos. As URLs de produção e homologação também. Mudanças no site quebram o processo.
6. **Sucesso é identificado por substring.** A verificação usa `in` sobre o texto da página, não uma comparação exata.
7. **Pasta de download é limpa no início, não no fim.** A especificação (seção 1.4, item 3) diz que a pasta é esvaziada ao terminar. Se a execução falhar antes de mover a planilha, o `expenses.xlsx` permanece em `diretorio_download` até a próxima execução.
8. **E-mail desabilitado conta como enviado.** Quando `enviar_email` é falso, `enviar_email` retorna sem erro e `finalizar_processo` marca o e-mail como enviado. Com isso, a tarefa pode terminar como `SUCCESS` sem envio de e-mail.
9. **Corpo do e-mail é montado pelo código.** A especificação (seção 3.2) traz o texto fixo "Processo 1 finalizado com sucesso". O código informa a contagem de despesas registradas e as falhas.
10. **Falha de e-mail não para o processo.** A especificação (seção 5, ID 8.0) diz que a execução para. O código registra o erro, emite alerta e finaliza a tarefa como parcial.
11. **Log de despesa sem dados vinculados.** A especificação (seção 4) diz que o `extra` traz `id`, `solicitante` e `valor`. O código não vincula esses dados, e o `extra` fica vazio. Os dados aparecem apenas na mensagem.
12. **`nome_processo` não é usado** nas mensagens de início e fim, como informa a própria docstring. O assunto e o corpo do e-mail usam o texto fixo `Processo 1`.
13. **Não há testes automatizados** no repositório. Ver [Testes no README da raiz](../../../README.md#testes).

## Especificação de negócio

Documento: [registro-despesas-iprocess-web.md](../../../docs/especificacao/registro-despesas-iprocess-web.md). A mesma pasta traz a versão em `.docx`, o fluxo em BPMN (`.bpmn`) e os diagramas em `.svg` e `.png`.

As divergências entre a especificação e o código estão nos pontos 1, 3, 7, 9, 10 e 11 de [Pontos de atenção](#pontos-de-atenção). `[A confirmar]` qual dos dois deve prevalecer.
