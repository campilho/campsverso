# Plano do M28 — o computador do dev

*Proposto em 28/nov/2026, à noite, depois do fechamento do M27. Revisto na mesma noite com o usuário: a ferramenta passou da `container` da Apple para o motor do Docker, aberto, no Colima (o item 3 do levantamento). **Aprovado pelo usuário em 29/nov,** com as 16 decisões como recomendadas; as decisões estão na ADR-0096. **Feito em 4/dez** (§15).*

**Em uma frase:** cada dev ganha um computador só dele, isolado e persistente, onde moram o repositório, as ferramentas da receita e as sessões dos harnesses; a porta das mãos e as chaves ficam no Mac, e a Lívia entra no escritório com o Antigravity dentro do computador dela.

**Pronto quando** (o plano macro, §1): o dev trabalha um dia inteiro no computador dele, sem tocar no Mac do usuário fora dele. Na prática:
- **os três devs** (o Tiago, o Kenji e a Lívia) trabalham um dia de expediente no escritório vivo, no mundo 04, cada um no seu computador;
- **dentro do computador:** não há internet, a casa do usuário não existe e as chaves não entram. A única saída é a porta das mãos;
- **no Mac:** as mãos não abrem nenhum processo fora do `docker exec` no computador do dev;
- **a criação do M28** é feita, revisada e mesclada.

## O que o levantamento mostrou

Lido em 28/nov, à noite. As fontes estão no fim.

1. **O Mac:** macOS 27.0.1, Apple silicon, 18 GB de memória, 11 núcleos e 196 GB livres. Tem o Homebrew e nenhuma ferramenta de máquina virtual ou de contêiner.
2. **O projeto já roda no Linux.** O CI faz o `make check` num Ubuntu a cada push, e o Makefile fixa o NATS, o Codex e o `agy` para o Mac e para o Linux x86. Só o isolamento do dev é do Mac: o `sandbox-exec` das mãos e do testador só existe no macOS (a Apple o marca como obsoleto há anos), e no Linux as mãos rodam sem cercado, só com o gancho e a rede pela porta (ADR-0089). O escritório vivo só rodou no Mac.
3. **A ferramenta, revista com o usuário.** O critério: aberta, estável, multiplataforma e sem conta. Quem ficou:
   - **O motor do Docker** (o projeto Moby, Apache 2.0), estável há mais de dez anos. A rede sem internet (`docker network create --internal`) está documentada há anos: sem rota para fora, e o DNS só resolve os contêineres da própria rede. O Ubuntu do CI já o traz.
   - **O Colima** (aberto, sobre o Lima, da CNCF) põe o motor do Docker numa máquina virtual do Mac, pelo Virtualization.framework, sem conta e sem `sudo`. Pela rede do Lima, a máquina alcança um serviço do Mac em `127.0.0.1` pelo nome `host.lima.internal`. Com `--profile`, liga mais de uma máquina.

   Quem saiu:
   - **a `container` da Apple:** só no macOS 26 em Apple silicon, e a rede sem internet mal documentada;
   - **o Docker Sandboxes (`sbx`):** uma microVM por sandbox e uma rede que serviria, mas o código não é aberto, pede login numa conta Docker, tem a telemetria ligada e está na versão 0.5x, com várias partes experimentais;
   - **o Tart:** só no Mac, e a licença Fair Source;
   - **o Lima direto:** aberto e multiplataforma, mas sem jeito documentado de cortar a internet da máquina;
   - **o VMware Fusion e o Parallels:** virtualizadores de desktop, fechados, só no Mac para nós e fora do CI;
   - **o Kubernetes:** aberto e estável, mas é um orquestrador de vários computadores, que roda os mesmos contêineres por baixo. Vale para a nuvem, e fica no `futuro.md`.
4. **O ensaio da rede, na mesma noite, sem custo** (o Colima 0.10.3, o Lima 2.3.0 e o Docker 29: o comando 29.10.1 e o motor 29.5.2 dentro da máquina). A máquina do Colima ligou sem nenhuma pasta do Mac (`--mount none`) e sem mexer no `~/.ssh/config`, e ocupa uns 840 MB do Mac parada. Uma sonda rodou dentro do contêiner do Tiago, sem privilégios (o usuário 1000, nenhuma capacidade, a raiz só de leitura), com a porteira e uma porta das mãos falsa em `127.0.0.1` no Mac:
   - o DNS de fora não resolve, e a conexão para fora não abre;
   - a porta das mãos abre pela porteira, que chega ao Mac pelo `host.lima.internal`;
   - o Mac direto não abre, nem o contêiner do Kenji, nem o soquete do Docker;
   - **o furo:** numa rede interna comum, o dev alcançava o SSH da máquina do Colima pelo endereço dela na rede. Com a opção `gateway_mode_ipv4=isolated` do Docker, a rede fica sem o endereço da máquina, e nenhum endereço dela abre.
