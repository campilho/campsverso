# M34 — A ficha

**Aprovado pelo usuário em 16/dez/2026,** com as nove decisões como recomendadas (ADR-0105).

*O M34 está feito (16/dez), menos o convocar, que o usuário levou ao M35: o "Como ficou" na §13.*

**Em uma frase:** cada pessoa do mundo ganha uma ficha, um dado só, feito à mão: quem ela é, o trabalho, o que pode fazer, os limites e, no gerente, a alçada. O kernel faz valer as permissões da ficha para qualquer cartucho, e o gerente de mente passa a decidir sozinho duas coisas: pausar um dev em laço e convocar um dev dentro da janela.

**O M34 está feito quando** (o plano macro, §1 e §5):
- a ficha de cada pessoa do escritório (o Tiago, o Kenji, a Lívia, o Camps e o vigia) é o único lugar do nome, do artigo, do papel, do cartão, da mente, das mãos, das permissões e dos limites dela;
- o kernel recusa a ação que a ficha não permite, com o motivo, para qualquer cartucho: **o gerente pausa um dev em laço, e um dev não pausa outro;**
- a mente do gerente pode pausar e convocar dentro da alçada, e o kernel recusa a ela o que a alçada não dá (aceitar, arquivar, escrever pedidos);
- o gateway serve a ficha, as instruções que o modelo recebe de fato e as memórias, com a guarda dos papéis do M33. A tela é o primeiro projeto do escritório, no M35.

## O que o levantamento mostrou

### Uma pessoa, hoje, está em oito lugares

| O quê | Onde |
|---|---|
| o nome, o artigo e o papel (`dev`, `gerente`, `vigia`) | o elenco do cenário (`escritorio.yaml`, linhas 62 a 99) |
| o nome de novo | o `codehost.names` do arquivo do mundo, que o telefone também usa |
| o nome e o artigo de novo | a tradução do cenário (`locale/pt-BR.json`: `choices.assignee` e `articles`) |
| o retrato | o `art.json` do cenário (o recorte e a coluna em `retratos.png`) |
| o cartão | `mind/.../data/tiago.md` e os outros, de 465 a 592 bytes |
| a mente e as mãos (o modelo, o esforço, o sistema) | a seção `minds:` de cada arquivo de mundo |
| as cotas | o `office.yaml` do gênero, iguais para todos os devs |
| os limites da sessão (80 voltas, US$ 4, 45 minutos) | fixos no código (`HandsLimits`, `libs/ports`) |

**Dois arquivos se chamam `gerente.md`:** o cartão do Camps, no cenário, e as instruções da sessão do gerente, no gênero.

### O que cada um pode, hoje

- **Por papel, no cartucho:** cada ação do escritório declara o papel (`OfficeAction.role`), e a validação recusa com `not_allowed` quando o atributo `papel` do avatar é outro. São 10 ações do gerente, 9 do dev e 2 de qualquer um.
- **O kernel não confere nada por avatar,** além de quem pode assumi-lo (`AvatarDef.controllers`) e dos fatores de tempo dos traços (`AvatarTraits`, que o código já chama de "a ficha", da ADR-0072).
- **O que preocupa:** a conferência é pelo avatar, e não por quem o controla. A mente do gerente só propõe responder e ligar porque o código dela é assim; para o kernel, ela poderia aceitar, arquivar e escrever pedidos, como o humano.

### A alçada, hoje

Não existe como conceito. A mente do gerente (`manager_mind.py`, o Sonnet 5.5 com esforço baixo) tem duas ferramentas, `responder_mao` e `ligar`, e a regra "na dúvida, ligue" está em prosa. A resposta só vale se o trecho citado estiver no pedido.

### As memórias e as instruções

- **As memórias** ficam num SQLite por avatar, do lado das mentes. A projeção do mundo guarda as 20 últimas anotações e as crenças com a confiança; os episódios nunca saem do arquivo. Nenhuma rota as serve: só o estado ao vivo, na visão do operador.
- **As instruções** são montadas na mente (`office_mind.py`): o cartão, as notas do gênero (uns 10,6 KB em cinco arquivos) e a parte de cada momento (a sessão, as mãos, a conversa). O gateway não tem como montá-las sem importar o código da mente (o princípio 1).

