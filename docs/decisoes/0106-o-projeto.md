# ADR-0106 — O projeto: o plano como dado, o ramo do projeto, as quatro travas e o gerente de dois andares (decisões do plano do M35)

**Status:** aceita · **Data:** 2026-12-17 · **Marco:** M35
**Complementa:** `docs/planos/m35-o-projeto.md`; ADR-0083 (só o humano mescla no `main`); ADR-0096 (o computador do dev); ADR-0101 (o plano macro da v0.5, decisões 7 a 10 e 12); ADR-0103 (o teto e o detector de trava); ADR-0105 (a ficha, a alçada e o convocar que veio para o M35)

## Contexto

O M35 é o quinto marco da v0.5 (ADR-0101). O escritório passa a tocar um requisito de uma página como um projeto, do plano ao ramo homologado, e o proprietário promove com um clique.

O levantamento de 16/dez achou o que pesa nas decisões:
- **o pedido não sabe de projeto:** a única ordem é o número, e não há dependência, plano nem fila por função;
- **a entrega vai sempre ao `main`:** a porta do publicador não tem a base do PR, e o commit nasce sobre o `HEAD` do escritório vivo;
- **o publicador entra no GitHub por um App,** e hoje só o nosso código o segura longe do `main`;
- **a constituição tem uma classe só,** conferida em quatro lugares, e o CI tira as regras da base do PR;
- **o revisor só comenta:** o veredito não chega ao mundo;
- **o gerente tem um modelo só e não age de fora da sala:** o kernel recusa a ação de um avatar ausente antes das permissões;
- **o teto não tem o escopo do projeto,** e a homologação não existe.

O usuário aprovou o plano em 17/dez, com as doze decisões como recomendadas, inclusive a leitura do N2 e do N3 da decisão 4.

## Decisão

1. **O projeto é uma entidade do mundo, no quadro,** com os estados `planejando`, `em_andamento`, `homologado`, `promovido`, `pausado` e `arquivado`. O pedido ganha quatro campos opcionais: `projeto`, `depende`, `funcao` e `classe`.
2. **O plano é um arquivo de dados** (`docs/projetos/<projeto>/plano.yaml`, com o schema em `contracts/data/plano.v1.schema.json`), entregue por quem planeja no ramo do projeto. Os pedidos nascem dele quando o plano é aprovado.
3. **Quem planeja é o Tiago,** com a função `planejar` ao lado de `programar`.
4. **A aprovação do plano:** no N2, pelo proprietário na tela; no N3, pelo gerente, que leva o plano ao proprietário pelo telefone, e a resposta dele vale como a aprovação. O gerente não aprova o plano sozinho.
5. **O `main` fica guardado em duas camadas:**
   - o publicador recusa mesclar em qualquer base fora de `projeto/*`, com um teste de propriedade;
   - uma regra do GitHub no `main`, sem passagem para o App, se o plano do repositório a tiver. O ajuste é do usuário, nas configurações do GitHub.
6. **O aceite do pedido, a quarta trava, é do andar da decisão do gerente,** com o Fable 5.2, depois da prova de conformidade (até US$ 5). Se o Fable 5.2 não passar, a decisão fica com o Opus 5.5.
7. **A segunda classe da constituição é conferida pelo publicador,** com o plano aprovado. O CI confere só a primeira, sempre com as regras do `origin/main`.
8. **O convocar é uma ação à distância no kernel** (`remote: true` na ação do cartucho), sempre com a conferência da ficha, e a regra de quando convocar não usa modelo.
9. **O teto do projeto é escolhido na abertura,** com o aviso aos 80% e a pausa das sessões do projeto aos 100%.
10. **A homologação é um computador próprio, pelo supervisor, um projeto por vez, na porta 8767.**
11. **O primeiro projeto é a tela da ficha,** com o requisito do usuário a partir do nosso rascunho, o gabarito nosso e o teto de US$ 25.
12. **O registro nesta ADR.**

## Consequências