5. **O Antigravity CLI tem versão para Linux ARM64,** com instalador próprio e modo sem interface. Há um relato de falha por memória em kernels de 39 bits (Chromebooks), a conferir no computador.
6. **O que já existe no repositório:**
   - a receita do computador, a criação do M27 (`tools/computador/receita.yaml`), com o robô que a confere;
   - a porta das mãos em três línguas, com a alfândega e a medida (ADR-0095);
   - o `make ensaio-maos`, que põe cada harness de verdade diante de um modelo falso;
   - as mãos do Antigravity, prontas desde o M27, sem sessão de verdade.
7. **O que espera o M28 nas ADRs:**
   - a porta das mãos vai escutar onde o computador a alcance, e nunca em todas as interfaces (ADR-0095);
   - o perfil do cercado com `(deny default)`, os serviços Mach e os Apple Events ficam com o computador (ADR-0095 e `futuro.md`);
   - a memória do Tiago e do Kenji deveria passar para o mundo novo (ADR-0094);
   - uma janela pequena de versões antes do M28 (ADR-0094, decisão 19).

## Antes do M28: a janela pequena (ADR-0094)

Um trabalho próprio, fora do marco, com a prova da classe de cada item:
- **o teto `anthropic<2`** no `pyproject` dos adaptadores (classe B: o `make check`, o `make ui-e2e` e as fitas);
- **o `opentelemetry-api` 1.45.2,** a correção de segurança moderada (uma linha do `uv.lock`);
- **a idade mínima dentro das ferramentas:** `exclude-newer = "7 days"` no uv e `minimumReleaseAge` no pnpm.

Os saltos grandes (o SDK do Claude, o Codex e os outros do retrato de 28/nov) esperam a revisão da v0.5. A janela é mais um push, com a troca do escritório vivo pelo supervisor.

## 1. O computador

- **Um contêiner por dev, local.** No Mac, dentro da máquina virtual do Colima; no Linux e no CI, no motor nativo. A nuvem fica para quando o escritório precisar viver com o Mac desligado.
- **Atrás de uma porta.** A porta do computador (`ComputerPort`) liga, desliga, roda um comando, copia um arquivo para dentro e lê o estado. O adaptador do Docker fala com o comando `docker`, e o falso roda nos testes de unidade. Trocar de ferramenta (o Podman, o Kubernetes na nuvem) é trocar de adaptador.
- **As barreiras:**
  - **entre o dev e o Mac,** a máquina virtual do Colima: ela protege o `.env`, o `privado/` e os seus arquivos;
  - **entre um dev e outro,** o contêiner: sem privilégios (`--cap-drop ALL`, `no-new-privileges`, o usuário `dev` e não o root), sem o soquete do Docker e sem nenhuma pasta do Mac. Para atravessá-la é preciso uma falha no kernel do Linux.
- **O plano B, sem trocar de ferramenta:** uma máquina do Colima por dev (`--profile`), se a barreira do contêiner parecer pouca. Custa mais memória, e o ensaio mede quanto.
- **Persistente, em duas partes:**
  - **a imagem traz as ferramentas** e não muda entre um dia e outro;
  - **um volume por dev guarda a casa e o repositório.** Quando a receita muda, o contêiner nasce de novo da imagem nova, com o mesmo volume.
- **Liga e desliga com o dev:** o contêiner liga quando o dev senta para trabalhar e para quando ele vai embora. A máquina do Colima liga com o escritório.
- **O tamanho:** a máquina do Colima com 8 GB e 6 núcleos, na configuração local; cada contêiner com o teto de 3 GB e 4 núcleos, no arquivo do mundo. O ensaio confere os números.
- **O que mora nele:**
  - um clone do repositório, um só por dev, com um ramo por pedido. Hoje é um clone novo por pedido;
  - as ferramentas da receita (o Python, o `uv`, o Node, o `pnpm`, o `nats-server`, o Claude Code, o Codex e o `agy`);
  - a casa do dev, com o cache das ferramentas.
