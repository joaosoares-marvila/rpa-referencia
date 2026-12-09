### Ficha do Projeto
|Cliente:|[A confirmar]|
|---|---|
|Projeto:|Registro de despesas no iProcess Web|

---

### Equipe de Criação
|Papel|Área/Equipe|Responsável|
|---|---|---|
|Key User|[A confirmar]|[A confirmar]|
|Process Owner|[A confirmar]|[A confirmar]|
|Analista RPA|[A confirmar]|[A confirmar]|
|Desenvolvedor RPA|[A confirmar]|[A confirmar]|

---

# Registro de despesas no iProcess Web
## 1. Propósito da Tarefa Robotizada
O processo registra, no iProcess Web, as despesas de um relatório de despesas, uma a uma. O robô baixa o relatório diretamente do iProcess Web, cadastra cada despesa, marca na planilha o resultado de cada uma, guarda a planilha na pasta de saída, a anexa à execução no Maestro e a envia por e-mail aos destinatários cadastrados. Antes do robô, quem executava o processo e como era feito: [A confirmar].

### 1.1 Entradas
- Relatório de despesas `expenses.xlsx`, baixado pelo próprio robô do iProcess Web. Não é entregue por ninguém.
- Login e senha do usuário do iProcess Web, guardados no cofre de credenciais do Maestro.
- Lista de destinatários do e-mail de encerramento (seção 3.2).

### 1.2 Saídas
- Despesas registradas no iProcess Web, uma por linha do relatório.
- Planilha `expenses.xlsx` na pasta de saída, com a coluna `Status` preenchida com o resultado de cada despesa: `OK` para despesa registrada, ou o motivo da falha.
- Cópia da planilha anexada à execução no Maestro, para consulta.
- E-mail para os destinatários da seção 3.2, com a planilha em anexo, quando o envio de e-mail estiver habilitado.
- Alertas no Maestro para cada despesa com falha, para planilha que não pôde ser gravada e para falha no envio do e-mail.
- Log de processamento da execução (seção 4).

### 1.3 Estrutura de pastas do robô
O robô trabalhará sobre a seguinte estrutura de pastas compartilhadas (esta estrutura de pastas será compartilhada na rede):
```
[A confirmar: pasta raiz do robô na rede de produção]\
├── downloads\ (relatório baixado do iProcess Web; esvaziada no início de cada execução)
│   └── expenses.xlsx
├── saida\ (planilha final, com o status de cada despesa)
│   └── expenses.xlsx
└── logs\ (log de processamento; arquivos com mais de 7 dias são apagados)
    └── despesas_iprocess_web_AAAA-MM-DD_HH-MM-SS.log
```

