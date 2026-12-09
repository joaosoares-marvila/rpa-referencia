# Arquitetura de referência RPA

Documento normativo para criar e manter robôs RPA em Python. Ele é **independente de qualquer processo de negócio**: nomes como `Registro`, `SistemaWeb` e `<p>` nos exemplos são genéricos e devem ser trocados pelos do seu processo.

## Sumário

1. [Introdução](#1-introdução)
2. [Princípios](#2-princípios)
3. [Mapa de camadas](#3-mapa-de-camadas)
4. [Módulos](#4-módulos)
   - [4.1 `bot.py`](#41-botpy)
   - [4.2 `processo.py`](#42-processopy) 
   - [4.3 `tasks`](#43-tasks) 
   - [4.4 `apps`](#44-apps) 
   - [4.5 `files`](#45-files) 
   - [4.6 `schemas`](#46-schemas) 
   - [4.7 `configs`](#47-configs) 
   - [4.8 `maestro`](#48-maestro) 
   - [4.9 `logs`](#49-logs) 
   - [4.10 `utils`](#410-utils)
   - [4.11 `resources`](#411-resources)
5. [Regras transversais](#5-regras-transversais)
6. [Pontos recorrentes em processos RPA](#6-pontos-recorrentes-em-processos-rpa)
7. [Como criar um processo novo](#7-como-criar-um-processo-novo)

---

## 1. Introdução

**Propósito.** Dizer, para cada módulo de um robô, o que ele deve e o que não deve fazer, onde implementá-lo, como e por quê. Quem ler este documento deve conseguir criar um processo novo sem consultar o código de outro robô.

**Leitores.** Desenvolvedores que criam ou mantêm robôs nesse padrão e agentes de IA que geram código nele. Por isso o texto é objetivo, com regras verificáveis, checklists e "não fazer".

**Natureza.** Normativa. Cada capítulo descreve o **Padrão** (como se deve fazer).

**Fora de escopo.** Regras de negócio de qualquer processo específico, testes automatizados (decisão registrada na [seção 5](#5-regras-transversais)) e a documentação de cada processo em si (ver o README do processo).

**Convenção dos exemplos.** `<p>` é o identificador do processo (pasta, `case` do `bot.py`, função `executar_<p>`). `Registro` é o item processado, `SistemaWeb` é o sistema externo e `RelatorioExcel` é a planilha de entrada/saída. Troque pelos nomes de negócio do seu processo.

**Como ler.** Leia as seções 2 e 3 uma vez. Depois consulte só o capítulo do módulo em que está trabalhando. Todos seguem o mesmo molde:

| Campo | Conteúdo |
|---|---|
| Propósito | Uma frase sobre por que o módulo existe |
| Responsabilidades | O que o módulo deve fazer |
| Não é responsabilidade | O que não pode estar nele, e onde isso fica |
| Onde fica | Caminho e nomenclatura (arquivo, classe, função) |
| Como implementar | Assinatura-tipo, trecho mínimo de código e regras de erro, log e retry |
| Por quê | A razão das decisões, para aplicar em casos novos |
| Checklist | Itens verificáveis para revisão. São obrigatórios |
| Recomendações | Boas práticas altamente indicadas, mas não obrigatórias. Não entram na revisão como exigência |

Os trechos de código seguem o próprio padrão: argumentos nomeados, `try/except` em tudo, seletores inline. Trechos marcados como **novo** mostram o padrão a adotar.

---

## 2. Princípios

1. **Dependência unidirecional.** O `bot.py` aciona o `processo.py`, que é a raiz de composição: instancia `apps` e `files` e os entrega por argumento às `tasks`. `apps`, `files`, `tasks`, `schemas`, `configs` e `utils` podem existir tanto no escopo do processo quanto em `common` (ver [seção 3](#3-mapa-de-camadas)). Código de um processo pode importar de `common`, e nunca o contrário: o `common` nunca importa de `processes`, e um processo nunca importa outro. Dentro do mesmo escopo, uma `task` nunca importa outra `task`; combinar tasks é papel do `processo.py`. *Por quê:* sem ciclos, o `common` é reutilizável e cada processo é removível sem efeito nos demais.
2. **Um módulo, um motivo para mudar.** `apps` fala com um sistema externo, `files` com um formato de arquivo, `tasks` executa uma etapa do processo (item, lote, preparação ou finalização) e aplica a regra de negócio, `processo.py` compõe e conduz o fluxo, `schemas` define a forma dos dados. *Por quê:* quando o site muda, só o `app` muda; quando a regra muda, só a `task` muda.
3. **Falha de item é isolada, falha crítica sobe.** O erro de um item vira status, log e alerta, e o lote segue. O erro fora de um item sobe até o `processo.py`, que o reporta ao Maestro como `FAILED` e relança. O `bot.py` reporta só as falhas ocorridas antes de o processo começar. *Por quê:* um item ruim não pode perder o trabalho dos demais, mas uma falha de sistema não pode ser mascarada.
4. **Schema no lugar de dicionário em tudo que transita.** Todo objeto que passa de uma função, método, classe ou módulo para outro é representado por um schema pydantic, e não por dicionário. Isso inclui YAML, parâmetros, planilha, credenciais e resultados de lote. A exceção é o dicionário que nasce e morre dentro de uma mesma função, sem ser passado a outra função, método ou módulo (por exemplo, o `model_dump` usado só para montar a linha de uma gravação). *Por quê:* o erro de dado aparece onde o dado entra ou muda de mão, com mensagem clara, e não no meio do fluxo; e quem lê uma assinatura sabe a forma do objeto sem abrir a função que o produziu.
5. **O Maestro é uma borda tolerante.** Fora do Maestro, as chamadas viram no-op ou leem variáveis de ambiente. Falha ao **reportar** (alerta, log de tabela, artefato, finalização) nunca derruba o processo, e isso inclui falha ao conectar nesses métodos. Falha ao **obter** parâmetro ou credencial sobe como erro, porque sem eles o robô não deve seguir. *Por quê:* o robô precisa rodar localmente, e um problema de telemetria não pode destruir uma execução que deu certo.
6. **Explícito antes de implícito.** Argumentos nomeados em toda chamada. `try/except` em toda função, método e laço (por iteração), com mensagem `contexto | erro`. Seletores inline. *Por quê:* o código lê-se sem consultar assinaturas, e todo erro chega com o contexto de onde ocorreu.
7. **Três origens de configuração, nunca misturadas.** Parâmetros de execução (Maestro ou variável de ambiente), parâmetros estáticos (YAML) e credenciais (cofre do Maestro). *Por quê:* cada origem muda por um motivo e por um responsável diferentes, e o segredo nunca vai para o repositório.
8. **Resiliência declarada.** Esperas dinâmicas e, quando indicado, `tenacity` para falhas transitórias. `time.sleep` só em desktop sem espera nativa. *Por quê:* a espera fixa ou esconde falha ou desperdiça tempo, e o retry explícito mostra onde o robô tolera instabilidade.
9. **Carregável sem ambiente.** Importar qualquer módulo do robô funciona sem variável de ambiente, YAML, credencial ou Maestro configurados. Toda dependência entra por argumento, e a leitura de configuração acontece somente dentro de `configs` e do `processo.py`, quando o fluxo a pede. A única exceção é o `bot.py`, que lê o `.env` e o parâmetro `processo` (ver [4.1](#41-botpy)). *Critério:* `python -c "import src.processes.<p>"` deve concluir sem erro num ambiente vazio. *Por quê:* isso permite validar sintaxe, imports e schemas no CI e na revisão, sem depender da máquina do operador.
10. **Um processo por execução.** Cada execução do robô roda **um único processo**: o `bot.py` escolhe qual, e só o `processo.py` escolhido é acionado. Nenhum processo dispara outro. *Por quê:* o `common` pode ser compartilhado sem conflito entre processos na mesma execução, e o log, o driver e a finalização no Maestro pertencem a uma única tarefa.
---

## 3. Mapa de camadas

```text
rpa-exemplo/
├── bot.py                            ENTRADA · escolhe o processo (match/case)
├── .env.example                      modelo de variáveis (fallback sem Maestro)
│
├── resources/                        CONFIG ESTÁTICA · YAML sem segredo
│   ├── common/compartilhado.yaml
│   └── <p>/<p>.yaml
│
└── src/
    ├── common/                       REUTILIZÁVEL · vale para qualquer processo
    │   ├── maestro/                  única porta para o BotCity Maestro
    │   ├── configs/                  config compartilhada e logs (configurar_log.py)
    │   ├── schemas/                  modelos pydantic compartilhados
    │   ├── utils/                    funções genéricas (e-mail, driver, arquivos)
    │   ├── apps/                     sistema externo usado por mais de um processo
    │   ├── files/                    formato de arquivo usado por mais de um processo
    │   └── tasks/                    regra de negócio usada por mais de um processo
    │
    └── processes/
        └── <p>/                      ESPECÍFICO · só este processo
            ├── processo.py           raiz de composição · dono do fluxo · executar_<p>()
            ├── configs/              config do processo
            ├── schemas/              modelos do processo
            ├── utils/                (opcional)
            ├── apps/                 sistema externo usado só por este processo
            ├── files/                arquivo usado só por este processo
            └── tasks/                regra de negócio usada só por este processo
```

**Escopo de módulos:** `maestro` e `logs` **sempre** ficam em `src/common/`: o `maestro` é a única porta de entrada para o BotCity Maestro, e o `logs` é configurado uma única vez por execução, pelo `processo.py`, para o processo daquela execução. Os demais módulos (`configs`, `schemas`, `utils`, assim como `apps`, `tasks` e `files`) podem estar em `common` ou em `process`: 

- Em `src/common/` quando o código é **reutilizável por múltiplos processos**.
- Em `src/processes/<p>/` quando o código é **utilizado por apenas um único processo**.

Quando um módulo em `src/processes/<p>/` passa a ser necessário por um segundo processo, deve ser **migrado para `src/common/`**, e cada processo que o utiliza deve importá-lo de lá. Processos que não o utilizam não são afetados.

### Fronteira entre `processo.py` e `tasks`

`processo.py` e `tasks` contêm regra de negócio. O que os separa é **quem toca nas dependências**:

- **`processo.py`** é o único módulo que instancia `apps` e `files` e que lê `configs` (parâmetros e credenciais). O `bot.py` é a única exceção à leitura de configuração: lê apenas o `.env` e o parâmetro `processo` (ver [4.1](#41-botpy)). Ele decide o fluxo das tasks, incluindo as que processam itens, as que processam o lote e as de preparação ou finalização (ver [4.2](#42-processopy)). Ele também conduz o ciclo de vida: log, driver, artefato, finalização e limpeza.

- **`tasks`** são funções que **recebem apps, files e valores de config por argumento**. Cada task executa uma etapa do processo: processar um item, processar um lote, ou uma etapa de preparação ou pós-processamento dos itens (como a finalização no Maestro e o e-mail). Não instanciam dependências nem leem configuração.

*Por quê:* uma task que recebe tudo por argumento não está presa a um processo específico: pode ser combinada com outras, na ordem que o `processo.py` decidir, e quem lê o `processo.py` vê, num só lugar, tudo de que o processo depende.

---

## 4. Módulos

### 4.1 `bot.py`

**Propósito.** Ponto de entrada. A única decisão dele é qual processo executar.

**Responsabilidades**
- Carregar as variáveis do `.env` chamando `load_dotenv()` dentro de `main()`, antes de qualquer leitura de parâmetro ou credencial, e não no import do módulo.
- Ler o parâmetro `processo` pelo `BotcityMaestro` (com fallback para variáveis de ambiente quando não conectado).
- Fazer `match` e importar o processo **só depois** da escolha, dentro do `try`.
- Reportar ao Maestro as falhas ocorridas antes de o processo começar (parâmetro ausente, processo não mapeado, falha ao importar o processo).
- Relançar o erro.

**Não é responsabilidade**
- Regra de negócio.
- Log do processo, driver, leitura de config do processo (tudo isso é do `processo.py`).

**Onde fica.** `bot.py` na raiz. Um `case` por processo, com o valor do parâmetro `processo`.

**Como implementar**

```python
from dotenv import load_dotenv

from src.common.maestro import BotcityMaestro


def main():
    load_dotenv()

    processo = None
    try:
        processo = BotcityMaestro.ler_parametro(nome="processo")

        match processo:
            case "<p>":
                from src.processes.<p> import executar_<p> as executar

            case _:
                raise Exception(f"Processo {processo} não mapeado")
    except Exception as error:
        erro = Exception(f"Erro inesperado ao executar o RPA | {error}")
        BotcityMaestro.finalizar_tarefa_erro(erro=erro, tags={"processo": str(processo)})
        raise erro from error

    executar()
```

**Por quê.** O import dentro do `try` faz com que uma falha ao importar o processo (módulo ausente, erro de sintaxe) também chegue ao Maestro. Se o import ficasse no topo do arquivo, o robô morreria antes de existir um `try`. O `load_dotenv()` roda antes da leitura do parâmetro porque o fallback de `ler_parametro` fora do Maestro lê variáveis de ambiente, que só existem depois do `.env` ser carregado.

**Checklist**
- [ ] `load_dotenv()` é chamado dentro de `main()`, antes da primeira leitura de parâmetro, e não no import do módulo.
- [ ] O import do processo está dentro do `case`, não no topo do arquivo.
- [ ] Há um `case _` que levanta erro para processo não mapeado.
- [ ] O `except` chama `finalizar_tarefa_erro` para falhas antes do início do processo, e relança.
- [ ] A chamada `executar()` fica fora do `try`, para que o `bot.py` não reporte de novo uma falha que o `processo.py` já reportou.
- [ ] Não há lógica de negócio no arquivo.

**Recomendações**
- Nenhuma recomendação específica neste módulo além das regras acima.

### 4.2 `processo.py`

**Propósito.** Raiz de composição e dono do fluxo de um processo.

**Responsabilidades**
- Configurar o log (`configurar_log`) e guardar o caminho do arquivo de log.
- Ler `configs` (parâmetros e credenciais).
- Instanciar `apps` e `files`.
- Decidir o fluxo: quantas tasks existem, em que ordem rodam e se cada uma atua sobre um item ou sobre o lote. Pode haver laço de itens com N tasks por item, task de lote, uma mistura das duas, e tasks de preparação ou finalização fora do laço, que não manipulam itens.
- Enviar o artefato, **quando o processo o usa** (é opcional).
- Reportar a conclusão: a finalização de sucesso é chamada no final do `try` do `processo.py`, diretamente ou por uma task de finalização (ver [4.3](#43-tasks)). A finalização de erro, `finalizar_tarefa_erro`, fica sempre no `except`.
- Liberar recursos no `finally` (driver, pastas temporárias, retenção de logs).

**Não é responsabilidade**
- Seletor, leitura de célula, validação de campo (isso é de `apps`, `files` e `schemas`).
- Conhecer detalhes de tela ou de formato de arquivo.

**Onde fica.** `src/processes/<p>/processo.py`, com a função pública `executar_<p>() -> None`, exportada pelo `__init__.py` do pacote.

**Como implementar**

O ciclo de vida segue, em geral, a ordem: configuração, log, limpeza, driver, fluxo, artefato, e-mail, finalização. Essa ordem é a esperada, mas é flexível: o processo pode incluir ou remover etapas conforme a sua necessidade, desde que as regras de erro e de finalização continuem valendo. O trecho abaixo é um exemplo genérico dessa estrutura, sem regra de negócio. A configuração é lida pelas funções públicas `carregar_parametros_credenciais_<escopo>()` (ver [4.7](#47-configs)).

```python
def executar_processo() -> None:
    caminho_log = None
    try:
        # carregamento de configs: execução compartilhada, estáticos do processo e credenciais
        PARAMETROS_EXECUCAO, _, CREDENCIAIS_COMPARTILHADAS = (  # noqa: N806
            carregar_parametros_credenciais_compartilhados()
        )
        PARAMETROS_ESTATICOS, CREDENCIAIS = carregar_parametros_credenciais_processo()  # noqa: N806

        caminho_log = configurar_log(
            diretorio_logs=PARAMETROS_ESTATICOS.diretorio_logs,
            label_processo=PARAMETROS_ESTATICOS.label_processo,
        )

        # limpeza de pastas e instanciação do driver
        logger.info("Iniciando processo")
        limpar_pasta(caminho_pasta=PARAMETROS_ESTATICOS.diretorio_download, recursivo=True)
        limpar_pasta(caminho_pasta=PARAMETROS_ESTATICOS.diretorio_saida, recursivo=True)
        driver = obter_driver(
            headless=PARAMETROS_EXECUCAO.headless,
            diretorio_download=PARAMETROS_ESTATICOS.diretorio_download,
        )

        # acionamento do sistema web
        sistema_web = SistemaWeb(driver=driver, login=CREDENCIAIS.sistema_web.login, senha=CREDENCIAIS.sistema_web.senha)
        caminho_arquivo_entrada = sistema_web.baixar_relatorio(diretorio_download=PARAMETROS_ESTATICOS.diretorio_download)

        # acionamento da task: ela faz o laço sobre os registros
        relatorio_excel = RelatorioExcel(caminho_arquivo=caminho_arquivo_entrada)
        registros = relatorio_excel.ler()
        resultado = processar_registros(
            sistema_web=sistema_web,
            registros=registros,
            relatorio_excel=relatorio_excel,
            nome_processo="<p>",
        )

        caminho_arquivo_entrada = mover_arquivo(
            caminho_original=caminho_arquivo_entrada,
            pasta_destino=PARAMETROS_ESTATICOS.diretorio_saida,
        )
        BotcityMaestro.enviar_artefato(caminho_arquivo=caminho_arquivo_entrada)

        corpo_email = f"Processo finalizado | {resultado.processados} de {resultado.total} itens processados"
        if resultado.falhas > 0:
            corpo_email += f", {resultado.falhas} com falha"
        corpo_email += "."

        enviar_email(
            servidor=PARAMETROS_EXECUCAO.smtp_servidor,
            porta=PARAMETROS_EXECUCAO.smtp_porta,
            remetente=CREDENCIAIS_COMPARTILHADAS.smtp.login,
            senha=CREDENCIAIS_COMPARTILHADAS.smtp.senha,
            destinatarios=PARAMETROS_ESTATICOS.destinatarios_email,
            assunto="Processo - Resumo",
            corpo=corpo_email,
            anexos=[caminho_arquivo_entrada],
            habilitado=PARAMETROS_EXECUCAO.enviar_email,
        )

        if resultado.falhas > 0:
            logger.warning(f"Processo finalizado com falhas | {resultado.falhas} de {resultado.total} itens")
        else:
            logger.info("Processo finalizado com sucesso")
        BotcityMaestro.finalizar_tarefa_sucesso(
            mensagem=f"Processo finalizado | {resultado.processados} de {resultado.total} itens processados",
            resultado=resultado,
        )

    except Exception as error:
        erro_critico = Exception(f"Erro crítico e inesperado ao executar o processo | {error}")
        logger.error(str(erro_critico))
        BotcityMaestro.finalizar_tarefa_erro(
            erro=erro_critico,
            tags={"processo": "<p>"},
            caminho_log=caminho_log,
        )
        raise erro_critico from error

    finally:
        with suppress(Exception):
            driver.quit()
        try:
            limpar_pasta(caminho_pasta=PARAMETROS_ESTATICOS.diretorio_logs, dias_retencao=7, recursivo=True)
        except Exception as error:
            logger.warning(f"Não foi possível limpar a pasta de logs | {error}")
```

A etapa de e-mail e finalização do exemplo acima pode ser substituída por uma task de finalização, como `finalizar_processo` (ver [4.3](#43-tasks)). Nesse caso, o `processo.py` chama a task no lugar das linhas de e-mail e de `finalizar_tarefa_sucesso`, e o `finalizar_tarefa_erro` continua no `except`.

O fluxo é decisão do processo. As três formas abaixo são válidas:

```python
# 1) uma task processa o lote inteiro
resultado = processar_registros(
    sistema_web=sistema_web,
    registros=registros,
    relatorio_excel=relatorio_excel,
    nome_processo=nome_processo,
)

# 2) o processo itera e aciona N tasks por item; um único try/except por iteração cobre todas elas
processados = 0
falhas = 0
for registro in registros:
    try:
        validar_registro(registro=registro)
        registro.status = processar_registro_item(sistema_web=sistema_web, registro=registro)
        if registro.status != "OK":
            raise RegraNegocioError(registro.status)
        processados += 1
        logger.success(f"Registro {registro.id} | {registro.status}")

    except RegraNegocioError as error:
        falhas += 1
        registro.status = str(error)
        logger.warning(f"Registro {registro.id} | {registro.status}")
        BotcityMaestro.alertar(
            titulo="Processo - Falha ao processar registro",
            mensagem=f"Registro {registro.id} | {registro.status}",
            tipo=AlertType.WARN,
        )

    except Exception as error:
        falhas += 1
        registro.status = f"Erro inesperado | {error}"
        logger.error(f"Registro {registro.id} | {registro.status}")
        BotcityMaestro.alertar(
            titulo="Processo - Falha ao processar registro",
            mensagem=f"Registro {registro.id} | {registro.status}",
            tipo=AlertType.ERROR,
        )

relatorio_excel.atualizar_registros(registros=registros)
resultado = ResultadoLoteSchema(total=len(registros), processados=processados, falhas=falhas)

# 3) mistura: uma task prepara o lote, o laço processa, outra task consolida
```

**Laço no `processo.py` (forma 2).** O `processo.py` assume as obrigações que a task de lote teria:

- isola a falha do `app` em um `try` por iteração;
- registra status, log e alerta por item;
- grava o relatório uma única vez, depois do laço;
- conta os resultados e monta o `ResultadoLoteSchema`. Sem ele, o Maestro nunca recebe `PARTIALLY_COMPLETED`.

Sem laço (processo de item único), a falha do item é crítica e a regra está na task de item único (ver [4.3](#43-tasks)).

**Por quê.** Concentrar a composição aqui deixa visível tudo de que o processo depende (sistemas, arquivos, config) e permite que `tasks` sejam combinadas de formas diferentes em cada processo. O `finalizar_tarefa_erro` com o log anexado dá ao operador a evidência no Maestro.
**Checklist**
- [ ] É o único lugar que instancia `apps` e `files` e que lê `configs`.
- [ ] `configurar_log` é chamado uma vez, antes de qualquer log do processo.
- [ ] Erro crítico é logado, reportado com `finalizar_tarefa_erro` (com `caminho_log`) e relançado.
- [ ] O `finally` encerra o driver e limpa pastas temporárias, e cada limpeza tem seu próprio `try/except`.
- [ ] E-mail, finalização e artefato só existem se o processo os usa; o ciclo de vida não depende deles.
- [ ] Se o laço de itens fica aqui, o `try/except` é por iteração e o laço assume as obrigações do lote (log, alerta com `tipo=`, contagem, `ResultadoLoteSchema` e uma única gravação do relatório depois do laço).
- [ ] Processo de item único: status diferente de `"OK"` vira exceção (tarefa `FAILED`), e a finalização de sucesso não leva `resultado`.
- [ ] Mensagem e log refletem falhas parciais, não só "sucesso".

**Recomendações**
- Declarar `driver = None` antes do `try`, para que o `finally` não dependa do `suppress` para tratar uma variável não definida. Altamente recomendado, não obrigatório.

### 4.3 `tasks`

**Propósito.** Executar **uma etapa do processo** (processar um item, um lote, preparar ou finalizar), aplicando a regra de negócio dessa etapa. Por receber tudo por argumento, a task não é presa a um fluxo: fica em `src/common/tasks/` quando mais de um processo a usa, e em `src/processes/<p>/tasks/` quando só um a usa.

**Responsabilidades**
- Receber `apps`, `files` e valores de configuração **por argumento**.
- Aplicar a regra de negócio da etapa, o que inclui:
  - validar as informações do item ou do lote (campos obrigatórios, formatos, consistência entre campos, duplicidades);
  - decidir se o item é elegível ou deve ser ignorado;
  - calcular ou transformar valores exigidos pela regra;
  - decidir o status de cada item e distinguir falha de negócio de falha de sistema;
  - contar o resultado (total, processados, falhas);
  - registrar o resultado (status, log, alerta) conforme a necessidade do processo.
- Em item: processar um registro e devolver o status. A task não isola o erro (ver a tabela em *Como implementar*).
- Em lote: `try/except` **dentro do laço**, cobrindo o corpo inteiro de cada iteração. O erro de um item é registrado da forma que fizer sentido para o processo (só no status; no status e no log; no status, no log e em alerta; ou outra), e **nunca impede o processamento do item seguinte**. Devolver um `ResultadoLoteSchema`. Gravar o relatório no fim da task, com `atualizar_registros`, **não é obrigatório**: depende do processo, e quando existe ocorre uma única vez, depois do laço.
- Em etapa auxiliar (preparação ou finalização): executar uma etapa do processo que **não processa os itens um a um**. A *preparação* roda antes do processamento e deixa os dados prontos para ele, sem decidir o resultado de nenhum item. A *finalização* roda depois e consolida o que já foi decidido: comunica o resultado e encerra o processo. Em ambas, a task não decide o status de itens. Exemplos em *Como implementar*.

**Não é responsabilidade**
- Instanciar `apps` ou `files`.
- Ler config ou credencial. Se a task precisa de um valor novo de config, ele chega por argumento, vindo do `processo.py`. Nunca por import de `configs`.
- Conhecer seletor, tela ou formato de arquivo.
- Escolher o fluxo do processo (ordem das tasks, laço de itens).
- Importar ou chamar outra task, nem de `common` (ver *Estrutura da task*).

**Onde fica.** `src/processes/<p>/tasks/<verbo_substantivo>.py`, ou `src/common/tasks/<verbo_substantivo>.py` quando a task é compartilhada por mais de um processo. O nome do arquivo é o nome da função pública: `processar_registros.py` contém `processar_registros`, e `finalizar_processo.py` contém `finalizar_processo`. Exportada no `__init__.py` da pasta.

**Como implementar**

**Estrutura da task.**
- **Uma única função pública por módulo**, com o mesmo nome do módulo. É o ponto de entrada que o `processo.py` chama.
- **N funções privadas auxiliares** (prefixo `_`) são permitidas, desde que pertençam ao escopo da task e sejam necessárias à função pública.
- **Só a função pública chama as auxiliares.** Uma auxiliar nunca chama outra auxiliar. Se duas auxiliares compartilham um trecho, a função pública chama as duas, ou o trecho vira uma terceira auxiliar também chamada pela pública.
- **Uma task nunca importa outra task**, mesmo que a outra seja de `common` e a atual seja de um processo. Quando o fluxo exige duas ou mais tasks, a orquestração é feita no `processo.py`.

```python
def processar_registros(sistema_web: SistemaWeb, registros: list[RegistroSchema]) -> ResultadoLoteSchema:
    # pública: chama cada auxiliar diretamente
    _validar_registros(registros=registros)
    _enviar_registros(sistema_web=sistema_web, registros=registros)
    return _contar_resultado(registros=registros)


def _validar_registros(registros: list[RegistroSchema]) -> None: ...  # não chama outra auxiliar


def _enviar_registros(sistema_web: SistemaWeb, registros: list[RegistroSchema]) -> None: ...


def _contar_resultado(registros: list[RegistroSchema]) -> ResultadoLoteSchema: ...
```

*Task auxiliar de preparação ou finalização.* Em vez de processar itens, ela cuida do que vem antes ou depois deles. Exemplos:

- **Preparação:** validar a estrutura do relatório baixado antes do laço; remover duplicidades ou itens fora do escopo da execução; ordenar ou agrupar os registros; montar a lista de itens a processar a partir de mais de uma fonte.
- **Finalização** (opcional, chamada no final do `try` do `processo.py`): enviar o e-mail com o resumo do lote e reportar a finalização ao Maestro (`finalizar_tarefa_sucesso`). Recebe por argumento o `ResultadoLoteSchema`, o caminho do relatório, os dados do SMTP, os destinatários e a flag de habilitação. A finalização com erro não é task: fica no `processo.py`.

**Quem isola o erro.**

| Caso | Quem isola | Onde o erro sobe |
|---|---|---|
| Task de lote (laço dentro da task) | a própria task, em `try` por iteração | `except` da task |
| Laço no `processo.py` com task de item | o `processo.py`, em `try` por iteração | `except` do `processo.py` |
| Task de item único, sem laço | ninguém: a falha é crítica | `except` do `processo.py` |

*Task de lote.* O isolamento do erro de item fica dentro da task. A gravação do relatório é feita uma única vez, depois do laço, dentro do `try` da task.

```python
def processar_registros(
    sistema_web: SistemaWeb,
    registros: list[RegistroSchema],
    relatorio_excel: RelatorioExcel,
    nome_processo: str,
) -> ResultadoLoteSchema:
    try:
        processados = 0
        falhas = 0

        for registro in registros:
            try:
                registro.status = sistema_web.processar_registro(registro=registro)
                if registro.status != "OK":
                    raise RegraNegocioError(registro.status)
                processados += 1
                logger.success(f"Registro {registro.id} | {registro.status}")

            except RegraNegocioError as error:
                registro.status = str(error)
                falhas += 1
                logger.warning(f"Registro {registro.id} | {registro.status}")
                BotcityMaestro.alertar(
                    titulo=f"{nome_processo} - Falha ao processar registro",
                    mensagem=f"Registro {registro.id} | {registro.status}",
                    tipo=AlertType.WARN,
                )

            except Exception as error:
                registro.status = f"Erro inesperado | {error}"
                falhas += 1
                logger.error(f"Registro {registro.id} | {registro.status}")
                BotcityMaestro.alertar(
                    titulo=f"{nome_processo} - Falha ao processar registro",
                    mensagem=f"Registro {registro.id} | {registro.status}",
                    tipo=AlertType.ERROR,
                )

        relatorio_excel.atualizar_registros(registros=registros)

        return ResultadoLoteSchema(total=len(registros), processados=processados, falhas=falhas)

    except Exception as error:
        raise Exception(f"Erro inesperado ao processar registros | {error}") from error
```

*Task de item único* (**novo**). Não devolve `ResultadoLoteSchema` e **não isola o erro**: levanta a exceção para o `processo.py`. Sem laço, nada a isola, e a falha é crítica (ver [4.2](#42-processopy)).

```python
def processar_registro_item(sistema_web: SistemaWeb, registro: RegistroSchema) -> str:
    try:
        return sistema_web.processar_registro(registro=registro)
    except Exception as error:
        raise Exception(f"Erro inesperado ao processar o registro {registro.id} | {error}") from error
```

*Alertas.* `AlertType.WARN` para falha de negócio (item rejeitado pelo sistema) e `AlertType.ERROR` para falha de sistema (exceção inesperada). O tipo é passado explicitamente em `BotcityMaestro.alertar(..., tipo=...)`; sem ele, tudo vira `WARN`. A exceção mapeada `RegraNegocioError`, levantada pelo `app` quando o sistema recusa o item, gera `WARN`; qualquer outra exceção gera `ERROR`.

*Isolamento do item.* O `try` do laço cobre **tudo o que pode lançar erro** na iteração: a chamada ao `app` e o que mais o item exigir. Log e alerta não precisam de `try` próprio porque `loguru` e `BotcityMaestro` são tolerantes por contrato (ver [4.8](#48-maestro) e [4.9](#49-logs)). A gravação do relatório não faz parte do laço: ocorre uma vez, depois dele, e sua falha sobe ao `except` da task.

**Por quê.** Uma task que só recebe argumentos é reutilizável: a mesma `processar_registro_item` pode ser chamada pelo laço do `processo.py` ou usada sozinha em um processo de item único. Quem isola o erro depende de quem faz o laço, como mostra a tabela.

**Checklist**
- [ ] Nenhum `apps`, `files` ou `configs` é instanciado ou importado como valor pronto dentro da task.
- [ ] Todo valor de configuração que a task usa é argumento da função.
- [ ] A task tem uma única função pública, com o mesmo nome do módulo; as demais funções são privadas (`_`).
- [ ] Só a função pública chama as auxiliares: nenhuma auxiliar chama outra auxiliar.
- [ ] A task não importa nenhuma outra task, de `common` ou do processo; a orquestração está no `processo.py`.
- [ ] Em lote, o `try/except` está dentro do laço, cobre o corpo inteiro da iteração, e o erro de um item é registrado da forma definida pelo processo, sem impedir o item seguinte.
- [ ] Em lote, se há gravação do relatório (`atualizar_registros`), ela fica dentro do `try` da task, fora do laço, e ocorre uma vez. A gravação não é obrigatória.
- [ ] O alerta passa `tipo=` explicitamente (`WARN` negócio, `ERROR` sistema).
- [ ] Task de item único levanta o erro em vez de engoli-lo.
- [ ] Task de lote devolve `ResultadoLoteSchema` com `total == processados + falhas`.
- [ ] Alerta usa `WARN` para negócio e `ERROR` para sistema.
- [ ] Task de finalização recebe por argumento o `ResultadoLoteSchema` e os dados de SMTP, e não lê config.

**Recomendações**
- Nenhuma recomendação específica neste módulo além das regras acima.

### 4.4 `apps`

**Propósito.** Encapsular **um sistema externo** (site, aplicação desktop ou API) atrás de métodos com nome de negócio.

**Responsabilidades**
- Uma classe por sistema (`SistemaWeb`), recebendo `driver` (ou cliente) e credenciais no `__init__`.
- Métodos com nome de negócio (`processar_registro`, `baixar_relatorio`).
- Seletores **inline** na manipulação do elemento. Se o elemento é reutilizado, vira um método privado dedicado.
- Esperas dinâmicas (`WebDriverWait` com `timeout`).
- Devolver valor de negócio (status, caminho), nunca elementos do Selenium. Para falha de negócio mapeada, o método pode levantar `RegraNegocioError` (`src/common/utils/exceptions.py`) em vez de devolver o status.

**Não é responsabilidade**
- Regra de negócio, contagem de lote, alerta no Maestro.
- Ler ou gravar planilha.
- Decidir o que fazer com a falha (isso é da `task`).

**Onde fica.** `src/processes/<p>/apps/<sistema>.py`, uma classe por arquivo. Métodos públicos com nome de negócio; auxiliares com prefixo `_` ou `__`.

**Como implementar**

*Método de negócio, seletor inline.*

```python
def processar_registro(self, registro: RegistroSchema) -> str:
    try:
        WebDriverWait(driver=self.__driver, timeout=10).until(
            EC.element_to_be_clickable(mark=(By.XPATH, "//a[contains(text(), 'Novo Registro')]"))
        ).click()

        campo_id = WebDriverWait(driver=self.__driver, timeout=10).until(EC.element_to_be_clickable(mark=(By.ID, "Id")))
        campo_id.send_keys(registro.id)
        # ... demais campos, cada um com o seletor inline

        resultado_registro = (
            WebDriverWait(driver=self.__driver, timeout=10)
            .until(EC.presence_of_element_located(locator=(By.XPATH, "//div[@class='content']//div")))
            .text
        )
        return "OK" if "Registro salvo com sucesso!" in resultado_registro else resultado_registro

    except Exception as error:
        raise Exception(f"Erro inesperado ao processar registro no Sistema Web | {registro} | {error}") from error
```

*Retry com `tenacity`* (**recomendado**, não obrigatório). O `@retry` fica em um método privado que faz **uma** interação e relança `TimeoutException` sem embrulhar. Se o método embrulhasse tudo em `Exception`, `retry_if_exception_type` nunca casaria.

```python
@retry(
    stop=stop_after_attempt(max_attempt_number=3),
    wait=wait_fixed(wait=2),
    retry=retry_if_exception_type(exception_types=TimeoutException),
    reraise=True,
)
def __abrir_formulario_registro(self) -> None:
    try:
        WebDriverWait(driver=self.__driver, timeout=10).until(
            EC.element_to_be_clickable(mark=(By.XPATH, "//a[contains(text(), 'Novo Registro')]"))
        ).click()

    except TimeoutException:
        raise

    except Exception as error:
        raise Exception(f"Erro inesperado ao abrir o formulário de registro | {error}") from error
```

**Idempotência.** Só tente de novo uma interação que possa ser repetida sem efeito duplo. Repetir "clicar em Salvar" pode gravar o registro duas vezes; repetir "abrir o formulário" é seguro. Se a interação deixa a tela suja, o retry precisa recarregar o estado (por exemplo, a página do formulário) antes de tentar de novo.

**Desktop e outros sistemas.** As regras valem para qualquer sistema externo. Em automação desktop, `time.sleep` é aceito **somente** quando o sistema não tem espera nativa; mesmo assim, o motivo vai em um comentário e o tempo vem de uma constante nomeada. Para API, o retry e o mapeamento de erro valem igual, e o "seletor" é o endpoint.

**Por quê.** Quando o sistema externo muda, só o `app` muda. Devolver valor de negócio mantém Selenium (ou outra biblioteca) preso a este módulo. O seletor inline deixa o código legível sem ir a outro arquivo. Um helper de espera esconde a condição de espera, por isso não existe helper.

**Checklist**
- [ ] A classe recebe `driver` e credenciais por argumento e não lê config.
- [ ] Nenhum método público devolve `WebElement`.
- [ ] O seletor está na linha que manipula o elemento, ou em método privado dedicado se for reutilizado.
- [ ] Toda espera é dinâmica e tem `timeout`.
- [ ] Se houver `@retry`, ele fica só em interação idempotente, com `reraise=True`, e o método relança `TimeoutException` sem embrulhar.
- [ ] `time.sleep` só em desktop sem espera nativa, com comentário.
- [ ] Não há chamada a `BotcityMaestro` nem contagem de lote.

**Recomendações**
- Usar retry com `tenacity` (`@retry`) nas interações sujeitas a falha transitória que podem ser repetidas sem efeito duplo (ver Idempotência acima). Altamente recomendado, não obrigatório.

### 4.5 `files`

**Propósito.** Ler e gravar **um formato de arquivo**, convertendo linhas em schemas e o inverso.

**Responsabilidades**
- Uma classe por arquivo lógico (`RelatorioExcel`), recebendo o caminho no `__init__`.
- `ler()` devolve `list[Schema]` e valida ids repetidos. A validação explícita das colunas obrigatórias é recomendada.
- Método de gravação com nome fiel ao efeito: `atualizar_registros(registros)` regrava o arquivo uma única vez com a lista inteira de registros. Não há gravação por item. `atualizar_status` só pode existir se grava só o status.
- pandas é a prioridade para Excel.

**Não é responsabilidade**
- Acessar sistemas externos.
- Decidir o status de negócio.
- Mover, enviar ou apagar o arquivo (isso é do `processo.py`, com `utils`).

**Onde fica.** `src/processes/<p>/files/<arquivo_logico>.py`, uma classe por arquivo.

**Como implementar**

```python
class RelatorioExcel:
    def __init__(self, caminho_arquivo: Path | str) -> None:
        self.__caminho_arquivo = Path(caminho_arquivo)

    def ler(self) -> list[RegistroSchema]:
        try:
            tabela = pd.read_excel(io=self.__caminho_arquivo, dtype=str, keep_default_na=False)

            ids = tabela["Id"].str.strip()
            ids_repetidos = sorted(ids[ids.duplicated()].unique())
            if ids_repetidos:
                raise ValueError(f"Ids repetidos no relatório de registros | {', '.join(ids_repetidos)}")

            return [RegistroSchema(**linha) for linha in tabela.to_dict(orient="records")]

        except Exception as error:
            raise Exception(f"Erro inesperado ao ler relatório de registros | {error}") from error

*Gravação.* A planilha é lida e gravada uma única vez, com a lista inteira:

```python
def atualizar_registros(self, registros: list[RegistroSchema]) -> None:
    try:
        tabela = pd.read_excel(io=self.__caminho_arquivo, dtype=str, keep_default_na=False)

        for registro in registros:
            linhas = tabela["Id"].str.strip() == registro.id.strip()
            if not linhas.any():
                raise ValueError(f"Registro com Id {registro.id} não encontrado no relatório")

            for coluna, valor in registro.model_dump(by_alias=True).items():
                tabela.loc[linhas, coluna] = "" if valor is None else str(valor)

        tabela.to_excel(excel_writer=self.__caminho_arquivo, index=False)

    except Exception as error:
        raise Exception(f"Erro inesperado ao atualizar registros no relatório de registros | {error}") from error
```

**Por quê.** Isolar o formato do arquivo permite trocar Excel por CSV sem tocar na regra de negócio. Validar a estrutura em `ler()` faz o erro (coluna faltando, id duplicado) aparecer na leitura, antes de o robô agir no sistema externo. O nome do método de gravação deve dizer o que realmente é regravado, para o leitor não presumir um efeito menor.

**Checklist**
- [ ] A classe recebe só o caminho e não abre sistemas externos.
- [ ] `ler()` devolve schemas e valida ids repetidos.
- [ ] O método de gravação diz o que é gravado: a lista inteira (`atualizar_registros`).
- [ ] Nenhuma decisão de status de negócio, nenhum `BotcityMaestro`.

**Recomendações**
- Ao **alterar um arquivo existente**, gravar em um arquivo temporário e substituir o original com `os.replace`, para que uma falha no meio da gravação não corrompa a planilha. Altamente recomendado, não obrigatório. Não é necessário quando o robô gera um arquivo novo.
- Repetir a gravação com `tenacity` (`@retry` em `OSError`) quando o arquivo pode estar bloqueado por outro programa, como uma planilha aberta no Excel. Altamente recomendado, não obrigatório.

### 4.6 `schemas`

**Propósito.** Definir a forma e a validação de todo objeto que transita entre funções, métodos e módulos, substituindo dicionários (princípio 4 da seção 2).

**Responsabilidades**
- Modelos pydantic, **um schema por tipo**: item, parâmetros estáticos, parâmetros de execução, credenciais, resultado de lote.
- `alias` para mapear colunas externas ao nome em português do campo.
- `field_validator` para normalizar e validar (datas em vários formatos, texto vazio vira `None`, obrigatório não vazio).
- Docstring com `Attributes`.

**Não é responsabilidade**
- I/O, chamada a sistema, regra de fluxo.
- Estender schemas compartilhados: **schemas de processo nunca estendem os compartilhados**, e cada função lê isoladamente só os seus campos.

**Onde fica.** `src/common/schemas/` para o que é compartilhado entre processos; `src/processes/<p>/schemas/` para o que é do processo. Um módulo por schema, exportado no `__init__.py`. Um módulo pode conter mais de um schema somente quando um deles é filho do outro. Nome da classe: `<Nome>Schema`.

**Como implementar**

```python
class RegistroSchema(BaseModel):
    """Uma linha do relatório de registros. Cada campo tem como alias a coluna da planilha.

    Attributes:
        id (str): Identificador do registro (coluna `Id`).
        data (date): Data do registro (coluna `Date`), obrigatória.
        valor (Decimal): Valor do registro (coluna `Value`).
        status (str | None): Resultado do registro (coluna `Status`).
    """

    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(alias="Id")
    data: date = Field(alias="Date")
    valor: Decimal = Field(alias="Value")
    status: str | None = Field(default=None, alias="Status")

    @field_validator("data", mode="before")
    @classmethod
    def converter_data(cls, valor: Any) -> Any:
        if isinstance(valor, str):
            valor = valor.strip()
            if not valor:
                raise ValueError("A data do registro é obrigatória.")
            for formato in FORMATOS_DATA:
                try:
                    return datetime.strptime(valor, formato).date()
                except ValueError:
                    continue
            raise ValueError(f"Data em formato não reconhecido | {valor}")
        return valor
```

**Compor, não estender** (**novo**). Quando o processo precisa de vários schemas juntos, cria-se um schema novo que **contém** os outros:

```python
class ConfiguracoesProcessoSchema(BaseModel):
    parametros_execucao: ParametrosExecucaoCompartilhadosSchema
    parametros_execucao_processo: ParametrosExecucaoProcessoSchema | None = None
    parametros_estaticos: ParametrosEstaticosProcessoSchema
    credenciais: CredenciaisProcessoSchema
    credenciais_compartilhadas: CredenciaisCompartilhadasSchema | None = None  # só se o processo as usa (SMTP)
```

**Credenciais nunca vazam por schema.** Todo schema que carrega login e senha usa `ConfigDict(hide_input_in_errors=True)`, para que um `ValidationError` não carregue o valor da senha para o log, para o Maestro e para o anexo do erro. O objeto de configurações **nunca** é logado inteiro (`logger.info(configuracoes)` imprimiria as credenciais); logue só os campos de que precisa.

**Por quê.** Um schema por tipo mantém cada um pequeno e com um motivo para mudar. Estender schemas compartilhados acopla processos: alterar o compartilhado quebraria todos. O `alias` mantém o nome do campo em português no código e o nome da coluna externa só na fronteira.

**Checklist**
- [ ] Um schema por tipo. Mais de um schema no mesmo módulo só quando um é filho do outro.
- [ ] Nenhum schema de processo herda de um schema de `common`.
- [ ] Colunas externas mapeadas por `alias`.
- [ ] Campos obrigatórios rejeitam vazio e só espaços.
- [ ] Docstring com `Attributes` em todo schema.
- [ ] Schema com credencial usa `ConfigDict(hide_input_in_errors=True)`, e o agregador de configurações nunca é logado inteiro.
- [ ] Sem I/O nem chamada a sistema no módulo.
- [ ] Nenhum dicionário é passado entre funções, métodos ou módulos. Dicionário só existe quando nasce e morre dentro de uma mesma função.

**Recomendações**
- Schema de parâmetros estáticos com `extra="forbid"`, para rejeitar uma chave inesperada como `senha:` no YAML. Altamente recomendado, não obrigatório.

### 4.7 `configs`

**Propósito.** Obter e validar **toda a configuração** antes de ela chegar ao fluxo.

**Responsabilidades**
- Uma função privada por origem de configuração (`_obter_<tipo>_<escopo>`), cada uma devolvendo um schema validado.
- Uma função pública por escopo (`carregar_parametros_credenciais_<escopo>()`), que compõe as funções privadas e devolve os schemas em tupla, sempre na mesma ordem.
- Em `common/configs`, o escopo é `compartilhados`; em `processes/<p>/configs`, o escopo é `processo`.
- Resolver caminhos de YAML a partir de `Path(__file__)`.

| Tipo | Origem | Função privada |
|---|---|---|
| Parâmetros de execução | Maestro (`ler_parametro`) ou variável de ambiente | `_obter_parametros_execucao_<escopo>()` |
| Parâmetros estáticos | YAML em `resources/` | `_obter_parametros_estaticos_<escopo>()` |
| Credenciais | Cofre do Maestro (label) ou variável de ambiente | `_obter_credenciais_<escopo>()` |

**Não é responsabilidade**
- Regra de negócio.
- Acessar os sistemas de negócio (só o cofre e os parâmetros do Maestro).
- Ler config no momento do import.

**Onde fica.** `src/common/configs/carregar_parametros_credenciais_compartilhados.py` e `src/processes/<p>/configs/carregar_parametros_credenciais_processo.py`. Um módulo por escopo, com as funções privadas `_obter_*` e a função pública `carregar_parametros_credenciais_<escopo>()`, exportada pelo `__init__.py` do pacote.

**Como implementar**

*Parâmetros estáticos do processo*, com caminho relativo ao arquivo:

```python
RAIZ_PROJETO = Path(__file__).resolve().parents[4]  # src/processes/<p>/configs/ -> raiz


def _obter_parametros_estaticos_processo() -> ParametrosEstaticosProcessoSchema:
    try:
        dados = ler_yaml(caminho_arquivo=RAIZ_PROJETO / "resources" / "<p>" / "<p>.yaml")
        return ParametrosEstaticosProcessoSchema(**dados)
    except Exception as error:
        raise Exception(f"Erro inesperado ao obter parâmetros estáticos do processo | {error}") from error
```

*Credenciais*, do cofre ou do ambiente. A label vem do YAML estático:

```python
def _obter_credenciais_processo(label_credenciais_sistema_web: str) -> CredenciaisProcessoSchema:
    try:
        if BotcityMaestro.conectado:
            return CredenciaisProcessoSchema(
                sistema_web=BotcityMaestro.obter_credenciais(label=label_credenciais_sistema_web)
            )
        return CredenciaisProcessoSchema(
            sistema_web=CredenciaisSchema(
                login=os.getenv(key="login_sistema_web"), senha=os.getenv(key="senha_sistema_web")
            )
        )
    except Exception as error:
        raise Exception(f"Erro inesperado ao obter credenciais do processo | {error}") from error
```

*Função pública por escopo.* Compõe as origens e devolve os schemas na ordem fixa:

```python
def carregar_parametros_credenciais_processo() -> tuple[ParametrosEstaticosProcessoSchema, CredenciaisProcessoSchema]:
    try:
        parametros_estaticos = _obter_parametros_estaticos_processo()
        credenciais = _obter_credenciais_processo(
            label_credenciais_sistema_web=parametros_estaticos.label_credenciais_sistema_web
        )
        return parametros_estaticos, credenciais

    except Exception as error:
        raise Exception(f"Erro inesperado ao carregar parâmetros e credenciais do processo | {error}") from error
```

**Configuração opcional.** Um processo só carrega o que usa. Sem e-mail, o processo não chama `_obter_credenciais_compartilhadas` e os parâmetros SMTP (`smtp_servidor`, `smtp_porta`) são opcionais no schema, exigidos somente quando `enviar_email` é verdadeiro. Sem arquivo ou sem download, o processo não cria `files/` e os diretórios (`diretorio_download`, `diretorio_saida`) saem do seu schema de parâmetros estáticos. O ciclo de vida do `processo.py` pula as etapas que o processo não usa.

**Precisa de um valor novo de config? Decida pela origem.**

| O valor... | Origem | Onde entra |
|---|---|---|
| muda a cada execução ou é ajustado pelo operador | Parâmetro de execução do Maestro | `ParametrosExecucaoProcessoSchema` e `_obter_parametros_execucao_processo()` em `processes/<p>/` |
| muda por ambiente e não é secreto (pasta, rótulo, destinatário) | YAML estático | campo no schema de parâmetros estáticos do processo e chave no YAML modelo de `resources/<p>/` |
| é segredo | Cofre do Maestro | label no YAML estático e `_obter_credenciais_processo` |

Passos: (1) criar o campo no schema da origem certa, **do processo**; (2) preencher a origem (YAML ou parâmetro do Maestro); (3) expor na função pública de carregamento do escopo (`carregar_parametros_credenciais_<escopo>()`); (4) passar o valor como argumento para a `task`, a partir do `processo.py`. **Nunca** acrescentar campo de um processo em um schema compartilhado: isso afetaria todos os processos.

**Por quê.** Tirar a leitura do import permite carregar o módulo, validar sintaxe e importar `apps` e `tasks` sem ambiente configurado. O erro de config passa a acontecer dentro do `processo.py`, onde é reportado ao Maestro. Resolver o caminho por `Path(__file__)` faz o robô funcionar de qualquer pasta de execução.

**Checklist**
- [ ] Nenhuma leitura de arquivo, variável, credencial ou Maestro no import (`__init__.py` só reexporta funções).
- [ ] Uma função privada por origem, nomeada `_obter_<tipo>_<escopo>`, e uma função pública `carregar_parametros_credenciais_<escopo>()` que as compõe.
- [ ] Caminhos de YAML resolvidos por `Path(__file__)`, não por `os.getcwd()`.
- [ ] Cada função privada devolve um schema validado e lê só os campos que usa.
- [ ] A função pública devolve os schemas em tupla, sempre na mesma ordem.
- [ ] Credencial: Maestro conectado usa a label do YAML; sem Maestro usa variável de ambiente.
- [ ] Nada de senha ou token em YAML, schema de parâmetros ou log.

**Recomendações**
- Nenhuma recomendação específica neste módulo além das regras acima.

### 4.8 `maestro`

**Propósito.** Única porta de entrada para o BotCity Maestro.

**Responsabilidades**
- A classe `BotcityMaestro`, com métodos de classe para: parâmetro, credencial, log de tabela, artefato, alerta e finalização da tarefa.
- Tolerância fora do Maestro: no-op, ou variável de ambiente em `ler_parametro`.
- Falha ao reportar **nunca** interrompe o processo.
- Finalizar a tarefa **uma única vez**, chamada pelo `processo.py` ou por uma task de finalização (ver [4.3](#43-tasks)). Sucesso com falhas no lote vira `PARTIALLY_COMPLETED`.

**Não é responsabilidade**
- Regra de negócio.
- Decidir quando alertar (isso é da `task` ou do `processo.py`).

**Onde fica.** `src/common/maestro/botcity_maestro.py`. **Nenhum outro módulo importa `botcity.maestro` diretamente.** Quem precisa de um recurso do Maestro chama um método de `BotcityMaestro`.

**Como implementar**

*Conexão tolerante.*

```python
@classmethod
def _conectar(cls) -> bool:
    if cls.conectado:
        return cls.conectado
    try:
        maestro = BotMaestroSDK.from_sys_args()
        maestro.RAISE_NOT_CONNECTED = False
        cls.conectado = bool(maestro.task_id and maestro.access_token)
        cls._maestro = maestro if cls.conectado else None
        return cls.conectado
    except Exception as error:
        raise Exception(f"Erro inesperado ao conectar ao Maestro da BotCity | {error}") from error
```

*Método que reporta: no-op fora do Maestro, falha vira aviso.*

```python
@classmethod
def alertar(cls, titulo: str, mensagem: str, tipo: AlertType = AlertType.WARN) -> None:
    try:
        if not cls._conectar():
            return
        cls._obter_maestro().alert(
            task_id=cls._obter_maestro().task_id, title=titulo, message=mensagem, alert_type=tipo
        )
    except Exception as error:
        logger.warning(f"Não foi possível emitir o alerta '{titulo}' no Maestro | {error}")
```

*Finalização única.*

```python
@classmethod
def finalizar_tarefa_sucesso(
    cls, mensagem: str, resultado: ResultadoLoteSchema | None = None, parcial: bool = False
) -> None:
    try:
        if cls._tarefa_finalizada or not cls._conectar():
            return
        cls._tarefa_finalizada = True

        status = AutomationTaskFinishStatus.SUCCESS
        if parcial or (resultado is not None and resultado.falhas > 0):
            status = AutomationTaskFinishStatus.PARTIALLY_COMPLETED

        cls._obter_maestro().finish_task(
            task_id=cls._obter_maestro().task_id,
            status=status,
            message=mensagem,
            total_items=resultado.total if resultado is not None else None,
            processed_items=resultado.processados if resultado is not None else None,
            failed_items=resultado.falhas if resultado is not None else None,
        )
    except Exception as error:
        logger.warning(f"Não foi possível reportar o sucesso da tarefa ao Maestro | {error}")
```

**Conexão nos métodos que reportam.** `alertar`, `registrar_log`, `enviar_artefato` e `finalizar_tarefa_*` chamam `_conectar()` **dentro** do `try`: se a conexão falhar, a falha não interrompe o processo. Isso importa em `finalizar_tarefa_erro`, que roda dentro do `except` do `processo.py`: se ele lançasse, mascararia o erro original. Só `ler_parametro` e `obter_credenciais` deixam o erro de conexão subir.

**Por quê.** Concentrar o SDK em uma classe permite rodar o robô fora do Maestro e trocar o SDK em um único lugar. A finalização única evita que o `bot.py` e o `processo.py` finalizem a mesma tarefa duas vezes, com status conflitante. A exceção em `_conectar` é a única que sobe, porque sem saber se há Maestro o robô não pode decidir o que fazer.

**Checklist**
- [ ] Nenhum import de `botcity.maestro` fora de `src/common/maestro/`.
- [ ] Todo método que reporta é no-op fora do Maestro.
- [ ] Toda falha ao reportar não é lançada como exceção e não interrompe o processo.
- [ ] `finalizar_tarefa_sucesso` e `finalizar_tarefa_erro` finalizam uma vez só.
- [ ] Sem regra de negócio no módulo.

**Recomendações**
- Nenhuma recomendação específica neste módulo além das regras acima.

### 4.9 `logs`

**Propósito.** Rastreabilidade em três destinos (console, arquivo e tabela do Maestro) com a mesma chamada `logger`.

**Responsabilidades**
- `configurar_log`, chamada **uma vez** no `processo.py`, liga os três destinos: console, arquivo `<label_processo>_<data e hora>.log` e tabela do Maestro.
- Filtro anti-reentrada, para o sink do Maestro não gerar recursão quando o próprio `BotcityMaestro` loga um aviso.
- O arquivo de log é anexado ao erro crítico e apagado por retenção (`dias_retencao`).

**Não é responsabilidade**
- Decidir o que é erro de negócio.
- Enviar alerta (isso é de `BotcityMaestro.alertar`).

**Onde fica.** `src/common/configs/configurar_log.py`, schema `LogSchema` e enum `NivelLog` em `src/common/schemas/`.

**Como implementar**

```python
def configurar_log(diretorio_logs: str | Path, label_processo: str) -> str:
    try:
        os.makedirs(name=diretorio_logs, exist_ok=True)
        caminho_log = os.path.join(diretorio_logs, f"{label_processo}_{datetime.now():%Y-%m-%d_%H-%M-%S}.log")
        logger.configure(
            handlers=[
                {"sink": sys.stderr},
                {"sink": caminho_log, "encoding": "utf-8"},
                {
                    "sink": partial(_enviar_ao_maestro, nome_log_maestro=label_processo),
                    "filter": _fora_do_envio_ao_maestro,
                },
            ]
        )
        return caminho_log
    except Exception as error:
        raise Exception(f"Erro inesperado ao configurar o log em '{diretorio_logs}' | {error}") from error
```

O `_enviar_ao_maestro` **nunca lança erro**: o `except` imprime em `stderr` e segue. Um log que derruba o processo é pior do que um log perdido.

**Regras de uso**
- **Nunca logar senha, token ou o valor de uma credencial.** Logar o objeto de credencial inteiro conta como logar a senha.

**Por quê.** Cada linha enviada ao log do Maestro vira uma linha na tabela que o time de operação lê. Segredo no log vaza para um sistema com acesso mais amplo que o cofre.

**Checklist**
- [ ] `configurar_log` é chamado uma vez, no início do `processo.py`.
- [ ] O caminho devolvido é guardado para anexar ao erro crítico.
- [ ] O sink do Maestro não lança exceção e tem filtro anti-reentrada.
- [ ] Não há senha, token ou objeto de credencial em nenhuma mensagem.
- [ ] A pasta de logs tem retenção definida e é limpa no `finally`.

**Recomendações**
- Escrever as mensagens de log no formato `contexto | detalhe`, em pt-BR, com o identificador do item (por exemplo `Registro 123 | OK`), para que a linha da tabela do Maestro seja rastreável. Altamente recomendado, não obrigatório.

### 4.10 `utils`

**Propósito.** Funções genéricas, sem conhecimento de negócio. Em `common`, também sem conhecimento de processo ou do Maestro.

**Responsabilidades**
- Uma função por arquivo, com nome de verbo (`obter_driver`, `enviar_email`, `ler_yaml`, `limpar_pasta`, `mover_arquivo`, `aguardar_arquivo_criado`).
- Efeito destrutivo documentado na docstring: o que é apagado, movido ou sobrescrito.
- Receber tudo por argumento e devolver valor.

**Não é responsabilidade**
- Em `common`, importar schemas de processo ou `BotcityMaestro`.
- Conter regra de negócio. Se precisa disso, é uma `task`.
- Ler configuração por conta própria.

**Onde fica.** `src/common/utils/<verbo_substantivo>.py` quando o util é reutilizável por mais de um processo, ou `src/processes/<p>/utils/<verbo_substantivo>.py` quando é específico de um processo. Exportadas no `__init__.py` do pacote. As exceções mapeadas do padrão ficam em `src/common/utils/exceptions.py` (ex.: `RegraNegocioError`), o único arquivo de `common/utils` que não tem função.

**Como implementar**

```python
def mover_arquivo(caminho_original: str | Path, pasta_destino: str | Path) -> str:
    try:
        if not os.path.isfile(path=caminho_original):
            raise FileNotFoundError(f"O arquivo '{caminho_original}' não foi encontrado.")

        os.makedirs(name=pasta_destino, exist_ok=True)
        caminho_novo = os.path.join(pasta_destino, os.path.basename(p=caminho_original))

        shutil.move(src=caminho_original, dst=caminho_novo)
        return caminho_novo

    except FileNotFoundError:
        raise

    except Exception as error:
        raise Exception(f"Erro inesperado ao mover o arquivo '{caminho_original}' | {error}") from error
```

**Por quê.** Utils sem conhecimento de negócio são reutilizáveis por qualquer processo. Se um util precisasse importar um schema de processo, o `common` passaria a depender de `processes`, e a dependência unidirecional (princípio 1) quebraria.

**Checklist**
- [ ] Util em `common` não importa de `src.processes` nem de `BotcityMaestro`.
- [ ] Uma função pública por arquivo, nome com verbo.
- [ ] Argumentos nomeados e retorno tipado.
- [ ] Exceções específicas (`FileNotFoundError`) relançadas sem embrulhar; as demais embrulhadas com contexto.

**Recomendações**
- Ao escrever um utilitário que sobrescreve arquivo existente, usar a gravação temporária com `os.replace` descrita em 4.5. Altamente recomendado, não obrigatório.

### 4.11 `resources`

**Propósito.** Configuração estática versionada.

**Responsabilidades**
- `resources/common/` para o que é compartilhado e `resources/<processo>/` para o que é do processo, um YAML por escopo.
- O `.yaml.example` serve de modelo. Os YAMLs reais são versionados normalmente, como qualquer arquivo do repositório, e seus valores não secretos são definidos por ambiente.
- Guardar apenas **valores não secretos**: pastas, rótulos, destinatários, e a **label** da credencial no cofre.

**Não é responsabilidade**
- Guardar senha, token ou chave. Só a label da credencial.
- Guardar valor que muda por execução (isso é parâmetro de execução, do Maestro).

**Onde fica.** `resources/common/` para o escopo compartilhado e `resources/<p>/` para cada processo, com um YAML por escopo. O nome do arquivo é livre; recomenda-se `<p>.yaml` por processo. Lido por `configs`, validado por um schema de parâmetros estáticos.

**Como implementar**

```yaml
# resources/<p>/<p>.yaml.example
destinatarios_email:
  - destinatario@dominio.com.br
diretorio_download: C:\caminho\para\downloads
diretorio_saida: C:\caminho\para\saida
diretorio_logs: C:\caminho\para\logs
label_processo: registros_sistema_web
nome_processo: Processamento de registros no Sistema Web
label_credenciais_sistema_web: sistema_web   # label no cofre; nunca a senha
```

**Por quê.** A configuração estática muda por ambiente e por um responsável diferente do desenvolvedor. A label separa "qual credencial" (versionável) de "qual é o segredo" (só no cofre).

**Checklist**
- [ ] Nenhuma senha, token ou chave no YAML, nem no `.example`.
- [ ] Credencial referenciada só por label.
- [ ] Cada YAML tem um schema de parâmetros estáticos que o valida.
- [ ] Nenhum valor por execução (por exemplo, `headless`) está no YAML.

**Recomendações**
- Nenhuma recomendação específica neste módulo além das regras acima.

---

## 5. Regras transversais

| Tema | Regra | Aplicada em |
|---|---|---|
| Argumentos nomeados | Em todas as chamadas, exceto funções só-posicionais (`len`, `str`, `print`). | todos |
| Erros | `try/except` em toda função, método e laço (por iteração), sem exceção. Relançar `Exception(f"Erro inesperado ao <ação> \| {error}") from error`. Exceção específica que o chamador trata (`FileNotFoundError`, `TimeoutException` sob retry) é relançada sem embrulhar. `finally` só quando o contexto pede (fechar driver, limpar pasta), e cada limpeza no `finally` tem o seu próprio `try/except`. **Isentos do `try/except`:** `__init__` que só atribui atributos, `field_validator` e `model_validator` do pydantic (o pydantic já converte o `ValueError` em erro de validação) e cláusulas de guarda logo no início da função. Qualquer outro caso segue a regra. | [4.2](#42-processopy), [4.3](#43-tasks), [4.10](#410-utils) |
| Quem trata o quê | Erro de item é tratado onde está o laço (na `task` de lote ou no `processo.py`). Erro crítico sobe ao `processo.py`, que o reporta e relança, e depois ao `bot.py`. A finalização no Maestro ocorre uma vez. | [4.1](#41-botpy), [4.2](#42-processopy), [4.8](#48-maestro) |
| Alertas | `WARN` para negócio, `ERROR` para sistema. | [4.3](#43-tasks) |
| Retry (recomendado, não obrigatório) | Quando usado: `tenacity` com `@retry` (`stop_after_attempt`, `retry_if_exception_type`, `reraise=True`). Só em interação idempotente ou que recarregue o estado. | [4.4](#44-apps), [4.5](#45-files) |
| Esperas | `WebDriverWait` com timeout. `time.sleep` só em desktop sem espera nativa. Sem helper de espera: o seletor fica inline. | [4.4](#44-apps) |
| Docstrings | Formato Google (`Args`, `Returns`, `Raises`). Nomes, mensagens e docstrings em pt-BR. | todos |
| Lint | `ruff` obrigatório (`line-length = 120`, regras `E, F, I, B, UP, N, SIM`). | todos |
| Testes | Sem testes automatizados por enquanto, por decisão registrada. Desacoplar o import deixa a porta aberta, porque as classes e funções passam a ser importáveis sem ambiente. | [4.7](#47-configs) |
| Dependências | Declarar só o que é usado. | todos |
| Segredos | Nunca em YAML, schema de parâmetros, log ou código. Só no cofre do Maestro, referenciados por label. | [4.7](#47-configs), [4.9](#49-logs), [4.11](#411-resources) |

---

## 6. Pontos recorrentes em processos RPA

Quase todo robô neste padrão repete as mesmas peças. **Antes de criar algo, procure aqui e em `src/common/`; só crie do zero o que é específico do negócio.** O que for necessário a um segundo processo migra para `common` (ver [seção 3](#3-mapa-de-camadas)).

### 6.1 Peças que se repetem

| Peça | Onde | O que é recorrente |
|---|---|---|
| Ciclo de vida | `processo.py` | Configuração → log → limpeza de pastas → driver → fluxo → artefato → e-mail → finalização; `finally` fecha o driver e aplica a retenção de logs |
| Parâmetros de execução | Maestro / ambiente | `headless`, `enviar_email`, `smtp_servidor`, `smtp_porta` |
| Parâmetros estáticos (YAML) | `resources/<p>/<p>.yaml` | `diretorio_download`, `diretorio_saida`, `diretorio_logs`, `label_processo`, `nome_processo`, `destinatarios_email`, `label_credenciais_<sistema>` |
| Credenciais | Cofre do Maestro | Login e senha por sistema externo, mais as do SMTP (compartilhadas) |
| Schemas | `common/schemas` | `CredenciaisSchema`, `ResultadoLoteSchema`, `ParametrosExecucaoCompartilhadosSchema`, `LogSchema`/`NivelLog`, agregador `Configuracoes<Escopo>Schema` |
| Utils | `common/utils` | `obter_driver`, `enviar_email`, `ler_yaml`, `limpar_pasta`, `mover_arquivo`, `aguardar_arquivo_criado`, exceção `RegraNegocioError` |
| Tasks | `processes/<p>/tasks` | `processar_<itens>` (lote), `processar_<item>_item` (item único), `finalizar_processo` (e-mail + Maestro) |
| Convenção de status | `apps`, `tasks`, `files` | `"OK"` quando o item foi processado; qualquer outro texto é o motivo da falha e é gravado no relatório |
| Alertas | `tasks` / `processo.py` | `WARN` para falha de negócio, `ERROR` para falha de sistema |
| Resultado final | `processo.py` / `maestro` | `ResultadoLoteSchema` (`total == processados + falhas`); falhas parciais viram `PARTIALLY_COMPLETED` |

### 6.2 Formatos de processo

Quase todo processo cai em um destes formatos, ou em uma combinação deles. O formato define o fluxo no `processo.py` (ver [4.2](#42-processopy)):

| Formato | Entrada típica | Fluxo | Finalização |
|---|---|---|---|
| Lote a partir de planilha | Planilha lida por `files` | Laço sobre os itens (na task ou no `processo.py`), relatório gravado uma vez, ao final | Com `ResultadoLoteSchema`, e-mail com o relatório anexo |
| Lote a partir de download | Arquivo baixado de um sistema por `apps` e lido por `files` | Igual ao anterior, com a etapa de download antes do laço | Igual ao anterior |
| Item único | Parâmetro de execução | Sem laço; status diferente de `"OK"` vira exceção | Sem `resultado`; falha do item é falha da tarefa |

### 6.3 Pontos de atenção que se repetem

- **Login e sessão** ficam no `app`, no `__init__` ou em método próprio, usando as credenciais recebidas por argumento.
- **Download de arquivo**: limpar a pasta antes, aguardar o arquivo ser criado (`aguardar_arquivo_criado`) e só então ler.
- **Arquivo de entrada** é validado em `ler()` (colunas obrigatórias, ids repetidos) antes de agir no sistema externo.
- **Arquivo aberto por outro programa** é a causa mais comum de falha de gravação; trate com o retry de `OSError` (ver [4.5](#45-files)).
- **Interação não idempotente** (salvar, enviar, aprovar) nunca entra em retry (ver [4.4](#44-apps)).
- **Execução local** sempre deve funcionar sem Maestro: parâmetros e credenciais vêm do ambiente e os métodos que reportam viram no-op.
- **Artefato, e-mail e finalização** são opcionais; o ciclo de vida não pode depender deles.

---

## 7. Como criar um processo novo

1. **Criar o pacote** `src/processes/<p>/` com as pastas abaixo. Cada pasta tem um `__init__.py` que exporta a API.

   ```text
   src/processes/<p>/
   ├── apps/          # um arquivo por sistema externo
   ├── configs/       # carregar_parametros_credenciais_processo.py (função pública e helpers _obter_*)
   ├── files/         # um arquivo por arquivo lógico
   ├── schemas/       # item, parâmetros estáticos, credenciais, configurações
   ├── tasks/         # uma função pública por arquivo
   ├── processo.py    # executar_<p>()
   ├── __init__.py    # exporta executar_<p>
   └── README.md      # design técnico do processo
   ```

2. **Criar os schemas** (item, parâmetros estáticos, credenciais) e o YAML modelo em `resources/<p>/`, só com valores não secretos e a label da credencial.
3. **Implementar `configs`** do processo: parâmetros estáticos, credenciais e a função pública `carregar_parametros_credenciais_processo()`.
4. **Implementar `apps` e `files`**, depois as **`tasks`**, nesta ordem, porque cada camada depende da anterior.
5. **Compor tudo em `executar_<p>()`**: log, limpeza, driver, fluxo, artefato, finalização (o e-mail, se o processo usa, fica na task de finalização). O `finally` fecha o driver e limpa a pasta de logs.
6. **Registrar um `case`** no `match` do `bot.py`, com o valor do parâmetro `processo`.
7. **Rodar o `ruff`** e escrever o README do processo.