- **O que nunca entra:** as chaves dos laboratórios, o `.env`, o `privado/`, o `data/`, o `~/.ssh` e o login do usuário (a receita já o diz).
- **O navegador:** o Chromium do Playwright, para os testes da tela que o dev rodar. Não há web.

## 2. A imagem sai da receita

- **Um gerador lê a receita** e escreve o Dockerfile da imagem (OCI), com a imagem de base fixada pelo hash e cada versão fixada.
- **Os hashes de cada download, por arquitetura,** ficam num arquivo ao lado da receita: o Mac roda o Linux ARM na máquina do Colima, e o CI, o Linux x86. Hoje o Makefile só fixa o Mac e o Linux x86.
- **O robô da receita confere** a receita antes de cada construção, como já faz no CI.
- **A construção é o único momento com internet,** numa rede normal, fora do escritório. O computador do dev nasce dessa imagem.
- **A imagem muda quando a receita muda.** A troca de versão de uma ferramenta passa a ser uma mudança na receita, com a prova da classe dela (ADR-0094).
- **A mesma imagem serve no Mac, no Linux e, um dia, na nuvem.**

## 3. A rede

- **Uma rede interna por dev** (`--internal`, com `gateway_mode_ipv4=isolated`): sem rota para fora, sem o endereço da máquina do Colima, e o DNS só resolve os contêineres dela. O Tiago não alcança o Kenji.
- **A porteira é a única saída.** Um contêiner pequeno e nosso, sem privilégios, ligado às redes internas (com o nome `porteira`) e a uma rede normal, que repassa uma porta só para a porta das mãos. Não é um proxy: não lê o pedido, não escolhe o destino e não guarda nada. A alfândega e a medida continuam na porta das mãos.
- **A porta das mãos continua em `127.0.0.1` no Mac.** A porteira a alcança pelo `host.lima.internal`, sem `sudo`. No Linux (o CI e, um dia, a nuvem), a porta escuta só no endereço do host na rede da porteira, nunca em todas as interfaces (ADR-0095).
- **Sem DNS de fora e sem proxy de pacotes.** A imagem traz o que o projeto usa, e o `uv sync` roda sem rede. Uma dependência nova é uma mudança na receita, pedida ao gerente.
- **A rede fechada passa a ter duas camadas:** o computador sem internet e a porta que recusa o pedido que mande o laboratório sair.
- **A sonda vira teste** (o ensaio de 28/nov, item 4 do levantamento), no Mac e no CI:
  - o DNS de fora não resolve, e a conexão para fora não abre;
  - a porta das mãos abre, pela porteira;
  - o Mac direto (`host.lima.internal`) não abre;
  - nenhum endereço da máquina do Colima (ou do host, no Linux) abre;
  - o contêiner do outro dev e o soquete do Docker não abrem.

## 4. As mãos e os robôs dentro do computador

- **O harness roda dentro, pelo `docker exec`.** O Claude Code, o Codex e o `agy` falam com a porta das mãos pela porteira, com a chave da sessão, como hoje. A chave de verdade nunca entra.
- **O nosso harness também:** ler, escrever e buscar passam a ser comandos no computador.
- **O repositório fica no volume do dev, e não numa pasta do Mac.**
  - **Entra por um pacote do git** (`git bundle`), copiado com o `docker cp`. Atualizar é um pacote novo e um `git fetch` dentro.
  - **O Mac nunca roda o `git` dentro dele,** porque um `.git/config` plantado roda comandos de quem o lê. O patch sai pelo `docker exec git diff`, como texto, e a revisão da oficina o confere como hoje.
- **Os robôs rodam no computador de quem os chamou.** O testador roda o código do dev; dentro do computador, isso deixa de depender do `sandbox-exec`.
- **O cercado do macOS fica de reserva,** para o sandbox de demonstração sem Docker. O escritório vivo exige o computador.

## 5. A Lívia e o Antigravity

- **A Lívia, o terceiro dev:**
  - a mente pelo Gemini 4 Neon, na OpenRouter. No M21, o Gemini desistiu numa chamada com ferramentas, então a prova de conformidade da mente vem antes;
  - as mãos pelo Antigravity com o Gemini 4 Neon, pela chave do Google, que o usuário cria com limite de gasto.
- **A arte:** a folha da Lívia, do mesmo jeito que a do Kenji. O usuário a desenha no Claude Design ou escolhe no gerador LPC.
- **O mundo 04** nasce com os três e os três computadores (ADR-0093, decisão 19).
- **A memória passa** (ADR-0094): o Tiago e o Kenji levam a memória do mundo 03 para o 04, por uma cópia explícita na criação do mundo (`make mundo-novo`, com a lista de quem continua). A organização, com a memória da pessoa no lugar da do mundo, fica para o plano dela.