## 1. A ficha

**Um arquivo por pessoa, no cenário:** `cartridges/office_campsverso/fichas/<id>.yaml`, com o schema em `contracts/common/ficha.v1.schema.json` (a fonte da verdade, como os eventos) e um leitor puro em `libs/cartridge-api`, que o cartucho, as mentes e o gateway usam.

```yaml
id: tiago
quem:
  nome: Tiago
  artigo: o
  retrato: tiago        # o avatar no art.json do cenário
  cartao: |
    Você é o Tiago, dev do escritório do Campsverso...
trabalho:
  papel: dev            # o papel do gênero: dev, gerente ou vigia
  funcoes: [programar]  # os papéis na equipe (§4)
  mente: { modelo: claude-opus-5-5, esforco: medium, memoria: true }
  maos: { sistema: claude_code }
permissoes:             # por tipo de controlador; replay recebe a união
  llm: [papel]          # "papel" = as ações do papel no gênero
  script: [papel]
limites:                # sobre o padrão do gênero
  sessao: { voltas: 80, usd: 4.0, minutos: 45 }
  maos: { por_hora: 3, por_dia: 8 }
plantao: { ao_entrar_o_gerente: true }
```

- **O que sai de outros lugares:** o elenco passa a listar só os ids e a posição (o resto vem da ficha); o `codehost.names` e as escolhas da tradução passam a vir da ficha; o cartão sai do `.md` para a ficha. O `gerente.md` do gênero vira `gerente-sessao.md`.
- **A mente e as mãos:** a ficha tem o padrão, e o arquivo do mundo pode trocar (o sandbox com o dev-script, uma prova com outro modelo), como hoje. A ordem: o mundo, depois a ficha.
- **Os mundos antigos continuam subindo:** o 02 e o 03 não têm nada novo para ler; o que mudou é de onde vêm o nome e o cartão, e o resultado é o mesmo. Um teste confere, fato por fato, que o demo produz o mesmo arquivo antes e depois.
- **As fichas entram na constituição** ("nunca pela oficina", plano macro §7): o dev não muda a própria ficha nem a de outro.

## 2. As permissões no kernel

- **Genéricas, nos traços do avatar:** `AvatarTraits.permissions`, um mapa do tipo de controlador (`human`, `llm`, `script`, `replay`) para as ações que ele pode propor. Sem o mapa, tudo, como hoje: as fazendas não mudam.
- **O kernel confere antes da validação da ação** (`_validate`, `core.py`): a ação fora da lista do controlador de agora sai recusada com `not_permitted` e o detalhe ("a ficha do gerente não dá aceitar ao llm"). As ações de corpo do kernel (andar, esperar, falar) não entram na lista.
- **O `replay` recebe a união** das permissões do avatar: um dia gravado antes do M34, com o humano aceitando um pedido, ainda se repete igual.
- **Os papéis do gênero viram dado:** o `office.yaml` ganha a tabela `roles:` com as ações de cada papel, e a ficha diz `papel` para "as ações do meu papel", mais ou menos alguma. O `OfficeAction.role` sai do código; o cartucho monta as permissões de cada avatar a partir da ficha e da tabela.
- **Um mundo retomado lê a ficha nova:** os traços já vêm da definição do cartucho a cada subida (`World.traits`), e não do snapshot. Um teste confere que continua assim.

## 3. A alçada do gerente

A alçada é a tabela do plano macro (§7), como dado na ficha do gerente: o que ele decide sozinho, o que leva ao proprietário pelo telefone e o que nunca faz.

- **"Sozinho"** vira as permissões do `llm` na ficha do gerente: responder uma mão, ligar, pausar um dev em laço e convocar um dev dentro da janela. O humano que assume o gerente continua com todas as ações do papel.
- **"Pelo telefone"** e **"nunca"** não entram nas permissões do `llm`: o kernel recusa. A lista vai inteira para as instruções do gerente, para ele saber quando ligar.
- **No M34, duas decisões novas da mente do gerente:**
  - **pausar um dev em laço:** quando o detector do M32 publica a trava de um pedido (`ticket.stuck`) e a reflexão do dev não a resolveu, o gerente pede a pausa (a mesma ação do "Pausar a sessão" da tela), e o pedido vai para "Travado" quando a sessão fecha;
  - **convocar um dev dentro da janela:** fora do expediente, quando há uma mão que só o dev responde, dentro das horas do plantão (`on_call`).
