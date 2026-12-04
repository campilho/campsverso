# ADR-0096 — O computador do dev: um contêiner por dev no motor do Docker, sem internet, e a Lívia no mundo 04 (decisões do plano do M28)

**Status:** aceita · **Data:** 2026-11-29 · **Marco:** M28
**Complementa:** `docs/planos/m28-o-computador-do-dev.md`; ADR-0077 (o plano macro, §1); ADR-0080 (a oficina); ADR-0089 (as mãos e a porta das mãos); ADR-0093 (o elenco e a Lívia no M28); ADR-0094 (a memória que passa e as trocas controladas); ADR-0095 (a rede fechada das mãos)

## Contexto

O plano macro da v0.4 promete que o dev trabalha um dia inteiro no computador dele, sem tocar no Mac do usuário fora desse computador. Até o M27, o dev trabalha num clone por pedido no Mac. O cerco é o `sandbox-exec`, que só existe no macOS e que a Apple marca como obsoleto há anos. A ADR-0095 deixou o cercado no mínimo porque o M28 traria o computador do dev.

O plano foi proposto em 28/nov, à noite, com a `container` da Apple e o Tart de plano B. Antes de aprovar, o usuário pediu uma revisão do item mais importante, o computador, com três perguntas:
- a `container` prende o projeto ao macOS?
- e o Docker, inclusive o Docker Sandboxes?
- e o VMware e o Parallels?

Depois, sobre o Docker Sandboxes (fechado, com login e muito novo), perguntou pelo Docker padrão e pelo Kubernetes, abertos, estáveis e multiplataforma. A revisão confirmou o que ele apontava. Hoje o projeto roda no Linux, e o CI faz o `make check` num Ubuntu; só o isolamento do dev é do Mac. A `container` faria a peça principal do M28 nascer presa ao macOS 26, e o CI nunca a veria.

**O ensaio da rede, sem custo, na mesma noite:**
- **As versões:** o Colima 0.10.3, o Lima 2.3.0, o comando `docker` 29.10.1 e o motor 29.5.2.
- **A máquina do Colima** ligou sem nenhuma pasta do Mac.
- **A sonda rodou dentro de um contêiner sem privilégios,** com uma porteira e uma porta das mãos falsa em `127.0.0.1`:
  - não resolveram nem abriram o DNS de fora, a internet, o Mac direto, o outro dev e o soquete do Docker;
  - a porta das mãos abriu pela porteira.
- **O furo:** numa rede interna comum, o endereço da máquina do Colima na rede (o SSH dela) abria. Com o modo `isolated` do Docker, nenhum endereço da máquina abre.

O usuário aprovou o plano revisto em 29/nov, com as 16 decisões como recomendadas.

## Decisão

1. **A janela pequena antes do M28,** fora do marco, com os três itens da ADR-0094 (decisão 19):
   - o teto `anthropic<2`;
   - o `opentelemetry-api` 1.45.2;
   - a idade mínima de 7 dias dentro do uv e do pnpm.
2. **Local primeiro:** um computador por dev no Mac, e a nuvem depois.
3. **A imagem OCI e o computador atrás de uma porta** (`ComputerPort`): ligar, desligar, rodar um comando, copiar para dentro e ler o estado. Há o adaptador do Docker, que fala com o comando `docker`, e o falso. Trocar de ferramenta é trocar de adaptador.
4. **O motor do Docker, aberto:** no Mac, dentro da máquina virtual do Colima; no Linux e no CI, nativo.
   - **Um contêiner por dev, sem privilégios:**
     - `--cap-drop ALL`, `no-new-privileges` e o usuário `dev`;
     - a raiz só de leitura;
     - sem o soquete do Docker e sem nenhuma pasta do Mac.
   - **O plano B:** uma máquina do Colima por dev (`--profile`), com o mesmo adaptador.
   - **Ficam fora, pelo motivo:**
     - a `container` da Apple: só no macOS 26, e a rede sem internet mal documentada;
     - o Docker Sandboxes: código fechado, login numa conta, telemetria ligada e a versão 0.5x;
     - o Tart: só no Mac, e a licença Fair Source;
     - o Lima direto: sem jeito documentado de cortar a internet;
     - o VMware e o Parallels: de desktop, fechados e só no Mac para nós.
   - **O Kubernetes vai para o `futuro.md`,** para a nuvem.