## 6. A tela

- **O computador na mesa mostra o que roda nele:** desligado, ligado, o harness aberto ou o robô trabalhando. O monitor da sala já tem os estados da oficina (ADR-0080), e ganha o "ligado sem ninguém".
- **A tela do dev continua a da sessão,** com uma linha nova: em qual computador ela roda.
- **O fato novo, `workshop.computer.changed.v1`,** de visibilidade `observer`: o dev, o estado (`desligado`, `ligado`, `trabalhando`) e o que roda.

## 7. A criação: o telefone sem a linha

O M29 dá ao dev um telefone para falar com o usuário fora do Campsverso, e escolhe o canal. A criação do M28 é a parte que não depende do canal:
- **o robô `telefone`:** recebe a mensagem do dev ao usuário e confere o tamanho, os segredos (o mesmo padrão da revisão da oficina) e as palavras proibidas. Marca a mão levantada, quando a mensagem pede uma decisão, e a põe numa caixa de saída em arquivo;
- **a linha** (o e-mail, o Telegram ou o WhatsApp) vem no M29 e lê a caixa de saída.

O pedido sai como um "Para todos", com os três devs, e o gerente mescla uma entrega e arquiva as outras. É o primeiro uso do arquivar.

## 8. Contratos

- **O tipo novo `workshop.computer.changed.v1`** (§6).
- **Sem mudança nos outros.** O `harness` e o `model` já são livres no contrato, e o dev novo é um id do elenco.

## 9. Ordem do trabalho

0. **A janela pequena,** fora do marco: um push, com a troca do escritório vivo.
1. **O ensaio do computador, sem custo.** Os downloads têm o ok do usuário (28/nov): o Colima, o Lima e o Docker (só o comando) pelo Homebrew, a imagem da máquina que o Colima baixa ao ligar e a imagem de base. A rede já foi ensaiada (o item 4 do levantamento). Falta:
   - o contêiner sem privilégios e com a raiz só de leitura, com o Claude Code, o Codex e o `agy` rodando dentro;
   - o `make ensaio-maos --computador`, com o Claude Code e o Codex de verdade diante do modelo falso;
   - a memória de uma máquina com dois e com três contêineres, contra uma máquina por dev.
2. **A imagem pela receita:** o gerador, os hashes por arquitetura, o robô antes, a construção e o robô de novo dentro do computador.
3. **A porta do computador e o adaptador do Docker:** a oficina e as mãos pelo `docker exec`, o repositório pelo pacote do git, os robôs dentro e o patch que sai como texto.
4. **As provas pagas nos computadores,** com o ok: o Claude Code e o Codex, como no M27 (uns US$ 0,40).
5. **A Lívia:**
   - a prova da mente, com o Gemini 4 Neon pela OpenRouter;
   - o Antigravity no computador dela, com o ensaio grátis e a prova paga;
   - a arte, o elenco e o mundo 04, com a memória que passa.
6. **A tela:** o computador da mesa e o fato novo.
7. **O escritório vivo no mundo 04 por um dia,** a criação e o fechamento.

## 10. Testes do marco

- **Unidade:**
  - o gerador da imagem pela receita;
  - a porta do computador, contra o falso (um processo local no lugar do `docker exec`);
  - o patch que sai como texto, sem o `git` do Mac no repositório do computador;
  - a cópia da memória entre mundos;
  - o fato novo e o estado do computador na tela.
- **No Docker de verdade, no Mac e no CI:** o Ubuntu do CI já tem o motor, então a sonda de rede, a porteira, o pacote do git e o patch que sai rodam a cada push. No CI vai uma imagem pequena (a base, o Python e o `git`). A imagem cheia da receita se constrói num trabalho à parte, só quando a receita ou o gerador mudam.
- **Só no Mac:** o ensaio das mãos de verdade no computador.
- **De ponta a ponta:** o escritório com o computador falso no CI e um dia do mundo 04 no sandbox.
- **No navegador:** o computador da mesa com os estados.
- **O mundo intacto:** o `make check`, o `make ui-e2e`, as fitas e os soaks.

## 11. Custo

- **API:**
  - as provas nos computadores: uns US$ 0,40;
  - a prova da mente da Lívia e a do Antigravity: uns US$ 1;
  - a criação com os três devs e um dia do escritório vivo: uns US$ 10 a 20.