### 1.4 Regras e exceções ao funcionamento do robô
1. **Pastas limpas no início**: antes de acessar o iProcess Web, o robô esvazia as pastas `downloads` e `saida`. Arquivos deixados por uma execução anterior, inclusive de uma execução que falhou, são apagados. A área deve guardar a planilha da execução anterior antes de iniciar uma nova.
2. **Nome fixo do relatório**: o robô só reconhece o relatório com o nome `expenses.xlsx`.
3. **Relatório com Id repetido**: se duas ou mais linhas tiverem o mesmo `Id`, nenhuma despesa é registrada e a execução para antes do primeiro cadastro.
4. **Linha inválida interrompe o relatório**: se uma única linha tiver data ausente ou em formato não aceito, valor inválido ou campo obrigatório vazio, a execução para antes de qualquer cadastro. Os campos obrigatórios são `Id`, `Date`, `Requester`, `Category` e `Value`.
5. **Formatos de data aceitos**: `DD/MM/AAAA`, `AAAA-MM-DD` e `AAAA-MM-DD HH:MM:SS`.
6. **Categoria igual à do site**: a categoria da planilha deve ser exatamente igual a uma das opções da lista do iProcess Web. Diferença de grafia faz a despesa falhar.
7. **Descrição vazia**: quando a descrição estiver vazia, o robô registra "Nenhuma descrição fornecida" no iProcess Web.
8. **Falha em uma despesa não para o lote**: a despesa com falha recebe o motivo na coluna `Status`, o Maestro recebe um alerta e o robô segue para a próxima despesa.
9. **Relatório sem despesas**: se o relatório não tiver linhas, o robô não registra nada e segue até o fim, enviando o e-mail com zero despesas registradas, se o envio estiver habilitado.
10. **Gravação única da planilha**: a planilha é gravada uma única vez, ao final de todas as despesas. Se a execução for interrompida no meio do lote, nenhum status é gravado na planilha, mesmo que algumas despesas já tenham sido registradas no iProcess Web. Antes de repetir a execução, a área deve conferir no iProcess Web quais despesas já foram registradas [A confirmar: procedimento de conferência].
11. **Formato da planilha depois da gravação**: as datas são gravadas como `AAAA-MM-DD 00:00:00`, e os demais campos são gravados como texto. Quem recebe a planilha deve contar com esse formato.
12. **Envio de e-mail desabilitado**: quando o envio de e-mail está desabilitado, o robô não envia o relatório, e a execução termina como concluída, sem aviso sobre o e-mail.
13. **Falha no envio do e-mail**: não interrompe a execução. O Maestro recebe um alerta para envio manual do relatório, e a execução termina com pendências.
14. **Execução com pendências**: a execução termina com pendências quando alguma despesa falhou ou quando o e-mail não foi enviado por erro.
15. **Erro inesperado**: qualquer erro que não esteja tratado neste documento interrompe a execução. O robô registra a falha no Maestro, com o log de processamento anexado.
16. **Retenção dos logs**: ao fim de cada execução, os arquivos de log com mais de 7 dias são apagados da pasta `logs`.

---

## 2. Fluxo de passos da tarefa
**Fluxo Principal**
![Fluxo Principal](./registro-despesas-iprocess-web.svg)

Diagrama editável em notação BPMN 2.0: [registro-despesas-iprocess-web.bpmn](./registro-despesas-iprocess-web.bpmn) (abre no Camunda Modeler, bpmn.io ou Bizagi).

### 2.1 Passos da tarefa

**Fluxo Principal**

#### ![Evento de início](./icones/inicio.svg) Execução iniciada no Maestro
O processo inicia quando uma tarefa é disparada no Maestro com o processo 1 selecionado. Dias, horários e frequência de agendamento: [A confirmar].

#### ![Tarefa](./icones/tarefa.svg) Limpar pastas de execuções anteriores
1. Esvaziar a pasta `downloads`, apagando os arquivos de execuções anteriores.
2. Esvaziar a pasta `saida`, apagando os arquivos de execuções anteriores.

#### ![Tarefa](./icones/tarefa.svg) Entrar no iProcess Web
1. Abrir o navegador e acessar o endereço do iProcess Web definido para o ambiente de execução (seção 3.1).
2. Preencher o campo de login com o login do usuário do iProcess Web.
3. Preencher o campo de senha com a senha do usuário.
4. Clicar no botão de login.
5. Aguardar a página inicial do iProcess Web carregar.
   - **Erro encontrado**: Respectivo ao **ID 2.0** descrito no item **5. Cenários de erros mapeados no processo**.

> ##### Identificação da Falha
> Caso ocorra falha ao realizar a ação, executar os passos a seguir.
> ##### Registrar log de processamento
> 1. Inserir o **erro encontrado** na descrição do log de processamento.
> 2. Seguir para a etapa: **Registrar falha da execução**
> ##### Processo finalizado

#### ![Tarefa](./icones/tarefa.svg) Baixar o relatório de despesas
1. Clicar no link 'Expenses Report'.
2. Clicar no botão 'Download Expenses Report'.
3. Aguardar o arquivo `expenses.xlsx` aparecer na pasta `downloads`. Se ele não aparecer em cerca de um minuto, a etapa falha.
   - **Erro encontrado**: Respectivo ao **ID 3.0** descrito no item **5. Cenários de erros mapeados no processo**.

