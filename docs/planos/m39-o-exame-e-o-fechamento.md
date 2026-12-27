# M39 — O exame e o fechamento

*Era o M38 até 21/dez: a equipagem (`m38-a-equipagem.md`, ADR-0110) entrou antes, e o exame passou a ser o M39. A parte 1, as lacunas, foi feita no M38 velho, em 20/dez; o ensaio da tela da ficha e o exame vêm depois da equipagem, e o teto de cada um é revisto com a prova dos perfis.*

*Emenda de 25/dez (ADR-0114, [a nova meta](m39-a-nova-meta.md)): o exame passa a ser os ajustes da ficha, um projeto de até 5 pedidos e US$ 10, em 4/jan. O Camps Research Studio abre a v0.6: as partes 4, 5 e 8 deste plano, no que falam dele, ficam para lá. O calendário e o custo que valem são os da nova meta (§5 e §6).*

*O exame foi em 26/dez e chegou ao N3 ([relatório](../arena/m39-o-exame.md)). A tela 6 entrou no `main` na mesma noite ([plano](m39-a-tela-6.md)). Falta a parte do fechamento.*

*Emenda de 27/dez ([ADR-0119](../decisoes/0119-o-fechamento-enxuto-da-v0-5.md)): a janela das versões (§3, §5 e o passo 9) vai para a v0.6; o iPad sai da prova do M33; a semana sem reinício não se repete e leva [um pedido pequeno](m39-pedido-dos-bonecos.md); os cinco marcos fecham num lote só; e a tag sai a partir da semana de 5/jan.*

**Proposto e aprovado pelo usuário em 20/dez/2026,** com as nove decisões como recomendadas (ADR-0109). Parte do plano macro da v0.5 (§10, ADR-0101) e da emenda de 19/dez.

**Em uma frase:** o escritório faz um ensaio, a tela da ficha, e depois o exame, um cartucho novo inteiro a partir de uma página; nós fechamos as lacunas antes, medimos tudo e publicamos a v0.5.0.

**O M39 está feito quando:**
- a tela da ficha saiu do pedido à promoção pelo escritório;
- os ajustes da ficha saíram do pedido à promoção pelo escritório e passaram no gabarito, ou a versão diz em que nível parou e por quê (*emenda de 25/dez;* era o Camps Research Studio);
- o nível de autonomia está medido, com cada intervenção nossa escrita;
- as provas que ficaram do M31, do M32 e do M33 foram feitas;
- os critérios, as notas e a tag `v0.5.0` estão publicados.

## 1. O que já existe, e o que falta

Levantado no código em 20/dez (`a8834f7b`).

**Já existe:** a abertura com perguntas, a especificação, o plano, o ramo do projeto, as quatro travas, as duas classes da constituição, o teto por projeto, a homologação, a rodada de ajustes, o PR final e o gerente que pergunta pelo telefone. Nada disso rodou ainda num projeto de verdade.

**Um cartucho novo não passa hoje.** O plano macro previa autorizar o encaixe na alçada. Não basta, porque a segunda classe só cobre arquivo novo em `contracts/` e em `config/worlds/`, os manifestos e a receita do computador:

| Onde o cartucho encosta | A regra de hoje | O efeito no exame |
|---|---|---|
| `config/env/local.yaml`: o mapa e as camadas de arte que o gateway serve | primeira classe, sem exceção | **nenhum dev consegue pôr o mapa na tela** |
| `contracts/domains.json`, se o cartucho tiver eventos com o domínio dele | primeira classe, porque o arquivo já existe | nenhum evento próprio do cartucho |
| `contracts/events/office/ticket.created.v1`, se o pedido ganhar campos | primeira classe, pelo mesmo motivo | o pedido não ganha produto nem parâmetros |
| `pyproject.toml` e `uv.lock` | segunda classe | passa com a alçada; falta provar que a trava se refaz sem internet |
| `config/worlds/<novo>.yaml` | segunda classe | passa com a alçada |

**Outras três lacunas:**
- **A homologação só conhece o escritório.** Ela sobe o `office-campsverso-demo`, roda os testes da tela dele, e o gabarito roda no mesmo mundo. O cartucho novo chegaria ao PR final sem nunca ter subido lá.
- **A tela reconhece o escritório pelo quadro dos pedidos** (`isOffice`). O Research Studio não tem quadro: abriria com a tela da fazenda.
- **O `make medida` não diz o nível de autonomia,** nem conta as nossas intervenções.

