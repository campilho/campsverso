# ADR-0101 — Decisões do plano macro da v0.5 (o escritório que trabalha sozinho)

**Status:** aceita · **Data:** 2026-12-07 · **Marco:** antes do M31
**Complementa:** `docs/planos/v0.5-macro.md`; ADR-0077 (o plano macro da v0.4); ADR-0094 (a organização e o Oráculo); ADR-0096 (o computador do dev); ADR-0100 (a robustez depois da v0.4.0)
**Revê:** ADR-0064, decisão 3 (a v0.5 era o estúdio do podcast); ADR-0083 (só o humano mescla: continua valendo no `main`); ADR-0050 e ADR-0051 (as visões sem login e a mesma pessoa nas duas); ADR-0095 (tudo em `127.0.0.1`); ADR-0098 (o gerente de mente só responde pelo quadro ou liga); ADR-0080 e ADR-0089 (a sessão que não chega ao fim larga o pedido)

## Contexto

A v0.4 fechou em 6/dez com a tag `v0.4.0` (ADR-0099), e os três consertos de robustez entraram no mesmo dia (ADR-0100). O escritório construiu as próprias ferramentas pedido a pedido: os PRs #1 a #13, pequenos, com o plano sempre nosso e só o usuário mesclando.

A ADR-0064 punha o estúdio do podcast na v0.5. Na conversa de 6 e 7/dez, o usuário mudou o rumo:
- a v0.5 continua sendo o escritório, mais robusto e mais autônomo, até trabalhar sozinho por dias num projeto maior;
- o CampsCast e o Camps Research Studio viram cartuchos da v0.6 ou da v0.7, feitos pelo escritório da v0.5;
- a medida da versão é uma capacidade, e não um tempo nem um custo: entregar um pacote novo do mundo a partir de um requisito macro.

O plano passou por três rodadas. Da ordem de oito itens que o usuário propôs, saíram o instalador de telas e os editores de mapas e de personagens, e o analista de segurança ficou para depois. Entraram o pedido que continua, o Mac que dorme, o teto por projeto, a alçada do gerente e os ambientes.

O levantamento no código, feito em 7/dez, sustenta as decisões:
- **a sessão que acaba sem entrega nem pergunta larga o pedido:** a mente o marca como falho na memória do processo, e só a queda do computador do dev espera e tenta de novo;
- **não há login:** o gateway escuta só em `127.0.0.1`, a visão do operador se escolhe no endereço, e toda tela é o mesmo controlador (`human/camps-browser`);
- **o segundo `possess` de um humano troca o controlador sem recusa;**
- **a constituição do PR do dev tem `contracts/` e `config/` inteiros,** e um cartucho novo se registra nos dois. Ela ainda não cobre o supervisor, a central do telefone, o gateway, o cercado, a porta das mãos, a alfândega, `tools/computador` nem os manifestos e as travas das dependências;
- **o código que o escritório escreve roda no Mac quando é promovido.** Com a integração sem o humano, um ramo que ninguém leu rodaria antes da promoção.

## Decisão

**A linha mestra e as regras,** definidas pelo usuário:

1. **A linha mestra é um escritório mais robusto e mais autônomo que o da v0.4.** É o desempate do plano: o que não dá robustez nem autonomia espera.
2. **A v0.5 continua sendo o escritório.** O CampsCast e o Camps Research Studio vão para a v0.6 ou a v0.7.
3. **A versão ganha Projetos:** um requisito maior, vários pedidos, vários devs, dias de trabalho.
4. **O instalador de telas fica de fora.** A instalação é pelo README, escrito para um agente instalar sozinho, pedindo só as aprovações.
5. **Os editores de mapas e de personagens ficam de fora.**
6. **A ficha de cada personagem entra,** feita à mão, com uma tela só de leitura: a ficha, as instruções e as memórias.
7. **O login entra, simples:** usuário e senha, papéis diferentes, a permissão de ensinar o FOS 9000, a rede de casa e vários aparelhos ao mesmo tempo.
8. **A segurança começa pequena e leve:** o que o GitHub já dá e o que não usa modelo. O analista de segurança, uma pessoa do mundo, e os exercícios de ataque ficam para depois.
9. **O gerente fica mais autônomo,** com uma lista de alçadas e uma ficha que diz o que ele pode fazer.
10. **O teto de gasto é por projeto.**
11. **O aceite é uma capacidade:** entregar um pacote novo do mundo a partir de um requisito macro. O tempo e o custo continuam medidos.

**As decisões do plano,** aprovadas como recomendado:

1. **Oito marcos, do M31 ao M38:**
   - M31, a base: as dependências, a segurança que não usa modelo e a instalação pelo README;
   - M32, o escritório que não para: o pedido que atravessa sessões, a saída de uma trava, o Mac que dorme, o supervisor que sobe sozinho e o teto que pausa;
   - M33, as pessoas e as portas: as contas, os papéis, a rede de casa e os assentos;
   - M34, a ficha;
   - M35, o projeto: o ramo do projeto, a integração sem o humano, a homologação e a alçada do gerente;
   - M36, o FOS 9000;
   - M37, a reunião e a meta;
   - M38, o exame e o fechamento.

   O M32 vem antes de tudo o que é projeto. Se a versão ficar grande demais, o primeiro corte é o subprojeto paralelo, e o segundo, a reunião.
2. **As pessoas e a senha.** As pessoas ficam num arquivo fora do git, criado pelo `make pessoa`, que pede a senha no terminal. Guarda-se o hash com sal, pelo `scrypt` da biblioteca padrão do Python, e nunca a senha. Os papéis e as permissões de cada um ficam no repositório, como dado.
3. **Quatro papéis de gente:**
   - o proprietário vê e faz tudo, e cuida das pessoas, pelo terminal;
   - o operador tem a visão do operador, o relógio, os tetos e o pareamento do telefone, e pode assumir o gerente;
   - o jogador assume o gerente;
   - o convidado só assiste, sem as memórias e sem o custo.

   A permissão de ensinar o FOS 9000 é à parte, por pessoa. O papel decide a visão e os comandos no servidor, e não mais o endereço.
4. **A rede de casa com HTTPS desde o começo.** Ela fica desligada por padrão. Ligada, o gateway escuta na rede local e só atende com login e com HTTPS, por um certificado local que cada aparelho passa a aceitar. O `/aviso` e o `/alerta` continuam só da própria máquina. A ferramenta do certificado fica para o plano do M33.
5. **Os assentos.** Cada avatar que um humano assume tem um assento, de uma pessoa por vez. A mesma pessoa em dois aparelhos divide o assento, a segunda pessoa assiste, e o proprietário pode tomar o assento, com aviso a quem o perdeu. A regra é genérica, no kernel.
6. **O subprojeto paralelo são os textos da tela por língua.** O escritório o toca sozinho, por dias, enquanto nós fazemos o FOS 9000. Se ele não entregar, a versão fecha sem isso.
7. **A constituição em duas classes:**
   - **nunca pela oficina:** o que a constituição já guarda (o `CLAUDE.md`, o `.github/`, o `Makefile`, a guarda de orçamento, o publicador, o arquivo, a própria regra e as ADRs aceitas) e, novos, o supervisor, a central do telefone, o login do gateway, o cercado, a porta das mãos e a alfândega;
   - **só com alçada:** um contrato novo e aditivo, um mundo novo em `config/worlds/`, uma dependência nova, a receita do computador e o registro de um cartucho novo. O resto de `contracts/` e de `config/` continua na primeira classe. Cada um é um pedido de classe própria, que o plano declara e o proprietário aprova de antemão ou pelo telefone.

   É condição do exame.
8. **A mesclagem sem o humano vale só no ramo do projeto.** Cada entrega é um PR para o ramo do projeto e passa por quatro travas: o CI verde, a constituição, o revisor de outra família sem achado grave e o aceite do pedido. O achado grave devolve a entrega ao dev sozinho, até duas vezes. No fim, um PR só vai do ramo do projeto para o `main`, e o proprietário promove com um clique. No `main`, quem garante é a regra de proteção do ramo no GitHub.
9. **A homologação roda num computador próprio,** da mesma imagem dos devs, sem chaves e sem internet, com a tela saindo por uma porta só. Ela sobe a pilha do ramo do projeto a cada integração, com um mundo de demonstração e o dev-script, sem modelo.
10. **O gerente de dois andares.** A rotina fica no modelo de hoje, o Sonnet 5.5 com esforço baixo. A decisão (aprovar um plano, aceitar uma entrega, tirar um pedido da trava) vai para o Fable 5.2, depois da prova de conformidade e com o preço do dia. A alçada mora na ficha do gerente, como dado, e o kernel a faz valer. Quem aprova não substitui o revisor de outra família.
11. **O exame é o marco zero de um cartucho novo, o Camps Research Studio,** na variação A do briefing, a "biblioteca de relatórios": o catálogo e o formulário no lugar do quadro dos pedidos. Os scripts simulam o trabalho, como o dev-script no M23, e o trabalho de verdade do estúdio fica para a v0.6. As perguntas de arquitetura do briefing que o marco zero toca são do proprietário e viram uma ADR antes do exame. O CampsCast vem depois.
12. **Os níveis de autonomia,** do N0 (a v0.4) ao N4 (a promoção sozinha):
    - N1: o plano é do escritório, e o usuário mescla cada PR;
    - N2: a integração é sozinha, no ramo do projeto, e o usuário aprova o plano;
    - N3: o gerente aprova o plano dentro da alçada.

    A meta é o N3, e o mínimo para fechar a versão é o N2. O N4 fica fora. Uma intervenção nossa no código derruba o nível para o N1.