> ##### Identificação da Falha
> Caso ocorra falha ao realizar a ação, executar os passos a seguir.
> ##### Registrar log de processamento
> 1. Inserir o **erro encontrado** na descrição do log de processamento.
> 2. Seguir para a etapa: **Registrar falha da execução**
> ##### Processo finalizado

#### ![Tarefa](./icones/tarefa.svg) Ler o relatório de despesas
1. Abrir o arquivo `expenses.xlsx` da pasta `downloads` e ler a primeira aba.
2. Conferir cada linha. Se alguma linha não tiver os campos obrigatórios preenchidos, ou se a data ou o valor estiverem em formato inválido, a execução para.
   - **Erro encontrado**: Respectivo ao **ID 4.0** descrito no item **5. Cenários de erros mapeados no processo**.
3. Conferir se não há dois ou mais registros com o mesmo `Id`.
   - **Erro encontrado**: Respectivo ao **ID 4.1** descrito no item **5. Cenários de erros mapeados no processo**.

Aba "[A confirmar: nome da primeira aba]":

|Campo|Descrição|
|---|---|
|Id|Identificador da despesa. Obrigatório e único em cada planilha. O robô usa o Id para localizar a linha ao gravar o status. Preenchido pela área, no relatório baixado.|
|Date|Data da despesa. Obrigatória. Aceita `DD/MM/AAAA`, `AAAA-MM-DD` ou `AAAA-MM-DD HH:MM:SS`. Preenchido pela área, no relatório baixado.|
|Requester|Nome de quem solicitou a despesa. Obrigatório. Preenchido pela área, no relatório baixado.|
|Category|Categoria da despesa. Obrigatória. Deve ser igual, letra por letra, a uma das opções da lista de categorias do iProcess Web: [A confirmar: lista de categorias]. Preenchido pela área, no relatório baixado.|
|Value|Valor da despesa. Obrigatório, em número. [A confirmar: formato do valor aceito na planilha, por exemplo separador decimal]. Preenchido pela área, no relatório baixado.|
|Description|Descrição da despesa. Opcional. Se vazia, o robô registra "Nenhuma descrição fornecida" no iProcess Web. Preenchido pela área, no relatório baixado.|
|Status|Resultado do registro da despesa. Preenchido pelo robô ao final do lote: `OK` quando a despesa foi registrada, ou o motivo da falha. Se a coluna não existir no relatório baixado, o robô a cria.|

#### ![Tarefa](./icones/tarefa.svg) Registrar a despesa no iProcess Web
Repetir os passos abaixo para cada despesa da planilha, na ordem em que aparecem.
1. Clicar no link 'Register Expense'.
2. Preencher o campo 'Id' com o Id da despesa.
3. Preencher o campo 'Date' com a data da despesa.
4. Preencher o campo 'Requester' com o solicitante.
5. Selecionar no campo 'Category' a categoria da despesa, pelo texto exato da planilha.
   - **Erro encontrado**: Respectivo ao **ID 5.1** descrito no item **5. Cenários de erros mapeados no processo**.

> ##### Identificação da Falha
> Caso ocorra falha ao realizar a ação, executar os passos a seguir.
> ##### Registrar log de processamento
> 1. Inserir o **erro encontrado** na descrição do log de processamento.
> 2. Seguir para a etapa: **Registrar falha da despesa**

6. Preencher o campo 'Value' com o valor da despesa.
7. Preencher o campo 'Description' com a descrição. Se a descrição estiver vazia, preencher com "Nenhuma descrição fornecida".
8. Clicar no botão para registrar a despesa.
9. Ler a mensagem exibida pelo iProcess Web. Se ela trouxer 'Despesa cadastrada com sucesso!', a despesa está registrada.
   - **Erro encontrado**: Respectivo ao **ID 5.0** descrito no item **5. Cenários de erros mapeados no processo**.