**Os tetos do mundo 05 param o exame no meio:** US$ 30 no total e US$ 20 por dia, acima do teto do projeto.

## 2. Antes do exame: o nosso código

1. **O cartucho diz o próprio mapa e a própria arte.** O gateway passa a achá-los pela pasta do cartucho e pela cadeia de `extends`, e o `local.yaml` deixa de listar cada um. As fazendas e o escritório continuam abrindo iguais, com um teste que compara a lista de antes com a de depois.
2. **O pedido com `product` e `parameters`,** opcionais, no contrato do gênero `office`. Só os campos: a regra que confere os parâmetros é do exame.
3. **A homologação sobe o mundo do projeto.** O plano pode dizer o mundo de demonstração e o grupo de testes da tela. Sem dizer, vale o de hoje. Os testes do escritório continuam rodando sempre.
4. **A tela pergunta ao mundo que painel mostrar.** O cartucho declara; sem declaração, vale a regra de hoje. O painel do catálogo é do exame.
5. **O projeto no `make medida`:** o nível, as intervenções, o custo e o tempo de cada um. As que aparecem nos fatos saem sozinhas (um commit nosso no ramo, um pedido reescrito, uma troca de teto). As de fora, como reiniciar um serviço, vão numa lista escrita à mão.
6. **O ensaio do encaixe, sem modelo.** Um cartucho mínimo de mentira passa pelo caminho inteiro: a constituição com a alçada, a trava do `uv` refeita sem internet no computador do dev, a homologação e a tela. Se algo travar, descobrimos de graça.

O que **não** fazemos por eles: o mapa, o elenco, o catálogo, a regra dos parâmetros, a tela e a bíblia do cartucho.

## 3. O ensaio: a tela da ficha

O texto está em [m35-requisito-da-ficha.md](m35-requisito-da-ficha.md), e o gabarito já existe. O projeto começa pela abertura de verdade, que também fecha o M37. O passo a passo, com o que a equipagem mudou e o calendário depois do Natal, está em [m39-o-ensaio-da-tela-da-ficha.md](m39-o-ensaio-da-tela-da-ficha.md) (aprovado em 23/dez).

- **O teto:** US$ 25.
- **O que ele prova pela primeira vez:** a abertura, o plano, a permissão do App para mesclar no ramo, a homologação ao lado de três devs trabalhando e o PR final.
- **Nós acompanhamos de perto,** e cada tropeço vira um conserto antes do exame. Ajudar aqui não conta contra a versão.
- **O que olhar da prova da abertura de 20/dez:** as perguntas com opções que não são respostas, e as histórias que ninguém pediu.

Depois dele, **a janela das versões:** os modelos, os três sistemas das mãos e o build do Antigravity, com a prova da classe de cada um (ADR-0094). Só entra o que tiver um motivo. Durante o exame, nenhuma versão muda.

## 4. O exame: o Camps Research Studio

### As sete perguntas que o pedido já leva respondidas

| A pergunta | A recomendação | Por quê |
|---|---|---|
| **O gênero:** estende o `office` ou nasce um `studio`? | o cartucho `office_research` estende o `office` | o expediente, o pedido, os scripts e a tela já servem. Um gênero novo se tira de dois casos, e o segundo, o CampsCast, ainda não existe |
| **O pedido:** os campos no pedido do escritório ou uma entidade nova? | o pedido de hoje com `product` e `parameters` | pegar, fazer, entregar e aceitar já funcionam. Uma entidade nova refaria isso tudo |
| **O catálogo:** quantos dos oito produtos? | quatro, um por família: Mercado por CNAE, Comparação de concorrentes, Pesquisa de preços e Panorama de setor | as quatro vitrines do mapa ficam cheias. O quinto produto, só em dados, é a prova do gabarito |
| **O que não está no catálogo?** | a Íris recusa e diz o que existe | encaixar num parecido ou aceitar texto livre pede um modelo, e o marco zero não tem nenhum |
| **A entrega:** o arquivo ou a reunião? | só o arquivo de exemplo, marcado como exemplo, que a tela abre | a reunião de entrega é da variação B |
| **O cliente:** o papel do gerente ou um novo? | o avatar `cliente`, na cadeira do jogador | os papéis do login não mudam, e a tela já sabe assumir uma cadeira |
| **A versão do cartucho:** de onde vem? | do manifesto do cartucho, `0.1.0` | o kernel já a publica no começo da sessão |

### O que o pedido diz