- **O teto proposto do M28 é de US$ 30,** cada etapa paga com o seu ok.
- **A chave do Google,** criada por você com limite de gasto, como as outras (as travas de gasto do `futuro.md` ainda não existem).
- **A memória do Mac:** a máquina do Colima com 8 GB, ligada com o escritório.
- **O CI:** a imagem cheia só se constrói quando a receita muda; os outros pushes usam a pequena.

## 12. Riscos

- **O contêiner na máquina dividida isola menos que uma máquina por dev.** *A resposta:* o contêiner sem privilégios e uma rede interna por dev; se parecer pouco, o plano B, uma máquina do Colima por dev, com o mesmo adaptador.
- **A porteira é código nosso no caminho.** *A resposta:* pequena, só repassa uma porta para um destino, e a sonda a prova no Mac e no CI.
- **O endereço da máquina do Colima na rede interna.** *A resposta:* o ensaio achou o furo, e a opção `isolated` do Docker o fechou; a sonda o confere a cada push.
- **O Colima é uma camada fina e de uma equipe pequena.** *A resposta:* por baixo estão o Lima (CNCF) e o motor do Docker; trocar o Colima pelo Podman ou pelo Docker Desktop muda só o contexto do comando `docker`.
- **A imagem cheia no CI é lenta.** *A resposta:* um trabalho à parte, só quando a receita muda.
- **A memória do Mac.** *A resposta:* os contêineres têm teto, e os tamanhos ficam na configuração e no arquivo do mundo.
- **O Antigravity no Linux ARM.** *A resposta:* o ensaio dele no computador da Lívia, antes da prova paga.
- **O Gemini com ferramentas pela OpenRouter.** *A resposta:* a prova da mente antes do elenco; se falhar, a mente da Lívia por outra rota, a decidir com você.
- **O escopo:** é o maior marco da v0.4. *A resposta:* a parte da Lívia (5) pode virar um M28b, se os computadores (1 a 4) levarem mais que o previsto.

## 13. Decisões (com a recomendação)

1. **A janela pequena antes do M28,** com os três itens da ADR-0094, decisão 19. *Recomendo.*
2. **Local primeiro:** um computador por dev no Mac, e a nuvem depois. *Recomendo.*
3. **A imagem OCI e o computador atrás de uma porta** (`ComputerPort`), com o adaptador do Docker e o falso. *Recomendo.*
4. **O motor do Docker, aberto:** no Mac, dentro da máquina do Colima; no Linux e no CI, nativo. Um contêiner sem privilégios por dev, e o plano B de uma máquina do Colima por dev. Ficam fora, com o motivo na ADR: a `container` da Apple, o Docker Sandboxes, o Tart, o Lima direto, o VMware e o Parallels. O Kubernetes vai para o `futuro.md`, para a nuvem. *Recomendo.*
5. **O computador sem internet:** uma rede interna por dev, a porteira como única saída e nenhum proxy de pacotes; a imagem traz tudo. *Recomendo.*
6. **A imagem gerada da receita,** com os hashes por arquitetura, conferida pelo robô do M27. *Recomendo.*
7. **O repositório no volume do dev,** um clone por dev que entra por um pacote do git, e o patch que sai como texto, sem o `git` do Mac nele. *Recomendo.*
8. **Os robôs no computador de quem chamou.** *Recomendo.*
9. **O cercado do macOS de reserva,** para o sandbox sem Docker; o escritório vivo exige o computador. *Recomendo.*
10. **O contêiner liga com o dev e para quando ele vai embora,** com o teto de 3 GB e 4 núcleos; a máquina do Colima, com 8 GB e 6 núcleos, liga com o escritório. *Recomendo.*
11. **A Lívia no M28,** com a prova da mente antes e o mundo 04 com os três. *Recomendo,* com o M28b de válvula.
12. **A memória passa por uma cópia explícita na criação do mundo.** A organização fica para o plano dela. *Recomendo.*
13. **O fato novo `workshop.computer.changed.v1`** e o computador da mesa com os estados. *Recomendo.*
14. **A criação é o telefone sem a linha** (o robô `telefone` e a caixa de saída), num "Para todos" com os três. *Recomendo.*
15. **O teto do M28 é de US$ 30.** *Recomendo.*
16. **O registro na ADR-0096.** *Recomendo.*

## 14. Como vai (29/nov, de madrugada)