> ##### Identificação da Falha
> Caso ocorra falha ao realizar a ação, executar os passos a seguir.
> ##### Registrar log de processamento
> 1. Inserir o **erro encontrado** na descrição do log de processamento.
> 2. Seguir para a etapa: **Registrar falha da despesa**

#### ![Gateway exclusivo](./icones/gateway_exclusivo.svg) Despesa registrada com sucesso?
- Caso **SIM**, seguir para a etapa: **Há mais despesas a registrar?**
- Caso **NÃO**, seguir para a etapa: **Registrar falha da despesa**

#### ![Tarefa](./icones/tarefa.svg) Registrar falha da despesa
1. Gravar o motivo da falha no campo `Status` da despesa. A gravação na planilha acontece ao final do lote.
2. Registrar a falha no log de processamento.
3. Emitir alerta no Maestro, com o título 'Processo 1 - Falha ao registrar despesa', informando o Id da despesa e o motivo.

O robô segue para a próxima despesa. A falha de uma despesa não interrompe o lote.

#### ![Gateway exclusivo](./icones/gateway_exclusivo.svg) Há mais despesas a registrar?
- Caso **SIM**, seguir para a etapa: **Registrar a despesa no iProcess Web**
- Caso **NÃO**, seguir para a etapa: **Gravar o status das despesas na planilha**

#### ![Tarefa](./icones/tarefa.svg) Gravar o status das despesas na planilha
1. Gravar na planilha `expenses.xlsx` da pasta `downloads`, de uma só vez, o campo `Status` de cada despesa, localizando a linha pelo `Id`.
2. Se a gravação falhar, tentar de novo algumas vezes antes de desistir.
   - **Erro encontrado**: Respectivo ao **ID 7.0** descrito no item **5. Cenários de erros mapeados no processo**.
3. Conferir que cada `Id` foi localizado na planilha.
   - **Erro encontrado**: Respectivo ao **ID 7.1** descrito no item **5. Cenários de erros mapeados no processo**.

Aba "[A confirmar: nome da primeira aba]", a mesma do relatório de despesas. Campos usados na gravação: `Id` (para localizar a linha) e `Status` (gravado com o resultado de cada despesa). Os demais campos são gravados com os valores que tinham.

> ##### Identificação da Falha
> Caso ocorra falha ao realizar a ação, executar os passos a seguir.
> ##### Registrar log de processamento
> 1. Inserir o **erro encontrado** na descrição do log de processamento.
> 2. Seguir para a etapa: **Registrar falha da execução**
> ##### Processo finalizado

#### ![Tarefa](./icones/tarefa.svg) Mover a planilha para a pasta de saída
1. Mover o arquivo `expenses.xlsx` da pasta `downloads` para a pasta `saida`. A planilha passa a existir somente na pasta `saida`.

#### ![Tarefa](./icones/tarefa.svg) Anexar a planilha à execução no Maestro
1. Anexar a planilha `expenses.xlsx` à execução no Maestro, para consulta.
   - **Erro encontrado**: Respectivo ao **ID 9.0** descrito no item **5. Cenários de erros mapeados no processo**.

> ##### Identificação da Falha
> Caso ocorra falha ao realizar a ação, executar os passos a seguir.
> ##### Registrar log de processamento
> 1. Inserir o **erro encontrado** na descrição do log de processamento.
> 2. Seguir para a etapa: **O envio de e-mail está habilitado?**

#### ![Gateway exclusivo](./icones/gateway_exclusivo.svg) O envio de e-mail está habilitado?
- Caso **SIM**, seguir para a etapa: **Enviar o relatório por e-mail**
- Caso **NÃO**, seguir para a etapa: **Houve despesas com falha ou e-mail não enviado?**