- **O pedido muda só por campos opcionais,** e os mundos antigos sobem como antes. Um teste confere que o demo produz os mesmos fatos antes e depois da parte 1.
- **A porta do publicador ganha a base do PR,** e a oficina traz a ponta do ramo do projeto antes de abrir o espaço do pedido.
- **O kernel ganha a ação à distância,** que vale para qualquer cartucho. As permissões continuam no kernel, e o assunto do NATS não muda.
- **O gerente passa a ter dois modelos:** a rotina, com o Sonnet 5.5, e a decisão, com o Fable 5.2.
- **O que o usuário faz:** o requisito final do primeiro projeto, a aprovação do plano no N2, a regra do `main` no GitHub, o ok da imagem nova com o navegador, o ok do teto e das provas pagas, e a promoção.

## Adendo de 19/dez: o que as partes 2, 3 e 5 decidiram

Feitas numa noite, sem o usuário, que pediu as partes que não dependiam dele. As escolhas abaixo não estavam no plano.

1. **A regra do `main` no GitHub já existia.** O conjunto de regras "main protegido", ativo desde 20/nov, pede um PR com uma aprovação e três checagens verdes, recusa o push forçado e a exclusão, e só o administrador passa por cima. O App do publicador não passa. Nada a fazer na segunda camada da decisão 5.
2. **O veredito e o aceite ficam presos ao commit.** Um commit novo desfaz os dois. O publicador mescla com o `sha` que as travas viram, e o GitHub recusa se o topo mudou.
3. **A entrega que volta sozinha volta ao mesmo dev,** até duas vezes; depois, espera o gerente. O CI vermelho não devolve sozinho. A revisão que falha é tentada até três vezes, e o conflito, refeito sobre a ponta nova três vezes antes de voltar.
4. **Um achado grave não passa pelo aceite do gerente.** Só o proprietário passa por cima, mesclando ele mesmo no GitHub.
5. **No pedido do plano, a trava é a aprovação do proprietário;** o revisor só comenta.
6. **A segunda classe cobre só arquivo novo** em `contracts/` e `config/worlds/`. Mexer num contrato ou num mundo que já existe continua na primeira.
7. **O teto pausa o projeto inteiro.** Aos 100%, a sessão do dev para, ele estaciona o pedido (`teto_do_projeto`), e o kernel põe o projeto em `pausado`: nenhum outro pedido dele sai do quadro. Soltar ou arquivar o pedido estacionado retoma o projeto. Se o teto não subiu, o próximo dev para de novo antes de chamar o modelo.
8. **O teto sobe na tela do operador, por enquanto.** Pelo telefone, como o plano pede, vem com a parte 4, com a alçada do gerente.
9. **O teto do projeto e o de um pedido nunca pausam o mundo.** O do dia e o total continuam valendo por cima.
10. **O custo do revisor entra na conta.** Até aqui ele não era somado em teto nenhum. Agora o publicador mede a chamada, e ela conta no dia, no total, no pedido e no projeto, carimbada com o último instante do mundo que ele viu.

## Adendo de 19/dez, à tarde: a parte 4 e a rodada de ajustes

O usuário autorizou a parte 4, com até US$ 5 para a prova do Fable 5.2. As escolhas que o plano não tinha:

1. **O Fable 5.2 fica com o andar da decisão.** Ele acertou os oito casos, duas vezes (`docs/arena/m35-a-decisao-do-gerente.md`). As duas rodadas custaram US$ 0,80, e uma decisão sai de US$ 0,03 a US$ 0,09. O Opus 5.5 não foi preciso.
2. **Uma falha nunca aceita.** O modelo que falha, recusa ou escolhe uma ferramenta que não serve vira uma pergunta ao proprietário, escrita sem modelo.
3. **A mente do gerente só decide pedidos de projeto,** e só a entrega que o revisor já leu naquele commit. O pedido solto, o plano e o escopo continuam do proprietário, e o kernel recusa o resto pela ficha.
4. **A pergunta ao proprietário é uma mão levantada pelo gerente** (`ask_owner`), com os botões escolhidos pelo kernel: aprovar o plano, aceitar a entrega, dar a outro dev ou arquivar, e sempre o "Vejo na tela". Ela não vence, e só uma pessoa a responde. Uma resposta escrita volta ao dev com a pergunta junto.
5. **O pedido travado pode ser dividido** em dois ou três, em fila, com a mesma alçada (`split_ticket`). O plano não cresce.
6. **O teto sobe pelo telefone** com `/teto <dólares>`, só para o projeto aberto e até US$ 100 por ali; acima disso, na tela do operador. Isso fecha o item 8 do adendo anterior.
7. **O convocar é uma regra do kernel, sem modelo,** com o `summon` à distância, e se cala com o humano no gerente.
8. **O projeto tem rodadas de ajuste** (`adjust_project`), a pedido do usuário. O proprietário testa, escreve o que quer mudar na janela do projeto, e nasce outro pedido de plano. O `plano.yaml` da rodada traz só os pedidos dela. O ramo, o teto e o PR final são os mesmos. Só o proprietário pede, e uma rodada de cada vez.
9. **Promover no meio de uma rodada** arquiva os pedidos que não entraram.