5. **O computador sem internet:**
   - uma rede interna por dev (`--internal`, com `gateway_mode_ipv4=isolated`);
   - a porteira como única saída: um contêiner nosso, sem privilégios, que repassa uma porta só para a porta das mãos, sem ler o pedido;
   - nenhum proxy de pacotes. A imagem traz tudo.
   - **Onde a porta das mãos escuta:** no Mac, continua em `127.0.0.1`, e a porteira chega a ela pelo `host.lima.internal`. No Linux, escuta só no endereço do host na rede da porteira, nunca em todas as interfaces (ADR-0095).
6. **A imagem gerada da receita do M27,** com a base fixada pelo hash, cada versão fixada e os hashes de cada download por arquitetura (o Linux ARM no Mac, o Linux x86 no CI), conferida pelo robô da receita. A construção é o único momento com internet.
7. **O repositório no volume do dev:** um clone por dev, com um ramo por pedido, que entra por um pacote do git (`git bundle` e `docker cp`). O patch sai como texto (`docker exec git diff`). O Mac nunca roda o `git` dentro dele.
8. **Os robôs rodam no computador de quem os chamou.**
9. **O cercado do macOS fica de reserva,** para o sandbox de demonstração sem Docker. O escritório vivo exige o computador.
10. **Os tamanhos:**
    - o contêiner liga com o dev e para quando ele vai embora, com o teto de 3 GB e 4 núcleos, no arquivo do mundo;
    - a máquina do Colima, com 8 GB e 6 núcleos, liga com o escritório, e fica na configuração local.
11. **A Lívia no M28:**
    - a mente pelo Gemini 4 Neon na OpenRouter, com a prova de conformidade antes;
    - as mãos pelo Antigravity, com a chave do Google criada pelo usuário com limite de gasto;
    - o mundo 04 com os três devs.

    A parte da Lívia pode virar um M28b, se os computadores levarem mais que o previsto.
12. **A memória passa por uma cópia explícita na criação do mundo** (`make mundo-novo`, com a lista de quem continua). A organização fica para o plano dela.
13. **O fato novo `workshop.computer.changed.v1`,** de visibilidade `observer`, e o computador da mesa com os estados.
14. **A criação é o telefone sem a linha:** o robô `telefone` e a caixa de saída, num "Para todos" com os três devs. A linha vem no M29.
15. **O teto do M28 é de US$ 30,** cada etapa paga com o ok do usuário.
16. **O registro nesta ADR.**

## Consequências

- **Um tipo de evento novo** (`workshop.computer.changed.v1`), e nenhuma mudança nos outros contratos.
- **O CI passa a testar o computador de verdade:** o Ubuntu do CI já tem o motor do Docker.
  - A sonda de rede, a porteira, o pacote do git e o patch que sai rodam a cada push, com uma imagem pequena.
  - A imagem cheia da receita se constrói num trabalho à parte, só quando a receita ou o gerador mudam.
- **O isolamento entre os devs é o do contêiner,** e não o de uma máquina por dev. Entre o dev e o Mac, a barreira continua sendo uma máquina virtual. O plano B existe sem trocar de ferramenta.
- **O escritório vivo passa a depender do Colima ligado no Mac.** Ele ocupa uns 840 MB parado, e até 8 GB com os três devs trabalhando.
- **A mesma imagem segue para a nuvem,** e o Kubernetes entra como mais um adaptador da porta do computador.
- **O `sudo` saiu do plano:** o Colima e o Docker se instalam pelo Homebrew, sem conta.
- **O que o usuário faz no caminho:**
  - a chave do Google com limite de gasto;
  - a arte da Lívia;
  - o ok de cada etapa paga.

## Adendo de 29/nov, de madrugada: o que se decidiu no caminho

O usuário pediu, ao ir dormir, que o M28 avançasse sem consultá-lo, e que ele lesse de manhã o que fosse decidido. Estas decisões ficam valendo até ele dizer o contrário:

1. **O repositório do dev é um só, na casa dele (`~/campsverso`), e cada pedido é uma worktree** no commit do Mac. O pacote do git é o `HEAD` do Mac, mandado pela entrada padrão e escrito na casa, e não no `/tmp`. Uma base que o computador já tem não manda pacote. *Por quê:* o commit de base é o mesmo do Mac, e o patch sai contra ele sem tradução.
2. **As ferramentas de arquivo rodam lá dentro, com o mesmo código da oficina local** (`workshop_files.py`, mandado por `python3 -I -c`). O que vai para dentro do computador só usa a biblioteca padrão, e um teste confere isso. *Por quê:* uma implementação só, e os links simbólicos resolvidos onde eles moram.
3. **Uma porteira por dev,** ligada só à rede interna dele e à rede de saída, e não uma para todos. *Por quê:* a porteira do Tiago não alcança a rede do Kenji.
4. **A porta das mãos escuta numa porta fixa por dev,** em `127.0.0.1` no Mac (o Tiago na 47811, o Kenji na 47812 e a Lívia na 47813, no ambiente), e o harness a chama por `http://porteira:8080`. *Por quê:* a porteira repassa para um destino só, e as sessões de um dev não correm ao mesmo tempo.
5. **O contêiner roda com o `--init`.** O fim da sessão encerra tudo o que ficou rodando, menos o `init` e o `sleep infinity` que segura o computador ligado. *Por quê:* parar o `docker exec` no Mac não para o processo de dentro, e sem o `init` os órfãos viravam zumbis até esgotar o teto de processos.
6. **O cache do uv vai como semente:** a imagem o traz, e a oficina o copia para a casa na primeira vez e quando as travas mudam. O pnpm lê o armazém da imagem só de leitura. *Por quê:* o uv não abre um cache só de leitura, nem no `--offline`.
7. **A imagem (o agente da imagem):**
   - a base é o Debian 13 slim, pelo digest do índice, com o Python pelo uv, como no Mac;
   - o contexto da construção é um tar com só o que o Dockerfile copia, então o `.env` nunca vai para a máquina do Colima;
   - o Chromium do Playwright fica para depois;
   - o `buildx` não foi instalado: seria um download novo, a pedir.
8. **Uma mudança no `uv.lock`, no `pnpm-lock.yaml` ou nos membros do workspace pede o gerador da imagem de novo** (`uv run python -m tools.computador.imagem`). O `make check` diz quando falta.
9. **O mundo pede o computador por `computador: true`,** e o ambiente diz a imagem e as portas. Sem a seção no ambiente, o controlador não sobe. O mundo 03 continua no Mac, e o computador começa no mundo 04.
10. **O estado do computador sai só quando muda:**
    - ligado, ao abrir o espaço;
    - trabalhando, com a sessão das mãos ou com um robô;
    - ligado de novo, no fim.

    Desligar quando o dev vai embora ainda falta.
11. **A memória que passa do mundo 03 para o 04 anda no tempo** (aprovada pelo usuário em 29/nov, de manhã). Na cópia (`make mundo-novo`), o tick de cada lembrança passa a contar do começo do mundo 04, deslocado pela diferença entre os começos dos dois mundos: a data de cada lembrança fica a mesma. O que veio antes do começo do 04 fica com o tick negativo; se a memória não aceitar, fica no tick 0, e a implementação diz qual. *Por quê:* copiadas como estão, as lembranças do 03 teriam ticks que, no 04, caem noutro dia, ou no futuro, e a mente acharia recente o que é velho.

## Adendo de 29/nov, à tarde: a Lívia e o mundo 04

O usuário aprovou, de manhã, o push do M28 até ali, o mundo 04 na planta da reforma (ADR-0097) e "a parte da Lívia". Decidido no caminho:

12. **A arte da Lívia é a folha que o Claude Design já tinha feito** em 22/nov (`docs/design/escritorio-arte/folhas/livia.png`: rabo de cavalo ruivo, blusa amarela e saia azul-marinho), com o retrato da coluna 6. O `make arte-escritorio` passa a copiar as folhas dos três devs. *Por quê:* a folha saiu do mesmo gerador dos outros, com todas as animações, e estava guardada para "os próximos lugares".
13. **A Lívia entra no elenco do cenário,** na mesa 4, ao lado da do Kenji, nas duas plantas, e vem como o Kenji: fora do expediente, só pelo botão do chip. Um mundo retomado não ganha avatares, então o mundo 03 segue com dois devs, e ela nasce com o 04. O demo e o mundo de teste passam a ter os três.
14. **O artigo do nome:** "a Lívia", "da Lívia", "convocada". O elenco diz `article: a`, e o avatar nasce com o atributo `artigo`, que as recusas do kernel usam. A tela lê o artigo do arquivo da língua (`articles` no `pt-BR.json` do cenário), porque a tela do jogador não traz quem está fora da sala. Um teste confere que os dois concordam. Sem o atributo, vale "o": o mundo 03 não muda.
15. **O Antigravity entra no catálogo dos sistemas** com o Gemini 4 Neon, e a prancheta pode escolhê-lo para qualquer dev. Sem a chave do Google, a mão fica de fora, e o pedido vai ao nosso harness com o modelo da mente, como no Codex.
16. **O mundo 04** (`config/worlds/office-campsverso-04.yaml`):
    - nasce na reforma, com os três devs e o computador;
    - começa na segunda-feira da semana em que o M28 o fez, 23/nov;
    - os tetos são de US$ 20 por dia e US$ 30 no total, o do M28;
    - os ramos ficam em `dev/m04/`.
