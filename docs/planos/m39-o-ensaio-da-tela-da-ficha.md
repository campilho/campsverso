# M39, parte 2 — O ensaio: a tela da ficha

**Proposto e aprovado pelo usuário em 23/dez/2026,** com as cinco decisões como recomendadas (o adendo de 23/dez da ADR-0109). É a parte 2 do [plano do M39](m39-o-exame-e-o-fechamento.md) (§3 e os passos 7 a 9 da §7), com o que a equipagem do M38 mudou. O requisito é o rascunho de [m35-requisito-da-ficha.md](m35-requisito-da-ficha.md).

**Em uma frase:** o escritório vivo faz o primeiro projeto de verdade, a tela da ficha, da abertura à promoção; nós olhamos cada passo de perto, consertamos o que tropeçar antes do exame e escrevemos a conta.

**O ensaio está feito quando:**
- a tela da ficha foi aberta em texto livre, virou especificação e plano, e cada pedido do plano entrou no ramo `projeto/ficha-na-tela` pelas quatro travas;
- a homologação passou com o gabarito, e o PR final chegou ao `main` pelo clique do proprietário;
- o proprietário conferiu a tela no escritório vivo, como o requisito diz;
- o relatório em `docs/arena/m39-o-ensaio.md` traz o nível alcançado, a conta, o tempo e cada ajuda nossa, com o motivo;
- os consertos que ele pediu estão no `main`, antes da janela das versões.

Com isso fecham também a abertura de verdade do M37 e o primeiro projeto do M35.

## 1. O que já existe

- **O escritório vivo** roda o mundo 06 desde 22/dez, com o login e a rede de casa: o Tiago, o Rafael, a Lívia, a Mei e o gerente de mente, que decide com o Fable 5.2.
- **A mecânica inteira** do M35 e do M37 já existe: a janela "Projeto", a reunião de abertura com até cinco perguntas, a especificação, o teto com a sugestão, o plano, o ramo, as quatro travas, a homologação, o gabarito no fim e o PR final. Até hoje, só rodou com o dev-script, nas fitas e nas provas.
- **O gabarito** está em `data/gabaritos/ficha-na-tela`, fora do git, escrito em 19/dez a partir do rascunho.

**O que mudou desde o rascunho (19/dez):**
- **Quem planeja é o Rafael,** com o perfil de planejar (o GPT-6.3 Astra, esforço alto), e não o Tiago. O mundo 06 dá a função `planejar` só a ele.
- **A tela vai para o Tiago e para a Lívia:** só os dois têm a função `tela`. A Mei e o Rafael pegam o que for só `programar`.
- **A ficha ganhou o esforço das mãos e o perfil de planejar** (`hands.plan`). O rascunho fala só do "sistema das mãos (e o modelo delas)".
- **São quatro devs, e não três,** cada um com o seu contêiner, na máquina de 8 GB que também sobe a homologação.

## 2. Antes de abrir, sem custo

*A nossa parte foi feita em 23/dez, à noite. O gabarito, com a conferência das mãos inteiras, rodou na ponta do `main` (`b69fe8d8`) e falhou só onde devia: o botão "Ver a ficha do Tiago" ainda não existe. A preparação e os testes da tela do escritório passaram antes dele, e a volta inteira levou 485 s com o escritório vivo ligado. A imagem `:atual` é a `5ad5355b3576`, com o Chromium. O mundo 06 tinha gastado US$ 0,21, sem nenhum pedido. O requisito já tem as três correções.*

**Nós:**
1. **O gabarito no código de hoje.** Roda o `make ensaio-homologacao FINAL=1 SAIR=1` na ponta do `main`, fora de uma troca de versão. Ele tem de falhar só porque a janela da ficha ainda não existe. Se falhar por outra coisa (o elenco novo, uma ficha que mudou), o conserto é nosso, antes de abrir.
2. **O gabarito acompanha o texto corrigido.** Cada nome entre aspas do requisito final está no gabarito, e cada item do gabarito aponta uma frase do requisito.
3. **A imagem do computador com o Chromium** é a `:atual` na máquina do escritório vivo, porque a homologação precisa dela.
4. **A conta de antes:** um `make medida` do mundo 06, para o relatório separar o que o ensaio gastou.