#### ![Tarefa de envio](./icones/tarefa_envio.svg) Enviar o relatório por e-mail
1. Montar o e-mail com o assunto 'Processo 1 - Relatório de despesas' e o texto 'Processo 1 finalizado | X de Y despesas registradas, Z com falha. O relatório de despesas segue em anexo.', em que X é o número de despesas registradas, Y o total de despesas do relatório e Z o número de despesas com falha. O texto "com falha" só aparece quando Z for maior que zero.
2. Enviar o e-mail aos destinatários da seção 3.2, com a planilha `expenses.xlsx` da pasta `saida` em anexo.
   - **Erro encontrado**: Respectivo ao **ID 10.0** descrito no item **5. Cenários de erros mapeados no processo**.

> ##### Identificação da Falha
> Caso ocorra falha ao realizar a ação, executar os passos a seguir.
> ##### Registrar log de processamento
> 1. Inserir o **erro encontrado** na descrição do log de processamento.
> 2. Seguir para a etapa: **Alertar falha no envio do e-mail**

#### ![Tarefa](./icones/tarefa.svg) Alertar falha no envio do e-mail
1. Emitir alerta de erro no Maestro, com o título 'Processo 1 - Falha ao enviar e-mail do relatório', informando que o relatório deve ser enviado manualmente.

O robô segue para a verificação do resultado final.

#### ![Gateway exclusivo](./icones/gateway_exclusivo.svg) Houve despesas com falha ou e-mail não enviado?
- Caso **SIM**, seguir para a etapa: **Execução concluída com pendências**
- Caso **NÃO**, seguir para a etapa: **Execução concluída**

#### ![Tarefa](./icones/tarefa.svg) Registrar falha da execução
1. Registrar no log de processamento a descrição do erro que interrompeu a execução.
2. Informar a falha ao Maestro, com o log de processamento anexado.
3. Encerrar a execução.

---

## 3. Acessos e recursos
### 3.1. Sistemas aos quais o robô precisará ter acesso
|Sistema|Tipo|URL ou Módulos|Credenciais|
|---|---|---|---|
|iProcess Web|Web|Produção: https://www.iprocess.com.br/treinamento/rpa/login.html. Homologação: https://www.iprocess-hml.com.br/treinamento/rpa/login.html. Módulos: 'Expenses Report' (download do relatório) e 'Register Expense' (cadastro das despesas).|Login e senha, guardados no cofre de credenciais do Maestro.|
|E-mail (servidor SMTP)|E-mail|Servidor e porta definidos na configuração de execução do Maestro: [A confirmar].|Login e senha da conta de e-mail, guardados no cofre de credenciais do Maestro.|
|BotCity Maestro|Orquestrador|Registro de alertas, anexo da planilha à execução e situação da execução.|Acesso concedido pela própria execução no Maestro. Nenhum valor é guardado no documento.|
|Pastas de rede|Pasta de rede|Caminhos da seção 1.3: `downloads`, `saida` e `logs`.|Permissão de leitura e gravação para o usuário que executa o robô: [A confirmar].|

### 3.2 Outros recursos
|Chave|Valor|
|---|---|
|Remetente do e-mail|Conta de e-mail da credencial SMTP guardada no cofre do Maestro|
|Destinatários do e-mail|[A confirmar: lista de destinatários do relatório]|
|Assunto do e-mail|Processo 1 - Relatório de despesas|
|Envio de e-mail habilitado|Sim ou não, conforme a configuração de execução no Maestro: [A confirmar: valor em produção]|
|Ambiente do iProcess Web|Produção ou homologação, conforme a configuração de execução no Maestro: [A confirmar: ambiente em produção]|

---

## 4. Estrutura do arquivo de log de processamento
O robô alimentará um log de processamento que é um registro detalhado de eventos, atividades ou informações relevantes ao contexto de negócio do processo, como por exemplo; sistemas, software, hardware, redes ou etapas específicas. Esses registros desempenham um papel fundamental na monitorização, diagnóstico e solução de problemas nos ambientes utilizados pela automação.

Estrutura do arquivo de log de processamento.
- **DATA_HORA**: Data e hora do registro no formato AAAA-MM-DD HH:MM:SS.
- **TIPO**: Nível do registro: `INFO`, `SUCCESS`, `WARNING` ou `ERROR`.
- **DESCRIÇÃO**: Detalhamento da etapa em execução. Nos registros de despesa, traz os dados da despesa lida da planilha (Id, data, solicitante, categoria, valor e descrição).