- **As decisões do projeto** (aprovar o plano, aceitar no ramo do projeto, tirar da trava) e **o gerente de dois andares** (o Fable 5.2 para decidir) ficam no M35, com a prova de conformidade e o preço do dia.

## 4. Os papéis na equipe e os limites

- **Os papéis na equipe** (`funcoes`): um catálogo no gênero (`planejar`, `programar`, `testar`, `tela`), cada um com um texto curto de instruções, que entra nas instruções da sessão de quem o tem. O "Para quem" da prancheta continua igual; a fila por papel chega com o plano do projeto, no M35.
- **Os limites saem do código para a ficha:** os da sessão das mãos (as voltas, o gasto e os minutos) e as cotas (as mãos por hora e por dia, as sessões e as reflexões por pedido), com o padrão do gênero quando a ficha não diz. Nenhum número muda no M34.
- **O teto de gasto continua do mundo;** o teto por projeto é do M35.

## 5. As rotas da ficha

O gateway serve, com a guarda dos papéis do M33:

| Rota | O que | Quem vê |
|---|---|---|
| `/fichas` e `/fichas/<id>` | a ficha, sem o que não é de mostrar | todos os papéis |
| `/fichas/<id>/instrucoes` | o texto que o modelo recebe de fato, montado | o proprietário, o operador e o jogador |
| `/fichas/<id>/memorias` | os episódios, as anotações e as crenças, com a confiança e a última revisão | só o proprietário e o operador (as memórias guardam o que o usuário respondeu pelo telefone) |

- **As instruções vêm da própria mente:** ao subir e a cada troca do texto, a mente publica um fato com o texto montado e o hash dele, e o gateway guarda o último. Assim a tela mostra o que o modelo recebe, e não uma cópia montada de outro jeito.
- **As memórias vêm por pergunta e resposta no NATS:** o gateway pergunta à mente pelo assunto dela, com um contrato em `contracts/live/`, e a permissão do NATS diz quem pode perguntar. O gateway não abre o SQLite de outro serviço.
- **A memória própria de cada harness** fica de fora (`futuro.md`).

## 6. Quem faz o quê

| Quem | O quê |
|---|---|
| **Nós** | tudo do M34 |
| **O usuário** | as fichas, para ler e corrigir (são textos dele: o cartão e a alçada), e a decisão dos papéis na equipe (decisão 6) |
| **O escritório** | nada: a tela da ficha é o primeiro projeto, no M35 |

## 7. Ordem do trabalho

Cada passo é um commit com o `check-rapido` verde; os pushes ficam no fim de cada parte, com o ok do usuário e o `make check` completo.

**Parte 1: a ficha como dado, sem mudar o comportamento**
0. A ADR-0105, com as decisões aprovadas.
1. O schema da ficha em `contracts/`, o leitor em `libs/cartridge-api` e as cinco fichas, escritas do que está hoje nos oito lugares.
2. O elenco, o `codehost.names`, a tradução e o cartão lidos da ficha; o `gerente.md` do gênero com o nome novo.
3. A mente e as mãos: a ficha como padrão, o mundo por cima; o teste de que o demo produz o mesmo arquivo.

**Parte 2: as permissões**
4. `AvatarTraits.permissions` e a conferência no kernel, com o `not_permitted`; os testes de propriedade (nenhuma sequência de propostas faz passar uma ação fora da lista; o `replay` repete um dia antigo).
5. A tabela `roles:` no `office.yaml`, as permissões montadas pelo cartucho, e o `OfficeAction.role` fora do código.
6. O teste do critério: um dev propõe a pausa de outro e é recusado; a mente do gerente propõe aceitar e é recusada.

**Parte 3: a alçada**
7. A alçada na ficha do gerente, nas permissões do `llm` e nas instruções.
8. As ferramentas `pausar` e `convocar` na mente do gerente, com a fita; o teste do critério: o gerente pausa um dev em laço num roteiro do testkit.