**Falta conferir no primeiro projeto real:** a permissão do App para mesclar. A página do GitHub não diz qual é, e o testkit usa um GitHub falso.

## Adendo de 19/dez: a parte 6, a homologação

O usuário autorizou o Chromium na imagem. As escolhas que o plano não tinha:

1. **A ponta que falha abre um pedido de conserto,** e não devolve o último pedido, como o plano dizia. Quando a homologação roda, a entrega já está mesclada no ramo e o pedido dela, aceito: não há o que devolver. O conserto leva o passo que falhou e o número do último pedido que entrou. São até dois seguidos (`auto_returns_max`); depois, o projeto espera o proprietário.
2. **Falhar em volta não é falhar.** O Docker parado, a imagem sem o navegador ou de outras travas, o GitHub fora do ar: nada disso marca o ramo. Vira um aviso só, e a homologação tenta de novo a cada 15 minutos.
3. **O supervisor não fala com o barramento.** Ele lê o projeto aberto no `/health` do gateway e entrega o resultado numa rota que só atende a própria máquina. O comando sai como `human/supervisor`, e só o usuário `gateway` do NATS o publica.
4. **A tela da homologação não recebe os cookies do escritório.** O navegador manda a qualquer porta de `127.0.0.1` os cookies de `127.0.0.1`, e o ramo é código que ninguém leu: sem cuidado, ele receberia a sessão do proprietário. A entrada em frente à pilha é um contêiner pequeno com o nosso código, que tira o `Cookie` e o `Authorization` de cada pedido e o `Set-Cookie` de cada resposta.
5. **O WebSocket do escritório, com o login, só aceita a página do mesmo endereço e da mesma porta.** A página da porta 8767 não dirige o escritório vivo.
6. **O telefone diz só o passo que falhou.** O que o passo imprimiu fica no pedido de conserto e na janela: é texto de código que ninguém leu.
7. **A troca de versão espera a homologação acabar,** porque as duas juntas pesariam na fumaça da versão nova. Uma ponta nova no meio cancela o julgamento da velha.
8. **Só os testes da tela do escritório rodam nela** (`CAMPSVERSO_E2E_SO=escritorio`), com as pilhas próprias deles: uma para a fila dos testes e outra para o da mão levantada, que precisa dos devs na sala (o mundo corre a 72×, e numa máquina lenta a fila chegava às 18:00). Os dois mundos nascem com o relógio parado, e o teste o solta ao abrir a tela. O resto da tela e os testes de Python já rodaram no CI de cada entrega.
9. **O gabarito roda só no fim.** É um teste da tela que nós escrevemos antes do projeto, a partir do requisito, em `data/gabaritos/<projeto>/gabarito.spec.ts`: fora do git, para os devs não o verem. Ele entra no contêiner depois dos outros testes, e só quando todos os pedidos estão aceitos ou arquivados. Antes disso, falharia pelo que ainda não foi feito e abriria consertos à toa. Se a ponta já passou e o último pedido foi arquivado depois, ela é julgada de novo, agora com o gabarito. Quando ele falha, o pedido de conserto leva a saída do teste: o dev fica sabendo o que faltou, e não lê o arquivo.

**A prova, em 19/dez, com o contêiner de verdade** numa máquina do Docker à parte (4 processadores e 4 GB): a ponta passou em 6 min 19 s, quase tudo nos dez testes da tela, porque ali o navegador desenha sem placa de vídeo. A reabertura, sem os testes, levou 11 s. O contêiner não alcança a internet, e a entrada só escuta em `127.0.0.1`.

**Falta conferir no primeiro projeto real:** a homologação ao lado de três devs trabalhando, na máquina de 6 processadores e 8 GB do escritório vivo. Se o peso deles fizer um teste da tela falhar sem defeito, nasce um conserto à toa. O Playwright já tenta cada teste duas vezes.