## Consequências

- **O estúdio do podcast sai da v0.5** (ADR-0064, decisão 3) e vai para a v0.6 ou a v0.7.
- **"Só o humano mescla"** (ADR-0083) passa a valer no `main`. No ramo do projeto, a integração passa pelas quatro travas, e o publicador ganha esse caminho.
- **As visões deixam de ser escolhidas no endereço** (ADR-0050 e ADR-0051): o login e o papel decidem, e nos fatos do mundo o controlador passa a ser a pessoa.
- **O gateway ganha o modo da rede de casa** (ADR-0095). A rede fechada das mãos não muda.
- **O gerente de mente ganha a alçada** (ADR-0098): deixa de só responder pelo quadro ou ligar.
- **A sessão que não chega ao fim deixa de largar o pedido** (ADR-0080 e ADR-0089): ela termina no pronto, na mão, na pausa, na interrupção ou na trava, e os freios ficam fora do modelo.
- **A regra 3 não muda** (ADR-0094): dentro do mundo, quem age com um modelo é uma pessoa, e um robô nunca tem modelo.
- **O desenho de cada peça está no plano,** e os números ficam para o plano de cada marco, com a ADR dele: quantas sessões e reflexões por pedido, a ferramenta do certificado, o encaixe do cartucho.
- **A v0.5 gasta mais com modelos que a v0.4.** Cada projeto tem o teto dele, o ok antes e a conta do anterior na mesa.
- **O `futuro.md`, o `CLAUDE.md` e o README** contam a v0.5 nessa linha.
- **O M31 começa pelo plano,** antes do código.

## Emenda de 19/dez: as provas no fim, e as telas do projeto no M37

O usuário mudou a ordem, com o M35 pronto na mecânica e o M31, o M32 e o M33 à espera de provas:

1. **A prova do M31** (outra pessoa instala numa máquina limpa) vai para o fechamento da versão. Testa-se a v0.5 inteira, e não um pedaço dela.
2. **As provas do M32** (o sono, o pedido grande e a semana útil) também vão para o fechamento.
3. **A prova do M33** (o login no iPad e no iPhone) fica com o usuário, no fim de semana de 20/dez.
4. **O M36, o FOS 9000, começa agora.**
5. **As telas novas do projeto entram no M37,** com a reunião e a meta: o desenho já junta as três coisas.
6. **O M38 faz a entrega grande e testa todo o resto.**

**O que isso custa:** o M38 fica maior, e um defeito do M31 ou do M32 só aparece no fim. Os testes automáticos e o uso diário do escritório vivo cobrem parte disso.

**À espera do usuário, com a nossa recomendação:**
- **o primeiro projeto** (a tela da ficha, até US$ 25) abre o M38, com as telas do M37. Sem esse ensaio, o exame seria a primeira vez que a mecânica do M35 roda de verdade;
- **o subprojeto paralelo** (os textos da tela por língua, a decisão 6) sai da v0.5 e volta ao `futuro.md`. Ele contava com o primeiro projeto já feito.

## Emenda de 21/dez: a equipagem antes do exame

Antes do ensaio, o usuário pediu um estudo dos modelos, do esforço e do lote (`docs/planos/v0.5-os-modelos-e-o-esforco.md`). Com ele, decidiu em 20 e 21/dez:

1. **Entra um marco novo, o M38, a equipagem** (`docs/planos/m38-a-equipagem.md`, ADR-0110): os perfis de cada dev, o desenho antes do plano, o quarto dev e a prova dos perfis.
2. **O exame e o fechamento passam a ser o M39,** com a parte 1 (as lacunas) já feita. O ensaio da tela da ficha abre o M39.
3. **A versão não tem pressa:** ela precisa nascer robusta para o exame, que é o escritório construir sozinho um cartucho novo, e medir quanto isso custa.