**Parte 4: os papéis na equipe e os limites**
9. O catálogo das funções e as instruções de cada uma na sessão.
10. Os limites da sessão e as cotas lidos da ficha, com o padrão do gênero.

**Parte 5: as rotas**
11. O fato das instruções, publicado pela mente, e a rota.
12. A pergunta das memórias pelo NATS, com o contrato e a permissão do assunto, e a rota.
13. A guarda dos papéis nas três rotas, com os testes do gateway.

**O fechamento:** o "Como ficou" na ADR-0105 e neste plano, o diário, o `CLAUDE.md`, o README, o `make sessoes MARCO=M34` e o print do marco (as rotas no navegador, já que a tela é do M35).

## 8. Testes do marco

- **Unidade:** o leitor da ficha (o schema nos dois validadores, como os eventos; a ficha sem um campo usa o padrão do gênero); as permissões montadas do papel e da ficha.
- **Propriedade (`hypothesis`):** para qualquer sequência de propostas de quaisquer controladores, o kernel só aceita a ação que está nas permissões do controlador da hora; o `replay` aceita a união.
- **Determinismo:** o demo do escritório produz o mesmo arquivo, fato por fato, antes e depois da parte 1; um dia gravado antes do M34 se repete igual (`make replay`).
- **O critério:** o dev não pausa outro dev; a mente do gerente pausa um dev em laço (pelo roteiro e pela fita); a mente do gerente não aceita, não arquiva e não escreve pedidos.
- **O gateway:** o convidado não vê as instruções nem as memórias; o jogador não vê as memórias; o proprietário vê tudo.

## 9. Custo

**Quase nenhum.** Uma fita nova da mente do gerente com as duas ferramentas (`make fita CARTUCHO=office_campsverso`), pelo Sonnet 5.5 com esforço baixo: menos de US$ 1, com o seu ok antes. O resto é nosso, sem API.

## 10. Decisões

1. **A ficha num arquivo por pessoa, no cenário, com o schema em `contracts/`.** *Recomendo:* é "um dado por pessoa, feito à mão" do plano macro, num lugar que as mentes, o kernel e o gateway leem sem se conhecerem (o schema é o contrato entre eles). *Na alternativa, a ficha no arquivo do mundo:* cada mundo teria a sua cópia das pessoas, e o 03 e o 04 já divergiriam.
2. **A mente e as mãos: a ficha dá o padrão, e o mundo pode trocar.** *Recomendo:* o sandbox, as provas e a arena continuam escolhendo o modelo pelo mundo. *Na alternativa, só a ficha:* mais simples, mas cada prova pediria uma ficha nova.
3. **As permissões no kernel, por tipo de controlador.** *Recomendo:* é o "o kernel recusa o resto" do critério, vale para qualquer cartucho, e fecha a porta que existe hoje (a mente do gerente com as ações do humano). *Na alternativa, só no cartucho, como hoje:* menos mudança, mas outro cartucho teria de repetir a regra, e um controlador novo passaria por cima.
4. **Os papéis do gênero como dado, e o `OfficeAction.role` fora do código.** *Recomendo:* uma regra só, num lugar só. *Na alternativa, as duas conferências juntas:* uma defesa a mais, mas duas fontes da mesma regra, que um dia divergem.
5. **A alçada no M34 só com as duas decisões do critério** (pausar o dev em laço e convocar dentro da janela), e a tabela inteira como dado. *Recomendo:* as decisões do projeto pedem o projeto (M35) e o modelo mais forte, com a prova de conformidade. *Na alternativa, a alçada inteira agora:* o gerente aprovaria planos que ainda não existem.
6. **Os papéis na equipe: o catálogo e o mecanismo agora, e os três devs com `programar` até o M35.** *Recomendo:* especializar só onde o gargalo foi medido (ADR-0073); no M35, quem planeja ganha `planejar` (eu proporia o Tiago, pelo Opus e pelo Claude Code). *Na alternativa, as funções já distribuídas:* o Tiago planejar, o Kenji programar e testar, a Lívia cuidar da tela, sem medida que diga se paga.
7. **As instruções publicadas pela mente, como fato, e as memórias por pergunta e resposta no NATS.** *Recomendo:* o gateway não importa o código da mente nem abre o banco de outro serviço (o princípio 1), e a permissão do assunto decide quem pergunta (o princípio 5). *Na alternativa, o gateway lendo o SQLite das memórias:* mais rápido de fazer, mas acopla o gateway ao esquema do banco da mente.
8. **Quem vê o quê:** a ficha para todos; as instruções para o proprietário, o operador e o jogador; as memórias só para o proprietário e o operador. *Recomendo:* é o que o plano macro (§5) pede para as memórias, e as instruções não têm segredo (a regra oculta nunca entra nelas, princípio 5). *Na alternativa, as instruções só para o operador:* mais fechado, mas o jogador que gerencia o escritório não veria o que o dev recebe.
9. **O registro numa ADR-0105.**