**O usuário:**
5. **Corrige o requisito** (as três mudanças da §8, decisão 2).
6. **Olha a página do GitHub App** (só olhar, sem mudar nada): o "Contents" e o "Pull requests" têm de estar em "Read and write". A mesclagem no ramo do projeto usa a mesma chamada da mesclagem de um PR, e ninguém conferiu isso fora do GitHub falso dos testes (a ADR-0106).
7. **Cria um convidado e um jogador** com o `make pessoa`, para a conferência final por papel. A senha é sua, no terminal.
8. **Confere os saldos** na Anthropic, na OpenAI, no Google e na DeepSeek. A chave da Anthropic precisa estar renovada até 27/dez.

## 3. O caminho

1. **A abertura.** Você entra no escritório vivo como o Camps, abre a janela "Projeto" e cola o requisito corrigido. Até o teto existir, a abertura tem US$ 2.
2. **A reunião.** Os quatro devs leem e perguntam o que falta, no máximo cinco perguntas. Elas chegam juntas na tela e no telefone. Você escolhe uma opção, escreve, diz "Decidam vocês" ou pula.
3. **A especificação e o teto.** Sai a especificação, com histórias e critérios, e o teto sugerido. Você põe US$ 25 (ou o que a sugestão justificar).
4. **O plano.** O Rafael escreve o `plano.yaml` no ramo do projeto, com o perfil de planejar. O revisor o lê.
5. **A aprovação.** O gerente leva o plano ao seu telefone, que é o caminho do N3. Enquanto isso, eu leio a especificação e o plano e te digo o que olhar antes de aprovar: as histórias que ninguém pediu e as perguntas com opções que não são respostas, os dois defeitos da prova de 20/dez.
6. **Os pedidos.** Eles nascem do plano, em fila pelas dependências, e cada dev pega os da função dele. Cada entrega passa pelas quatro travas (o CI, a constituição, o revisor sem achado grave e o aceite do gerente) e entra sozinha no ramo.
7. **A homologação** sobe cada ponta nova do ramo num contêiner sem internet, roda os testes da tela e manda a foto ao telefone. A ponta que falha abre um pedido de conserto, até dois seguidos.
8. **O fim.** Com todos os pedidos dentro, o gabarito roda. Passou: o publicador abre o PR final do ramo para o `main`, com o relatório e as fotos.
9. **A promoção.** Você mescla o PR. O supervisor troca o escritório vivo, e você confere a tela no Mac, no celular e por papel, como o requisito diz.

## 4. O que olhamos

| Onde | O que anotar |
|---|---|
| a abertura | as perguntas (quantas, se cada uma era necessária, se as opções são respostas), o tempo até a especificação e o custo |
| o plano | quantos pedidos, se cada história do requisito tem um, as histórias a mais, as funções e as dependências |
| cada pedido | o dev, as mãos e o perfil, as sessões, as devoluções, as travas e as reflexões, os achados do revisor, as decisões do gerente, o custo e o tempo |
| a mesclagem | se o App mescla no ramo; se não, o erro exato |
| a homologação | o tempo de cada volta, os consertos, e a memória livre da máquina com os quatro devs trabalhando |
| o FOS 9000 | se algum dev perguntou, e se a resposta serviu: é o uso de verdade que falta no M36 |
| o telefone | cada ligação, e o que você respondeu |

**Toda ajuda nossa** vai na hora para `docs/arena/intervencoes.yaml`, com o motivo. Aqui ajudar não conta contra a versão, mas o número tem de estar certo, porque é ele que prevê o exame.

## 5. Quando paramos, e como consertamos

**O ensaio para** no teto do projeto, em dois consertos seguidos da homologação que falham, ou em três dias de expediente.

**Um conserto da plataforma** vai para o `main`, com o `make check` e o seu ok para o push, fora de uma volta da homologação. O supervisor troca o vivo como sempre e espera a homologação acabar. Um conserto no ramo do projeto, feito por nós, é ajuda no código e fica escrito como tal.

## 6. O calendário

| Dia | O quê |
|---|---|
| qui 24/dez | os passos 1 a 4 da §2 de manhã, e a abertura até o plano |
| sex 25/dez | Natal: o escritório não abre |
| 26 e 27/dez | fim de semana; a chave renovada até o dia 27 |
| 28 a 31/dez | a viagem: o plano espera a aprovação, e nada do projeto gasta |
| seg 4/jan | a aprovação do plano, e os pedidos |
| 4 a 6/jan | os pedidos, a homologação e a promoção (o máximo são três dias) |
| 7 e 8/jan | os consertos, o relatório e a janela das versões |
| seg 11/jan | o exame abre |