O arquivo de log de processamento conterá o título: **despesas_iprocess_web_AAAA-MM-DD_HH-MM-SS.log**

## 5. Cenários de erros mapeados no processo
|Etapa|ID|Descrição|Token-Email|Finalizar|
|---|---|---|---|---|
|Entrar no iProcess Web|2.0|Não foi possível entrar no iProcess Web: campo ou botão não aparece, ou a página inicial não carrega. O robô registra a falha e a execução para antes de baixar o relatório.|ERRO_ENTRAR_IPROCESS_WEB|Sim|
|Baixar o relatório de despesas|3.0|O arquivo `expenses.xlsx` não aparece na pasta `downloads` em cerca de um minuto. A execução para.|ERRO_BAIXAR_RELATORIO|Sim|
|Ler o relatório de despesas|4.0|Linha com campo obrigatório vazio, data ou valor em formato inválido, ou coluna obrigatória ausente. Nenhuma despesa é registrada.|ERRO_LER_RELATORIO|Sim|
|Ler o relatório de despesas|4.1|Dois ou mais registros com o mesmo `Id`. Nenhuma despesa é registrada.|ERRO_LER_ID_REPETIDO|Sim|
|Registrar a despesa no iProcess Web|5.0|O iProcess Web não confirma o cadastro com a mensagem de sucesso. A mensagem exibida é registrada no log. A despesa recebe o motivo como status e o lote segue para a próxima.|ERRO_REGISTRAR_DESPESA|Não|
|Registrar a despesa no iProcess Web|5.1|Erro inesperado durante o cadastro, como uma categoria que não existe no iProcess Web. A despesa recebe o motivo como status e o lote segue para a próxima.|ERRO_REGISTRAR_DESPESA_INESPERADO|Não|
|Gravar o status das despesas na planilha|7.0|A planilha não pode ser gravada, mesmo após as novas tentativas. O alerta informa quantas despesas foram registradas no iProcess Web, para conferência manual.|ERRO_GRAVAR_PLANILHA|Sim|
|Gravar o status das despesas na planilha|7.1|Uma despesa não é localizada na planilha pelo `Id` ao gravar o status. A execução para.|ERRO_GRAVAR_ID_NAO_ENCONTRADO|Sim|
|Anexar a planilha à execução no Maestro|9.0|Não foi possível anexar a planilha à execução no Maestro. O robô registra um aviso no log e segue. A planilha continua na pasta `saida`.|ERRO_ANEXAR_PLANILHA|Não|
|Enviar o relatório por e-mail|10.0|O e-mail não é enviado, por anexo ausente ou falha no servidor de e-mail. O robô registra o erro, emite alerta no Maestro para envio manual, e a execução termina com pendências.|ERRO_ENVIAR_EMAIL|Não|

## 6. Anexo
Arquivos de apoio ao entendimento do funcionamento da tarefa (manuais, instruções de trabalho, prints de telas):

|Anexo|Descrição|
|---|---|
|Nenhum anexo identificado|-|

## 7. Sumário
Arquivos utilizados ou criados no processo (planilhas, tabelas, prints, logs):

|Anexo|Tipo|Descrição|
|---|---|---|
|expenses.xlsx|Excel|Relatório de despesas baixado do iProcess Web. Fica na pasta `downloads` durante a execução, onde o robô grava o status de cada despesa. Ao final, é movido para a pasta `saida`, de onde é anexado ao Maestro e enviado por e-mail.|
|despesas_iprocess_web_AAAA-MM-DD_HH-MM-SS.log (pasta `logs`)|txt|Log de processamento da execução, descrito na seção 4.|

## 8. Histórico de Versões
|Versão|Data|Descrição das alterações|Responsável|
|---|---|---|---|
|1.0|28/10/2026|Criação do documento|[A confirmar]|
