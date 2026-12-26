# ADR-0118 — O escritório de cada um: o produto, a obra e a organização com endereços separados

**Status:** aceita · **Data:** 2026-12-26 · **Marco:** v0.6 (nenhum código muda com esta ADR)
**Altera:** ADR-0083 (de onde o supervisor segue, como ele lê o CI e a chave do App, que passa uma vez pela memória de um programa nosso) e ADR-0117 (completa a decisão 15, o lugar na v0.6)
**Complementa:** `docs/planos/v0.6-o-escritorio-de-cada-um.md`; ADR-0094 (as decisões 7 e 24, a organização); ADR-0116 (o instalador que é um agente)

## Contexto

O usuário perguntou, em 26/dez, se outra pessoa conseguiria baixar e usar o Campsverso como ele, e pediu um jeito de soltar o projeto do repositório dele sem perder a auto-atualização.

A pasta de onde o escritório roda é três coisas ao mesmo tempo: o produto, de onde vêm as versões; a obra, o repositório em que os devs programam; e a organização, de quem é o escritório. Num clone limpo, sem as nossas chaves, o supervisor nem sobe. A ADR-0094 já dizia que o repositório, os projetos e a identidade são dados da organização, fora do repositório público, e isso não tinha sido feito.

O usuário aprovou as catorze decisões do plano no mesmo dia, todas como recomendadas.

## Decisão

### Os três endereços

1. **O produto, a obra e a organização passam a ter endereços separados,** num arquivo da organização.
2. **O escritório segue a obra quando ela é o Campsverso ou um fork dele, e o produto nos outros casos.** A regra é nossa, e a pessoa não a configura. *Por quê:* num fork, a versão que roda precisa ter o que os devs dela fizeram.

### A organização fora do código

3. **Ela mora em `../campsverso-vivo/organizacao/<id>/`,** com o `escritorio.yaml` e a pasta `mundos/`. Nenhuma chave entra ali. O supervisor guarda as últimas 20 cópias em `versoes/`, porque fora do git ela não tem histórico.
4. **O arquivo do mundo vai inteiro para a organização,** copiado de um modelo. *Por quê:* um mundo criado não troca de mapa nem de semente, e um modelo que mudasse por baixo o quebraria. O `make conferir` avisa quando o modelo ganha uma seção. A equipe se escolhe entre os personagens que o produto traz.
5. **Os mundos 02 a 06 do escritório continuam no repositório,** como registro dos experimentos. O próximo nasce na organização.

### As versões

6. **O canal `estavel` é um ramo** que só anda quando o usuário publica uma versão, com a mesma proteção do `main`.
7. **Os outros são perguntados antes de cada troca, e o nosso troca sozinho.** O aviso aparece na tela e no telefone, e o sim é um `make atualizar`. *Por quê:* a troca põe código nosso na máquina que guarda as chaves da pessoa.
8. **No fork, a versão nova chega como um PR** do nosso `estavel` para o `main` dele. A pessoa mescla. Um conflito aparece ali, e não no escritório vivo.
9. **O CI de um repositório público é lido sem chave,** com cinco minutos entre uma pergunta e outra enquanto espera. Num repositório privado, continua pelo App.

### O GitHub da pessoa

10. **O App dela nasce de um modelo pronto,** e o nosso programa guarda a chave em `privado/`, com a permissão só dela. A ADR-0083 dizia que a chave nunca passa por uma variável do Python; aqui ela passa uma vez, porque o GitHub a entrega na resposta. Nenhum modelo a vê, e ela não vai para log nenhum. Depois disso, volta a valer a regra antiga: só o `openssl` a lê. O caminho manual fica como reserva.
11. **O escritório sem GitHub é um jeito normal de usar.** Os pedidos avulsos funcionam, e a entrega é um patch, que não entra no escritório da pessoa. Os projetos ficam desligados, e a tela diz por quê.
12. **A lista de palavras proibidas passa a ser declarada:** um caminho, ou `nenhuma`. Sem declarar, o publicador para, como hoje, e o `make conferir` e a tela avisam.

### A ordem

13. **O nosso escritório é o último a mudar,** numa noite, com o usuário, depois da prova com a organização de exemplo.
14. **A parte 1 vem antes da etapa 1 dos conectores,** para a conta da pessoa já nascer na organização. As partes 2 e 3 vêm antes da etapa 4, a instalação com uma conta. Nada começa antes da tag da v0.5.

## Alternativas

- **Só um fork para cada pessoa, como está.** Ela teria de trocar o App e o repositório dentro de um arquivo do código, e cada versão nossa poderia dar conflito ali.
- **Pedaços da organização por cima do mundo do produto.** Menos texto para a pessoa, mas uma mudança nossa mexeria num mundo que já vive.
- **Seguir as tags, e não um ramo.** O supervisor já segue um ramo; uma tag pediria outro caminho e daria o mesmo resultado.
- **Todos no `main`.** Foram mais de 460 commits em 30 dias: os outros trocariam de versão o dia todo.
- **Um App nosso, público, para todos.** Uma chave só daria acesso ao repositório de todo mundo, e alguém teria de guardá-la num servidor.

## Consequências

- Outra pessoa sobe o escritório vivo sem tocar no código, e a auto-atualização continua a mesma por dentro.
- Publicar uma versão ganha um passo: mover o `estavel`.
- Um arquivo fora do git não muda junto com o código: ele ganha um número de versão, os testes leem um exemplo de cada versão publicada, e a prova na cópia recusa a versão que não o lê.
- A obra num repositório que não é o Campsverso continua por fazer, num marco próprio. Os textos dos devs, os testes, a lista do que eles não podem mudar e a homologação supõem este repositório.