O plano parado não gasta: a pergunta ao proprietário não vence, e nenhum pedido nasce antes da aprovação. Se o gerente ligar durante a viagem, é só não responder.

## 7. O custo

| O quê | Teto |
|---|---|
| os passos antes de abrir | zero |
| a abertura, até o teto existir | US$ 2 |
| o projeto, com a abertura dentro | US$ 25 |

**A conta por cima:** de quatro a seis pedidos, de US$ 1 a US$ 3 cada (a sessão mais cara da prova dos perfis custou US$ 0,55, e um pedido pode levar várias); o plano pelo Astra, menos de US$ 1; o revisor, uns 5 centavos por entrega; e umas dez decisões do gerente, uns US$ 0,60. Os tetos do mundo 06 (US$ 5 por pedido, US$ 30 por dia e US$ 150 no total) ficam como estão.

## 8. Decisões

1. **O calendário da §6:** a abertura em 24/dez, o plano parado na viagem, os pedidos a partir de 4/jan e o exame em 11/jan, e não em 4/jan. *Recomendo:* a abertura custa pouco e já mostra o que consertar; o resto pede alguém olhando. *A alternativa,* deixar os pedidos andarem de 28 a 31/dez com você só no telefone, é mais perto do N3, mas um conserto da plataforma ficaria parado até você voltar.
2. **As três correções do requisito.** *Recomendo:*
   - na aba "A ficha", trocar "o sistema das mãos (e o modelo delas, se houver)" por "as mãos: o sistema, o modelo e o esforço, e o perfil de planejar, se houver";
   - responder o "fora do expediente": **não**, o projeto anda só das 9h às 18h dos dias úteis, como o resto do escritório;
   - manter o teto de US$ 25.

   O gabarito ganha a conferência das mãos. Os nomes entre aspas não mudam.
3. **O plano vai ao seu telefone pelo gerente (o caminho do N3),** e eu leio o plano ao mesmo tempo. *Recomendo:* é o caminho que o exame vai usar, e o ensaio serve para prová-lo. *A alternativa,* aprovar direto na tela (o N2), é mais simples, mas deixa o telefone sem prova até o exame.
4. **Os consertos da plataforma vão ao `main` no meio do ensaio,** cada push com o seu ok. *Recomendo:* o ensaio existe para achar esses defeitos, e o exame tem de começar com eles consertados. *A alternativa,* juntar tudo para depois, deixaria o ensaio parado no primeiro tropeço.
5. **O relatório é um só,** em `docs/arena/m39-o-ensaio.md`, e o "Como ficou" do M35 e do M37 aponta para ele. *Recomendo:* foi um projeto só, e ele fecha os dois marcos.

## 9. Riscos

| Risco | A resposta |
|---|---|
| **O App não consegue mesclar no ramo** | você olha a permissão antes; se falhar mesmo assim, o erro fica no pedido e consertamos no publicador |
| **A homologação pesa demais** ao lado dos quatro devs | medimos a memória livre; se faltar, ela espera os devs pausarem, como o plano do M39 previu |
| **O plano traz o que ninguém pediu** | eu leio antes de você aprovar, e a rodada de ajustes corrige depois |
| **A tela pede o que o servidor não dá** | o requisito manda perguntar antes; a pergunta chega ao seu telefone |
| **O gabarito pede o que o texto não diz** | o passo 2 da §2 confere frase por frase |
| **A chave vence na viagem** | ela é renovada até 27/dez, e o plano parado não gasta |

## Fontes

- O [plano do M39](m39-o-exame-e-o-fechamento.md) (§3, §5, §7 e §8) e a ADR-0109.
- O [plano do M35](m35-o-projeto.md) (§7 e §8), a ADR-0106 com os adendos de 19/dez (a mesclagem, a homologação e o gabarito) e o [rascunho do requisito](m35-requisito-da-ficha.md).
- O [plano do M37](m37-a-reuniao-e-a-meta.md) (§4 e §6) e a [prova da abertura](../arena/m37-a-abertura.md).
- O [plano do M38](m38-a-equipagem.md) (§15) e a [prova dos perfis](../arena/m38-os-perfis.md).
- O mundo `config/worlds/office-campsverso-06.yaml`, as fichas em `cartridges/office_campsverso/fichas/` e o estado do supervisor, lidos em 23/dez.