As decisões tomadas no caminho e o que está feito estão no adendo da ADR-0096. Em uma linha: feitas a janela pequena e as partes 1 a 3 (o ensaio da rede, a imagem da receita, a porta do computador com o adaptador do Docker, a oficina e as três mãos lá dentro), o fato novo da parte 6 e o `make ensaio-maos COMPUTADOR=1`, que passou com o Claude Code e o Codex de verdade; faltam o computador que desliga com o dev, a mesa na tela, a Lívia, o mundo 04, as provas pagas, o dia do escritório vivo e a criação.

## 15. Como ficou (4/dez, o fechamento)

**O M28 está feito.** O "pronto quando" do começo, conferido:
- **os três devs trabalharam um dia de expediente** no escritório vivo, no mundo 04, cada um no seu computador (3/dez);
- **dentro do computador,** sem internet, sem a casa do usuário e sem as chaves. A sonda de rede, a porteira, o pacote do git e o patch rodam no CI a cada push, e o `make ensaio-maos COMPUTADOR=1` passou com as três mãos de verdade;
- **no Mac,** as mãos rodaram só pelo `docker exec`: o mundo 04 pede o computador, e sem ele o controlador não sobe;
- **a criação,** o robô `telefone`, foi feita pelos três num "Para todos" e revisada. O usuário mesclou o PR #8 do Kenji em 4/dez e arquivou os pedidos da Lívia e do Tiago, o primeiro uso do arquivar.

**O que se decidiu no fim** está no adendo de 3 e 4/dez da ADR-0096:
- o motivo de parada do Gemini em minúsculas, que derrubou a primeira sessão da Lívia;
- o quarto degrau da linha das pessoas, para o terceiro robô;
- o nome do dev no título e no autor do commit de cada PR.

**O custo:** uns US$ 4,31 de API, contra o teto de US$ 30 e a estimativa de US$ 11 a 21 (§11). A criação custou US$ 2,25 nas mãos dos três devs, mais US$ 0,31 do revisor.

**A parte da Lívia não virou um M28b.** Os computadores e a Lívia ficaram prontos no mesmo dia, 29/nov. O que atrasou o fim do marco foi a viagem do usuário, e não o trabalho.

**Fica para o M29,** da revisão do #8: o nome do arquivo na caixa de saída é aleatório, e o robô só diz o primeiro motivo da recusa.

## Fontes

- O motor do Docker: [as redes do tipo bridge e a opção `--internal`](https://docs.docker.com/engine/network/drivers/bridge/) e [o projeto Moby](https://github.com/moby/moby).
- [O Colima](https://github.com/abiosoft/colima) e o Lima: [a rede, com o `host.lima.internal` que chega ao `127.0.0.1` do Mac](https://lima-vm.io/docs/config/network/user/), [a versão 2.3](https://cncf.io/blog/2026/11/08/lima-v2-3-native-on-windows-vmnet-on-linux-and-menu-tui), [o Lima no GitHub Actions](https://lima-vm.io/docs/examples/gha/) e [os agentes dentro do Lima](https://lima-vm.io/docs/config/ai/inside/).
- Os que saíram: [a `container` da Apple](https://github.com/apple/container) e a [discussão #1170](https://github.com/apple/container/discussions/1170), sobre a rede sem internet; o [Docker Sandboxes](https://docs.docker.com/ai/sandboxes/), com [a instalação](https://docs.docker.com/ai/sandboxes/install/) e [as regras de rede](https://docs.docker.com/ai/governance/local/network-rules/); [o Tart](https://www.scaleway.com/en/docs/tutorials/run-manage-linux-vm-on-apple-silicon-tart/); [o VMware grátis](https://www.computerworld.com/article/3604503/vmware-makes-workstation-and-fusion-free-for-everyone.html) e [os planos do Parallels](https://parallels.com/products/desktop/buy/).
- Para a nuvem: [o agent-sandbox do Kubernetes](https://agent-sandbox.sigs.k8s.io/docs/use-cases/examples/docker-sbx/).
- [O Antigravity CLI no Linux ARM](https://learn.arm.com/install-guides/antigravity/) e [o relato da falha por memória](https://discuss.ai.google.dev/t/solution-to-tcmalloc-memory-size-error-when-it-is-installed-antigravity-cli-in-chromebook-with-linux-arm-64/166801).
- O plano macro da v0.4 (§1, §4, §5 e §6), a ADR-0093 (as decisões 15 e 19), a ADR-0094 (a decisão 19 e as consequências), a ADR-0095 (a decisão 10 e o adendo) e o `futuro.md`.