17. **A cópia da memória** (decisão 11) está no adaptador da memória (`moved_copy`, que anda as colunas de tick e de dia de cada tabela) e no `make mundo-novo DE= PARA= QUEM=`, que tira o deslocamento dos dois calendários do kernel. Do 03 para o 04 são sete dias, e as lembranças do 03 (de 24/nov em diante) ficam com o tick positivo. *Por quê:* o adaptador conhece as tabelas, e o calendário é o do kernel; nenhum dos dois é reescrito no testkit.
18. **A prova de conformidade no computador** (`make conformidade MAOS= COMPUTADOR=1`): um computador só da prova, com a oficina esvaziada no começo; o Python dos espaços vem de uma worktree do próprio Campsverso com o `uv sync --offline --frozen`, e o `.venv` de cada espaço aponta para ela. *Por quê:* o cache do uv da imagem só serve ao `uv sync --frozen` do Campsverso, e a casa do computador é um volume que fica entre as provas.
19. **As provas pagas de 29/nov passaram** (`docs/arena/conformidade-2026-11-29-computador.md`):
    - a mente da Lívia pelo Gemini 4 Neon, por US$ 0,106;
    - no computador, o Claude Code por US$ 0,040, o Codex por US$ 0,379 e o Antigravity por US$ 0,190.

    Antes, o ensaio grátis do `agy` no computador. A conta do dia, com duas rodadas que não valeram, foi de US$ 0,97.
20. **O fato da oficina vale a partir do mundo já visto:** a projeção carimba cada fato `workshop.*` com o maior tick entre o dele e o do mundo. *Por quê:* o runner carimba a sessão inteira com o tick da decisão, e, com três devs no demo, o "passou" do testador chegava vencido na tela.
21. **O computador da mesa na tela** (decisão 13) é o monitor da mesa do dev, sem móvel novo:
    - **Ligado** (ou trabalhando sem um passo valendo), o monitor fica à espera, com o fósforo verde, um `>` e o cursor piscando, mesmo sem o dono sentado.
    - **Desligado,** ou fora do computador (o cercado do Mac, o demo), fica o monitor apagado de sempre.
    - **O passo da oficina e quem trabalha na mesa** mostram mais e vêm antes.

    Os dois quadros saem da ferramenta da arte (`dev_desk`), a partir do quadro com código da folha do Claude Design, que não muda. *Por quê:* é um estado a mais de uma peça que já existe, nas cores dela; um gabinete novo na mesa pediria arte nova, e a sessão do Claude Design já está na v0.5.
22. **A linha das pessoas no painel do monitor maior encolhe em degraus** até caber: duas linhas de chips compactos, com o nome e o que fazem; depois o que fazem só no ícone; depois os robôs só no rosto. Com os três devs, o gerente e os dois robôs, ela pedia 1.093 px e tinha 501 a 1440 px. *Por quê:* o chip do último dev saía cortado, e a linha rolava escondida.
23. **Os robôs no Antigravity vêm do `/mcp` da porta das mãos,** como no Codex: o `mcp_config.json` da casa do `agy` aponta o servidor `oficina` para lá, com a chave da sessão no `Authorization`. O `agy` oferece ao modelo uma ferramenta só, o `call_mcp_tool`, com o servidor, a ferramenta e os argumentos. O ensaio grátis no computador chamou o testador, e a bancada viu a chamada. *Por quê:* a Lívia faz a criação do M28 com os outros dois, e o robô dela precisa aparecer na bancada.

## Como ficou até aqui (29/nov, à noite)

- **Feito:**
  - a janela pequena;
  - a porta do computador e o adaptador do Docker;
  - a oficina e as três mãos no computador;
  - a imagem da receita e o trabalho do CI dela;
  - a configuração;
  - o fato novo e a projeção;
  - o `make ensaio-maos COMPUTADOR=1`, com o Claude Code e o Codex de verdade, e o do `agy`;
  - o computador que desliga quando o dev vai embora;
  - a Lívia, o mundo 04 e o `make mundo-novo`;
  - as provas pagas;
  - o computador da mesa na tela (decisão 21);
  - a linha das pessoas com os três devs (decisão 22) e os robôs no Antigravity (decisão 23);
  - o ensaio do nascimento do mundo 04, numa cópia da memória do 03: 23.435 lembranças do Tiago e 23.430 do Kenji, com a data de cada uma igual, e a segunda cópia recusada.