## 11. Riscos

- **O replay de um dia antigo:** se a união das permissões deixar passar algo que o dia gravado não tinha, o replay não percebe; se faltar algo, ele diverge. O teste do `make replay` num dia de dezembro do mundo 04 diz.
- **A troca no escritório vivo:** a versão nova sobe com as fichas no mundo 04 retomado. Se uma ficha tiver um erro, o kernel recusa subir, e a fumaça do supervisor segura a troca antes de chegar ao vivo.
- **A mente do gerente pausando demais:** um falso positivo do detector vira uma pausa. A pausa só vale depois da reflexão do dev, cada pausa vira um fato com o motivo, e o `make travas` as conta; se passar de uma por dia, a gente revê o limiar.
- **A ficha inchar:** o cartão continua curto (até uns 600 bytes), e as instruções do gênero ficam fora da ficha.

## 12. O que fica para depois

- a tela da ficha (o primeiro projeto, M35);
- as decisões do projeto na alçada e o gerente de dois andares (M35);
- o teto por projeto (M35);
- o editor de personagens (fora da v0.5, a regra 5 do plano macro);
- a memória própria de cada harness (`futuro.md`).

## Fontes

Nada de fora muda no M34: nenhuma dependência nova e nenhuma versão trocada. As fontes são as do projeto: o plano macro da v0.5 (§5 e §7), as ADRs 0072 (os traços, "a ficha" do kernel), 0073 (especializar onde o gargalo foi medido), 0098 (o gerente de mente), 0101 (decisões 4, 6 e 10), 0103 (o detector e os freios) e 0104 (os papéis das pessoas).

## 13. Como ficou (16/dez, o fechamento)

**O M34 está feito, menos o convocar.** O "pronto quando" do começo:
- **as cinco fichas** são o único lugar da pessoa, e o kernel recusa com `not_permitted` o que a ficha não dá, para qualquer cartucho, com o teste de propriedade;
- **o dev não pausa outro dev,** e **a mente do gerente pausa um dev em laço** (o roteiro `laco.py` e a fita `gerente-laco`), sem aceitar, devolver, arquivar nem escrever pedidos;
- **as rotas da ficha** estão no gateway, com a guarda dos papéis; as instruções vêm da própria mente, como fato, e as memórias, por pergunta e resposta no NATS.

**O convocar foi para o M35,** por decisão do usuário: fora do expediente, o gerente está fora da sala, e o kernel recusa a ação de um avatar ausente. A permissão já está na ficha.

**O gatilho do laço** é o pedido que travou duas vezes, contando as reflexões (§3 pedia "depois da trava e da reflexão"): assim, a mente não perde o laço quando o dev reflete antes de ela olhar.

**O replay** foi trocado pelo mesmo dia do escritório de teste antes e depois do M34, que deu os mesmos 11.584 fatos. Os dias do mundo 04 foram gravados por versões com as mudanças do M33 no kernel, e a diferença viria delas (a §11 e a ADR-0105).

**O custo:** US$ 0,016 de API, as três fitas do gerente (a §9 previa menos de US$ 1). O Claude Code: 106 minutos ativos em 5 turnos (`make sessoes`).

O resto está no "Como ficou" da ADR-0105.
