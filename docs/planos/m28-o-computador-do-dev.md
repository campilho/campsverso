# Plano do M28 — o computador do dev

*Proposto em 28/nov/2026, à noite, depois do fechamento do M27. Espera a aprovação do usuário. As decisões vão para a ADR-0096.*

**Em uma frase:** cada dev ganha uma máquina só dele, isolada e persistente, onde moram o repositório, as ferramentas da receita e as sessões dos harnesses; a porta das mãos e as chaves ficam no Mac, e a Lívia entra no escritório com o Antigravity dentro do computador dela.

**Pronto quando** (o plano macro, §1): o dev trabalha um dia inteiro no computador dele, sem tocar no Mac do usuário fora dessa máquina. Na prática:
- **os três devs** (o Tiago, o Kenji e a Lívia) trabalham um dia de expediente no escritório vivo, no mundo 04, cada um no seu computador;
- **dentro da máquina:** não há internet, a casa do usuário não existe e as chaves não entram. A única saída é a porta das mãos;
- **no Mac:** as mãos não abrem nenhum processo fora do `container exec` da máquina do dev;
- **a criação do M28** é feita, revisada e mesclada.

## O que o levantamento mostrou

Lido em 28/nov, à noite. As fontes estão no fim.

1. **O Mac:** macOS 27.0.1, Apple silicon, 18 GB de memória, 11 núcleos e 196 GB livres. Nenhuma ferramenta de máquina virtual está instalada.
2. **A ferramenta `container` da Apple** (código aberto, Apache 2.0; a 1.7.1, de 6/nov):
   - roda cada contêiner Linux numa máquina virtual leve, com o próprio IP;
   - pede Apple silicon e o macOS 26 ou mais novo;
   - tem redes isoladas desde o macOS 26: uma máquina numa rede não alcança as das outras;
   - a rede sem internet (`container network create --internal`) está na referência dos comandos, mas o guia de rede não a explica. Numa discussão de fevereiro, um mantenedor a recomendou, sem DNS, e um usuário disse que ela não funcionou para ele;
   - o contêiner chega a um serviço do Mac em `127.0.0.1` por um nome (`container system dns create … --localhost`), que pede o `sudo` uma vez;
   - a máquina parada guarda o disco (`container stop` e `container start`), e há volumes com nome e limites de CPU e de memória.
3. **O Tart** (macOS e Linux, também no Virtualization.framework) passou para a OpenAI em 2026. A licença é a Fair Source (FSL), livre no uso pessoal. É o plano B.
4. **O Antigravity CLI tem versão para Linux ARM64,** com instalador próprio e modo sem interface. Há um relato de falha por memória em kernels de 39 bits (Chromebooks), a conferir na máquina.
5. **O que já existe no repositório:**
   - a receita do computador, a criação do M27 (`tools/computador/receita.yaml`), com o robô que a confere;
   - a porta das mãos em três línguas, com a alfândega e a medida (ADR-0095);
   - o `make ensaio-maos`, que põe cada harness de verdade diante de um modelo falso;
   - as mãos do Antigravity, prontas desde o M27, sem sessão de verdade.
6. **O que espera o M28 nas ADRs:**
   - a porta das mãos vai escutar onde a máquina a alcance, e nunca em todas as interfaces (ADR-0095);
   - o perfil do cercado com `(deny default)`, os serviços Mach e os Apple Events ficam com a máquina (ADR-0095 e `futuro.md`);
   - a memória do Tiago e do Kenji deveria passar para o mundo novo (ADR-0094);
   - uma janela pequena de versões antes do M28 (ADR-0094, decisão 19).

## Antes do M28: a janela pequena (ADR-0094)

Um trabalho próprio, fora do marco, com a prova da classe de cada item:
- **o teto `anthropic<2`** no `pyproject` dos adaptadores (classe B: o `make check`, o `make ui-e2e` e as fitas);
- **o `opentelemetry-api` 1.45.2,** a correção de segurança moderada (uma linha do `uv.lock`);
- **a idade mínima dentro das ferramentas:** `exclude-newer = "7 days"` no uv e `minimumReleaseAge` no pnpm.

Os saltos grandes (o SDK do Claude, o Codex e os outros do retrato de 28/nov) esperam a revisão da v0.5. A janela é mais um push, com a troca do escritório vivo pelo supervisor.

## 1. A máquina

- **Uma máquina por dev, local, no Mac.** A nuvem fica para quando o escritório precisar viver com o Mac desligado.
- **A ferramenta:** a `container` da Apple, se o ensaio confirmar a rede (§3); se não, o Tart.
- **Persistente:** o disco fica entre um dia e outro. A máquina liga quando o dev senta para trabalhar e desliga quando ele vai embora.
- **O tamanho:** 3 GB de memória e 4 núcleos por máquina, no arquivo do mundo. Com as três ligadas, 9 GB dos 18.
- **O que mora nela:**
  - um clone do repositório, um só por dev, com um ramo por pedido. Hoje é um clone novo por pedido;
  - as ferramentas da receita (o Python, o `uv`, o Node, o `pnpm`, o `nats-server`, o Claude Code, o Codex e o `agy`);
  - a casa do dev, com o cache das ferramentas.