- **Falta:**
  - o mundo 04 subir, com a memória que passa. **Feito em 2/dez, à noite:** 23.447 lembranças do Tiago e 23.442 do Kenji, sete dias atrás no tempo do mundo, e o supervisor no mundo 04 com as três mentes;
  - o dia do escritório vivo;
  - a criação.

**O CI, na mesma madrugada:** o uv do CI passou a seguir a versão da receita, a 0.13.0, pelo `required-version` do `pyproject` (`fa5f64a`). Sem ela, o `setup-uv` instalava o mais novo, e o teste do escritório no navegador quebrou só lá depois da janela pequena. Trocar o uv vira um trabalho próprio, na janela (ADR-0094).

## Adendo de 3 e 4/dez: o dia vivo e o fechamento

Os três devs fizeram a criação no escritório vivo, cada um no seu computador, em 3/dez (`docs/diario/2026-12-03.md`). Decidido no caminho:

24. **O motivo de parada vai ao contrato em minúsculas** (`d60950b`). O Gemini diz `STOP`, e o `llm.call.completed` só aceita minúsculas. *Por quê:* a chamada recusada pelo barramento fica sem medida, fora da guarda e do teto do pedido. Nove chamadas da Lívia passaram assim, uns US$ 0,22, e a sessão dela caiu. O conserto subiu com o ok do usuário no meio do expediente, e ela voltou sozinha.
25. **O quarto degrau da linha das pessoas, o `bench`** (completa a decisão 22):
    - os robôs num rosto só, o do primeiro, com o "+N" dos outros no canto e o nome deles ao passar o mouse e para o leitor de tela;
    - sem o degradê da borda direita quando a linha cabe.

    *Por quê:* com o terceiro robô, o `telefone`, os rostos pediam 291 px na janela de 1.288 px, e havia 267. O degradê, que avisa que a linha rola, apagava o último chip mesmo sem rolagem.
26. **O nome do dev no PR:**
    - o título `Pedido N · Nome: …`;
    - a descrição com o nome e o id;
    - o dev como autor do commit, com um e-mail do domínio reservado `.invalid` (`<id>@campsverso.invalid`). O App fica como quem fez o commit.

    O nome vem do arquivo do mundo (`codehost.names`). Sem ele, vale o id com a primeira letra maiúscula. A `CodeHostPort` ganhou o autor (`CommitAuthor`) no `publish_branch`. *Por quê:* todos os PRs saíam como `campsverso-dev[bot]`, e o usuário não via de quem era cada um. O evento da entrega já traz o id do dev, então nenhum contrato muda. O e-mail inválido mostra o nome sem ligar o commit a uma conta de verdade.

## Como ficou (4/dez, o fechamento)

- **O "pronto quando" do plano:**
  - **os três devs trabalharam um dia de expediente** no mundo 04, cada um no seu computador;
  - **as mãos rodaram só pelo `docker exec`:** o mundo 04 pede o computador, e sem ele o controlador não sobe (decisão 9);
  - **a criação** foi feita pelos três, revisada pelo revisor de outra família e por nós, e o usuário mesclou o PR #8 do Kenji em 4/dez, às 08:23.
- **O primeiro uso do arquivar:** o gerente arquivou os pedidos 2 e 3 no quadro, e o publicador fechou o #10 e o #9 com o comentário. Fechar o PR direto no GitHub devolveria o pedido ao dev (ADR-0083). O #7, do mundo 03, que não está mais no ar, foi fechado no GitHub.
- **O orçamento:** uns US$ 4,31 de API, contra o teto de US$ 30 e a estimativa de US$ 11 a 21 do plano:
  - as provas pagas de 29/nov: US$ 0,97;
  - as duas fitas da manhã, cada uma gravada duas vezes por engano: uns US$ 0,11;
  - o mundo 03 nos dias quietos, de 30/nov a 2/dez: US$ 0,34;
  - as mentes no mundo 04, de 2 a 4/dez: US$ 0,33;
  - as mãos na criação: US$ 2,25, com os US$ 0,22 sem medida da Lívia;
  - o revisor nos três PRs: US$ 0,31.
- **Fica para o M29,** da revisão do #8: o nome do arquivo na caixa é aleatório, e o robô só diz o primeiro motivo da recusa. O robô vai ser chamado de verdade quando a linha ler a caixa de saída.