Uma página em texto livre, até 6.000 letras, na janela de sempre. Leva as sete respostas, o que fica de fora (a web, o PDF de verdade, qualquer modelo dentro do estúdio) e como o proprietário vai conferir. Aponta o briefing, a planta `ra` (30 × 20) e as folhas de arte prontas. Não diz como fazer.

O rascunho saiu em 25/dez, depois do ensaio: [m39-requisito-do-research-studio.md](m39-requisito-do-research-studio.md). O proprietário o aprovou no mesmo dia, com os nomes novos das pessoas (o adendo de 25/dez da ADR-0109), e o gabarito está escrito.

### O gabarito

Escrito por nós antes de o projeto abrir, em `data/gabaritos/`, fora do git e do alcance dos devs. Confere pela tela e pelo arquivo do mundo:

- o mundo abre, com a sala, a placa da versão, a Íris, os quatro analistas e os três robôs;
- o catálogo mostra os quatro produtos, e cada formulário pede o que o produto declara;
- o parâmetro errado é recusado pelo kernel, com o motivo;
- um quinto produto, só em dados, aparece com o formulário dele;
- toda encomenda do roteiro é entregue e abre, e ninguém trabalha fora do expediente;
- cinco dias no modo máximo sem problema, e o replay de um dia com o mesmo hash;
- as fazendas e o escritório com os mesmos números.

Hoje o gabarito é só um teste da tela. A parte 1 o deixa trazer também um roteiro de Python.

### Como se mede

| O nível | Quando |
|---|---|
| **N3,** a meta | o gerente leva o plano ao telefone e responde o que o plano já diz; nós só respondemos o telefone e promovemos |
| **N2,** o mínimo | nós aprovamos o plano na tela; a integração é sozinha |
| **N1** | nós mexemos no código, no ramo ou num pedido |

Pelo telefone, o proprietário responde o que o dono de um produto responderia, e não como resolver. Se a plataforma quebrar no meio, o exame para, nós a consertamos no `main`, e o conserto conta como intervenção, com o motivo escrito.

**Quando parar:** o teto do projeto, dois consertos seguidos da homologação que falham, ou cinco dias de expediente. A versão fecha com o nível alcançado, como a v0.3 fechou com a resposta que teve.

## 5. O custo

| O quê | Teto | De onde vem |
|---|---|---|
| A parte 1 e o ensaio do encaixe | zero | nada chama modelo |
| A tela da ficha | US$ 25 | já proposto |
| A janela das versões | US$ 5 | a do M31 custou US$ 0,64 |
| O exame | US$ 80 | de 15 a 20 pedidos. O "Para todos" do M31 saiu a uns US$ 2 por dev, e aqui há pedidos maiores |
| O pedido grande do M32 | zero | o exame vale como a prova, se um pedido dele atravessar três sessões |

**O máximo do marco é US$ 110.** O `make medida` mostra a conta do ensaio antes de o exame abrir, e o teto do exame é revisto ali. Antes de cada projeto, o proprietário confere o saldo nos três provedores, e o teto total do mundo 05 sobe na tela do operador.

## 6. As provas que ficaram

| A prova | Como |
|---|---|
| **M33:** o iPhone, dois logins e o convidado | o usuário, com o roteiro do plano do M33; *o iPad saiu em 27/dez (ADR-0119)* |
| **M32:** o sono | *saiu da v0.5 em 26/dez (ADR-0116)* |
| **M32:** o pedido grande | dentro do exame |
| **M32:** a semana útil sem ninguém no terminal | *de 28/dez a 4/jan, lida pelo `make medida`; não se repete (ADR-0119)* |
| **M31:** a instalação por outra pessoa, numa máquina limpa | *foi para a v0.6 em 26/dez (ADR-0116)* |

## 7. A ordem

**Parte 1: as lacunas** (nós): feita em 20/dez; o que o ensaio do encaixe achou está no adendo da ADR-0109
1. O mapa e a arte pelo cartucho.
2. Os campos do pedido.
3. A homologação no mundo do projeto, com o roteiro de Python do gabarito.
4. O painel declarado pelo cartucho.
5. O nível e as intervenções no `make medida`.
6. O ensaio do encaixe, sem modelo.

**Parte 2: o ensaio** (o escritório, **com o seu ok e o teto**)
7. A abertura da tela da ficha, até o plano. Fecha o M37.
8. O plano aprovado, até a promoção. Fecha o M35.
9. Os consertos, e a janela das versões.

**Parte 3: o exame** (o escritório, **com o seu ok e o teto**)
10. O gabarito e a página do pedido, que você corrige.
11. O projeto, da abertura à promoção.
12. O relatório em `docs/arena/`, com o nível, a conta e cada intervenção.