- **O que nunca entra:** as chaves dos laboratórios, o `.env`, o `privado/`, o `data/`, o `~/.ssh` e o login do usuário (a receita já o diz).
- **O navegador:** o Chromium do Playwright, para os testes da tela que o dev rodar. Não há web.

## 2. A imagem sai da receita

- **Um gerador lê a receita** e escreve o arquivo de construção da imagem, com cada versão fixada e o hash de cada download.
- **O robô da receita confere** a receita antes de cada construção, como já faz no CI.
- **A construção é o único momento com internet,** numa rede própria, fora do escritório. A máquina do dev nasce dessa imagem.
- **A imagem muda quando a receita muda.** A troca de versão de uma ferramenta passa a ser uma mudança na receita, com a prova da classe dela (ADR-0094).

## 3. A rede

- **A máquina fica numa rede sem internet** (`--internal`). A única saída é a porta das mãos.
- **A porta continua em `127.0.0.1`.** A máquina a alcança pelo nome mapeado (o `sudo` uma vez, pelo usuário). Se o mapeamento não alcançar uma rede interna, a porta escuta só no endereço do Mac nessa rede, nunca em todas as interfaces (ADR-0095).
- **Sem DNS de fora e sem proxy de pacotes.** A imagem traz o que o projeto usa, e o `uv sync` roda sem rede. Uma dependência nova é uma mudança na receita, pedida ao gerente.
- **A alfândega e a medida continuam na porta,** como no M27. A rede fechada passa a ter duas camadas: a máquina sem internet e a porta que recusa o pedido que mande o laboratório sair.
- **O ensaio, antes de tudo:** a rede interna, o nome da porta, o DNS que não resolve, a conexão para fora que não abre e a porta que abre. Se a `container` falhar em algum deles, o Tart com a rede restrita dele.

## 4. As mãos e os robôs dentro da máquina

- **O harness roda dentro, pelo `container exec`.** O Claude Code, o Codex e o `agy` falam com a porta das mãos no Mac, com a chave da sessão, como hoje. A chave de verdade nunca entra.
- **O nosso harness também:** ler, escrever e buscar passam a ser comandos na máquina.
- **O repositório fica no disco da máquina, e não numa pasta do Mac.** O Mac nunca roda o `git` dentro dele, porque um `.git/config` plantado roda comandos de quem o lê. O patch sai pelo `container exec git diff`, como texto, e a revisão da oficina o confere como hoje.
- **Os robôs rodam no computador de quem os chamou.** O testador roda o código do dev; dentro da máquina, isso deixa de depender do `sandbox-exec`.
- **O cercado do macOS fica para os testes e o CI,** no Linux sem máquina e no sandbox de demonstração. O escritório vivo exige o computador.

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
1. **O ensaio das máquinas, sem custo.** Os downloads precisam do seu ok, um por um: a `container` (o instalador da Apple pede a sua senha) e a imagem de base do Ubuntu. Com eles: a rede interna, o nome da porta e a sonda dentro da máquina. Depois, o `make ensaio-maos --computador`, com o Claude Code e o Codex de verdade diante do modelo falso. O ensaio decide entre a `container` e o Tart.
2. **A imagem pela receita:** o gerador, o robô antes, a construção e o robô de novo dentro da máquina.
3. **O adaptador do computador:** a oficina e as mãos pelo `container exec`, os robôs dentro e o patch que sai como texto.
4. **As provas pagas nas máquinas,** com o ok: o Claude Code e o Codex, como no M27 (uns US$ 0,40).
5. **A Lívia:**
   - a prova da mente, com o Gemini 4 Neon pela OpenRouter;
   - o Antigravity na máquina dela, com o ensaio grátis e a prova paga;
   - a arte, o elenco e o mundo 04, com a memória que passa.
6. **A tela:** o computador da mesa e o fato novo.
7. **O escritório vivo no mundo 04 por um dia,** a criação e o fechamento.

## 10. Testes do marco

- **Unidade:**
  - o gerador da imagem pela receita;
  - o adaptador do computador, contra uma máquina falsa (um processo local no lugar do `container exec`);
  - o patch que sai como texto, sem o `git` do Mac no repositório da máquina;
  - a cópia da memória entre mundos;
  - o fato novo e o estado do computador na tela.
- **Na máquina de verdade, só no Mac** (como a sonda do cercado): a sonda de rede dentro da máquina e o ensaio das mãos.
- **De ponta a ponta:** o escritório com o computador falso no CI e um dia do mundo 04 no sandbox.
- **No navegador:** o computador da mesa com os estados.
- **O mundo intacto:** o `make check`, o `make ui-e2e`, as fitas e os soaks.

## 11. Custo

- **API:**
  - as provas nas máquinas: uns US$ 0,40;
  - a prova da mente da Lívia e a do Antigravity: uns US$ 1;
  - a criação com os três devs e um dia do escritório vivo: uns US$ 10 a 20.
- **O teto proposto do M28 é de US$ 30,** cada etapa paga com o seu ok.
- **A chave do Google,** criada por você com limite de gasto, como as outras (as travas de gasto do `futuro.md` ainda não existem).
- **A memória do Mac:** 9 GB com as três máquinas ligadas.

## 12. Riscos

- **A `container` é nova e a rede interna mal documentada.** *A resposta:* o ensaio antes de tudo, e o Tart de plano B.
- **O nome da porta pede o `sudo`.** *A resposta:* você roda uma vez, com o comando escrito no plano da parte 1. O Claude Code nunca usa a sua senha.
- **A memória do Mac.** *A resposta:* a máquina só liga com o dev trabalhando, e o tamanho fica no arquivo do mundo.
- **O Antigravity no Linux ARM.** *A resposta:* o ensaio dele na máquina da Lívia, antes da prova paga.
- **O Gemini com ferramentas pela OpenRouter.** *A resposta:* a prova da mente antes do elenco; se falhar, a mente da Lívia por outra rota, a decidir com você.
- **O escopo:** é o maior marco da v0.4. *A resposta:* a parte da Lívia (5) pode virar um M28b, se as máquinas (1 a 4) levarem mais que o previsto.

## 13. Decisões (com a recomendação)

1. **A janela pequena antes do M28,** com os três itens da ADR-0094, decisão 19. *Recomendo.*
2. **Local primeiro:** uma máquina por dev no Mac, e a nuvem depois. *Recomendo.*
3. **A `container` da Apple, com o Tart de plano B,** decidido pelo ensaio. *Recomendo.*
4. **A máquina sem internet,** com a porta das mãos como única saída, sem proxy de pacotes; a imagem traz tudo. *Recomendo.*
5. **A imagem gerada da receita,** conferida pelo robô do M27. *Recomendo.*
6. **O repositório no disco da máquina,** um clone por dev, e o patch que sai como texto, sem o `git` do Mac nele. *Recomendo.*
7. **Os robôs no computador de quem chamou.** *Recomendo.*
8. **O cercado do macOS só para os testes e o CI;** o escritório vivo exige o computador. *Recomendo.*
9. **A máquina liga com o dev e desliga quando ele vai embora,** com 3 GB e 4 núcleos. *Recomendo.*
10. **A Lívia no M28,** com a prova da mente antes e o mundo 04 com os três. *Recomendo,* com o M28b de válvula.
11. **A memória passa por uma cópia explícita na criação do mundo.** A organização fica para o plano dela. *Recomendo.*
12. **O fato novo `workshop.computer.changed.v1`** e o computador da mesa com os estados. *Recomendo.*
13. **A criação é o telefone sem a linha** (o robô `telefone` e a caixa de saída), num "Para todos" com os três. *Recomendo.*
14. **O teto do M28 é de US$ 30.** *Recomendo.*
15. **O registro na ADR-0096.** *Recomendo.*

## Fontes

- [A ferramenta `container` da Apple](https://github.com/apple/container): o README, o [guia de rede](https://github.com/apple/container/blob/main/docs/networking.md), a [integração com o Mac](https://github.com/apple/container/blob/main/docs/host-integration.md), a [referência dos comandos](https://github.com/apple/container/blob/main/docs/command-reference.md), a [versão 1.7.1](https://github.com/apple/container/releases/latest) e a [discussão #1170](https://github.com/apple/container/discussions/1170), sobre a rede sem internet.
- [O Tart](https://www.scaleway.com/en/docs/tutorials/run-manage-linux-vm-on-apple-silicon-tart/) e [a nota sobre a OpenAI e a licença](https://computingforgeeks.com/install-tart-macos-linux-vms-apple-silicon/) (fontes secundárias; a licença a conferir no repositório).
- [O Antigravity CLI no Linux ARM](https://learn.arm.com/install-guides/antigravity/) e [o relato da falha por memória](https://discuss.ai.google.dev/t/solution-to-tcmalloc-memory-size-error-when-it-is-installed-antigravity-cli-in-chromebook-with-linux-arm-64/166801).
- O plano macro da v0.4 (§1, §4, §5 e §6), a ADR-0093 (as decisões 15 e 19), a ADR-0094 (a decisão 19 e as consequências), a ADR-0095 (a decisão 10 e o adendo) e o `futuro.md`.