**Parte 4: o fechamento** (nós)
13. As provas da §6.
14. Os soaks das quatro fazendas e do escritório, o replay e os testes da tela.
15. O `docs/aceite-v0.5.md`, as notas, o README, os prints, o `make sessoes` e a tag `v0.5.0`.

A parte 2 não depende da 1: a tela da ficha não é um cartucho. As duas podem andar juntas.

## 8. O calendário

- **O escritório só trabalha em dia útil,** das 9h às 18h. O Natal e o 1º de janeiro são feriados nele.
- **A chave da API** precisa estar renovada até 27/dez, ou os devs param no dia 31. *Feito em 26/dez: a chave nova vale até 1/jul/2027.*
- **O usuário viaja de 28 a 31/dez.** A proposta era o ensaio de 21 a 24/dez e o exame a partir de 4/jan; desde 23/dez, a abertura do ensaio é em 24/dez, os pedidos dele andam a partir de 4/jan e o exame abre em 11/jan (o adendo de 23/dez da ADR-0109). Na viagem, o Mac teria de ficar ligado em casa, e um conserto da plataforma não teria quem conferisse.

## 9. Riscos

| Risco | A resposta |
|---|---|
| **A tela é a parte mais difícil,** e o cliente toma o lugar do gerente em muitos textos dela | o ensaio é um projeto de tela, e mostra o ritmo antes |
| **Muitos pedidos mexem nos mesmos arquivos** (o `pyproject.toml`, a lista dos mapas) | o plano põe o esqueleto do cartucho num pedido só, o primeiro, e os outros dependem dele |
| **A homologação falha pelo peso dos três devs** na máquina de 6 processadores e 8 GB | o ensaio mede; se precisar, ela espera os devs pausarem |
| **Nós ajudamos demais,** e o número não diz nada | cada intervenção é escrita na hora, com o motivo |
| **O gabarito pede o que a página não diz** | cada item dele aponta a frase do pedido que o justifica |
| **O exame não acaba** | as regras de parada da §4 |

## 10. Decisões

1. **A tela da ficha abre o M38,** com US$ 25. *Recomendo:* sem ela, o exame seria a primeira vez de tudo. *A alternativa,* ir direto ao exame, economiza uns dias e mistura os defeitos da plataforma com os do escritório.
2. **Os textos da tela por língua saem da v0.5.** *Recomendo:* voltam ao `futuro.md`, como a emenda de 19/dez propôs.
3. **As seis lacunas são nossas, antes do exame.** *Recomendo:* sem as três primeiras, ele não passa. *A alternativa,* abrir a primeira classe na alçada, deixaria um dev mexer na configuração do escritório vivo.
4. **As sete respostas da §4,** como na tabela. *A que mais muda o tamanho* é a dos produtos: oito, em vez de quatro, é só mais dado, mas mais tela para conferir.
5. **O exame com US$ 80,** revisto depois do ensaio.
6. **A meta é o N3:** o gerente leva o plano ao seu telefone. *A alternativa,* o N2, é você aprovar na tela; serve como plano B no mesmo projeto.
7. **O exame a partir de 4/jan.** *A alternativa,* de 28 a 31/dez, com você só no telefone, seria a prova mais honesta do N3. Pede o Mac ligado em casa e aceita perder dias se a plataforma travar.
8. **Nenhuma versão muda durante o exame.** *Recomendo.*
9. **A instalação por outra pessoa vem por último,** e a tag espera por ela até uma semana. *Recomendo:* sem ninguém disponível, a versão sai com o item escrito como pendente.

## 11. O que fica para depois

- o trabalho de verdade do estúdio: a web, as fontes, o PDF, a planilha e os modelos nos analistas;
- os outros quatro produtos, e as variações B e C;
- o CampsCast e o gênero que ele pedir;
- a promoção pelo telefone e o N4;
- dois projetos ao mesmo tempo.

## Fontes

- O plano macro da v0.5 (§1, §10 e §12), a ADR-0101 com a emenda de 19/dez, a ADR-0106 com os adendos e a ADR-0108.
- O [briefing do Research Studio](../design/briefing-research-studio.md), os 17 quadros dele e a planta `ra` em `docs/design/cartuchos-novos`.
- O código do `a8834f7b`, lido em 20/dez: `workshop_review.py`, `homologation_docker.py`, `settings.py`, `realtime_fastapi.py`, `panels/office.ts`, `playwright.config.ts` e `medida.py`.
