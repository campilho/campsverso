# CLAUDE.md — Campsverso

Campsverso é uma plataforma de simulação orientada a eventos para agentes de IA autônomos que vivem em mundos 2D. Cada mundo é um **cartucho** (fazenda, estúdio, startup…) rodando sobre um **kernel** genérico. A versão publicada é a **v0.4.0 "O escritório que constrói a si mesmo"** (`docs/versoes/v0.4.0.md`; aceite em `docs/aceite-v0.4.md`; o fechamento é a ADR-0099), descrita abaixo. As anteriores: a v0.3.0 "A fazenda sofisticada" (`docs/versoes/v0.3.0.md`, ADR-0076: a Fazenda Morada do Sol, ver e assistir, a economia e o clima em `libs/economy` e `libs/climate`, os controladores e a medição com o script 3, o oráculo, a prova e o juiz, os ajudantes e a terceira arena), a v0.2.0 "A possessão" (o controlador LLM, a memória, a arena e a Boa Vista; ADR-0065) e a v0.1.0 "Fazenda do Camps" (um avatar, nenhum LLM). A v0.4, o escritório que constrói a si mesmo (plano macro em `docs/planos/v0.4-macro.md`, ADR-0077), foi do M23 ao M30: a vista de cima com arte LPC e em tempo real; o dev é sempre um LLM (com um script de reserva) e nenhum humano o assume; o humano entra como o gerente, fala com o dev e escreve os pedidos no quadro; dentro do mundo, quem age com um modelo é uma pessoa, e um robô nunca tem modelo; fora do mundo, serviços com modelo leem e respondem, e não agem (a regra 3 reescrita na ADR-0094); sem corridas, o teste de cada marco é uma criação do dev usada no marco seguinte. A bancada na fazenda e a rodada 3 foram para a "fazenda 4" do `futuro.md`. O M23, o escritório, está feito (ADR-0078; o passo de tela na ADR-0079); o M24, o dev pensa e cria, está feito (plano em `docs/planos/m24-o-dev-pensa-e-cria.md`, ADR-0080; o tick de 250 ms na ADR-0081, a arte nova na ADR-0082): a mente com rotina, a oficina isolada, a entrega num patch e o testador como o primeiro robô, que o dev chama. O M25, o ciclo fecha, está feito (plano em `docs/planos/m25-o-ciclo-fecha.md`, ADR-0083): o PR que o dev abre e só o humano mescla, o revisor de outra família fora do mundo, o auto-update do escritório vivo (só com o CI verde e avisado na tela), a convocação do dev fora do expediente (ADR-0086), o briefing como a segunda criação, a tela retrô do escritório (ADR-0087) e a luz da sala (ADR-0088). O M26, o Claude Code, está feito (plano em `docs/planos/m26-o-claude-code.md`, ADR-0089): as mãos do dev atrás da `HandsPort` (o nosso harness ou o Claude Code pelo Claude Agent SDK, escolhidos na prancheta com o modelo; o padrão do escritório vivo é o Claude Code com o Opus 5.5), o cercado e a porta das mãos, a comparação (`docs/arena/m26-as-maos.md`), a tela da sessão do dev e o conector do Codex como a criação; o `pyright` na oficina (ADR-0090) e os testes em paralelo (ADR-0091). Antes do M27, o bloco das telas do Claude Design está feito (plano em `docs/planos/as-telas-do-claude-design.md`, ADR-0092): o gerente é o Camps, de blazer, e o dev, o Tiago (o id `tiago`; o escritório vivo no mundo `office-campsverso-02`); o monitor maior, as fichas quadradas com a devolução até 1.000 caracteres (`office.ticket.returned.v2`), a tela do dev em fósforo verde (VT323), as janelas no padrão da tela e a fila. O M27, o Codex e o Kenji, está feito (plano em `docs/planos/m27-o-codex-e-o-antigravity.md`, ADR-0093 com as emendas de 23 e 28/nov; a rede fechada na ADR-0095): a porta das mãos em três línguas, o Codex (o pacote fixado pelo `make tools-maos`, as ferramentas do mundo pelo `/mcp` da porta), o Kenji como o segundo dev (a mente pelo Astra da OpenRouter, o sistema padrão Codex com o Astra), o dev e o sistema independentes (o catálogo dos sistemas no `office.yaml`: qualquer dev com qualquer sistema), o "Para quem" e o "Para todos" na prancheta, a conversa com ações (`agir`), a comparação entre sistemas (`docs/arena/m27-os-sistemas.md`), o mundo 03 (`office-campsverso-03`, com o ramo de cada dev), o dev que só responde ao gerente (o laço de 24/nov), a rede fechada das mãos (a alfândega da porta, a medida das ferramentas do provedor e o cercado sem soquetes locais, com o `make ensaio-maos`), o revisor pela família do modelo do dev e o arquivar o pedido (`office.ticket.archived.v1`); a criação foi a receita do computador do dev (`tools/computador/receita.yaml`, o PR #6 do Kenji). A Lívia e o Antigravity vão para o M28, no computador do dev: o `agy` abre portas locais que o `sandbox-exec` não isola. O M28, o computador do dev, está feito (plano em `docs/planos/m28-o-computador-do-dev.md`, ADR-0096): um contêiner por dev no motor do Docker (no Mac, dentro da máquina do Colima), sem internet, com a porteira como única saída para a porta das mãos, a imagem gerada da receita e a Lívia no mundo 04 (a terceira dev, na folha do Claude Design; a mente pelo Gemini 4 Neon da OpenRouter e o sistema padrão Antigravity; o mundo `office-campsverso-04`, com a memória do Tiago e do Kenji copiada do 03 pelo `make mundo-novo`). A criação foi o robô `telefone`, a parte do telefone sem a linha, num "Para todos" com os três devs: o PR #8 do Kenji, mesclado, e os pedidos da Lívia e do Tiago arquivados; desde o fechamento, o PR leva o nome do dev no título e no autor do commit (`codehost.names` no mundo). O M29, o telefone, está feito (plano em `docs/planos/m29-o-telefone.md`, ADR-0098; o relatório em `docs/arena/m29-o-telefone.md`): o dev levanta a mão no mundo (a pergunta, as opções e o que faz se ninguém responder), e o gerente leva a pergunta ao celular do usuário pelo Telegram, atrás da `PhonePort` (só o gerente telefona); a central `services/phone`, com as cotas, o fusível, o horário e o pareamento; a mente do gerente (`gerente_escritorio`), que responde pelo quadro ou liga; os comandos da rua (`/estado`, `/abrir`, `/fechar`, `/parar`, `/religar`, `/quieto` e `/resumo`) e o recado; cada trava atingida vira o fato `office.limit.reached.v1`, lido pelo `make travas`. A criação foi o robô `resumo` (o PR #13 da Lívia), que a central manda às 18:00 dos dias de expediente. O M30 fechou a versão em 6/dez (plano em `docs/planos/m30-o-fechamento-da-v0.4.md`, ADR-0099): os critérios conferidos, as notas e a tag, com cinco itens conhecidos deixados para depois nas notas (as dependências ao subir, o supervisor por versão, o revisor que lê as mãos, a foto na chegada e os nomes no resumo); os três primeiros foram consertados no mesmo dia (ADR-0100). A v0.5, o escritório que trabalha sozinho (plano macro em `docs/planos/v0.5-macro.md`, ADR-0101, de 7/dez), vai do M31 ao M39 (a equipagem entrou como o M38 na emenda de 21/dez): a base (as dependências, a segurança que não usa modelo e a instalação pelo README), o escritório que não para (o pedido que atravessa sessões, o Mac que dorme, o supervisor que sobe sozinho e o teto por projeto), as pessoas e as portas (o login, os papéis, a rede de casa e os assentos), a ficha, o projeto (o ramo do projeto, a integração sem o humano por quatro travas, a homologação e a alçada do gerente), o FOS 9000, a reunião e a meta, e o exame, que é o marco zero do Camps Research Studio; o `main` continua só do humano, e a medida da versão são os níveis de autonomia, com a meta no N3. Cada marco começa pelo plano dele. O M31, a base, está feito (plano em `docs/planos/m31-a-base.md`, ADR-0102, fechado em 13/dez): o registro das dependências (`tools/dependencias/registro.yaml` e `docs/arquitetura/dependencias-externas.md`), a consulta nossa à rede e o robô `dependencias` sem rede no `make dependencias` (a criação foi o PR #14 do Kenji), os avisos do GitHub com a submissão das duas travas, as regras `S` do `ruff`, a constituição maior, o `SECURITY.md`, o README em níveis para um agente com o `make conferir`, e a janela das versões (o FastAPI 0.165 e o gerador dos contratos 0.108; o TypeScript 7 espera); a prova da instalação na máquina de outra pessoa ficou pendente. O M32, o escritório que não para (plano em `docs/planos/m32-o-escritorio-que-nao-para.md`, ADR-0103), tem as partes 1 a 5 feitas desde 13/dez: os consertos e o cancelar, a sessão das mãos como fato do mundo (`office.session.opened.v1` e `closed.v1`, com a nota de passagem), o detector de trava sem modelo e a reflexão, o estado `travado` com os freios do gerente (o "Pausar a sessão" e o `/pausar`), a troca que pede a pausa às mentes, o sono do Mac no diário do supervisor, o supervisor como serviço do usuário (`make escritorio-instalar`; o escritório vivo roda pelo `launchd` desde 14/dez), o teto que pausa (o pedido estacionado pelo dev, o `pause_sessions` e o aviso aos 80%) e o `make medida`; faltam as provas (o sono, o pedido grande e a semana útil) e o fechamento. O M33, as pessoas e as portas, tem o plano aprovado em 14/dez (`docs/planos/m33-as-pessoas-e-as-portas.md`, ADR-0104): o login com o `scrypt`, os papéis decididos no servidor, a sessão num cookie assinado, a rede de casa com HTTPS e os assentos no kernel. As partes 1 e 2 estão feitas desde 15/dez: as pessoas (`make pessoa`) e a entrada com a sessão assinada; os papéis em `config/papeis.yaml`, o comando em nome da pessoa (`human/<login>`) e um assento por vez no kernel (o `take` e o `seat_taken`); o login ainda não está ligado no escritório vivo. A parte 3 está feita desde 15/dez: o `make certificado` (a autoridade presa ao nome do Mac e à rede de casa), o gateway na rede de casa só por HTTPS e com o login (`gateway.lan`, porta 8766) e o toque longo que abre o menu. O M34, a ficha, está feito (plano em `docs/planos/m34-a-ficha.md`, ADR-0105, de 16/dez): cada pessoa do mundo tem uma ficha (`cartridges/office_campsverso/fichas/<id>.yaml`, o schema em `contracts/data/ficha.v1.schema.json`), com o nome, o cartão, a mente e as mãos padrão (o mundo troca por cima), o plantão, as permissões por tipo de controlador, a alçada do gerente, as funções na equipe e os limites; o `codehost.names` e os nomes da tela vêm dela. O kernel recusa com `not_permitted` a ação que a ficha não dá, para qualquer cartucho; os papéis do escritório são a tabela `roles:` do `office.yaml`. A mente do gerente pausa um dev em laço e não aceita, não devolve, não arquiva nem escreve pedidos; o convocar foi para o M35. O gateway serve `/fichas`, com as instruções que a mente publica (`cognition.instructions.published.v1`) e as memórias por pergunta e resposta no NATS (`live.mind.memories.<avatar>`), com a guarda dos papéis em `config/papeis.yaml`. O M35, o projeto, tem o plano aprovado em 17/dez (`docs/planos/m35-o-projeto.md`, ADR-0106) e as partes 1 a 6 feitas desde 19/dez: o projeto e o plano como dado no quadro (`docs/projetos/<projeto>/plano.yaml`, o schema em `contracts/data/plano.v1.schema.json`), o ramo `projeto/<projeto>`, a entrega que entra nele sozinha por quatro travas (o CI, a constituição, o revisor sem achado grave e o aceite, os dois últimos presos ao commit), a constituição em duas classes (a segunda só com a alçada do plano), o PR final que só o humano mescla e o teto por projeto na guarda, que pausa o projeto aos 100%; o custo do revisor passou a contar nos tetos. O gerente tem dois andares: a rotina e a decisão, com o Fable 5.2 (a prova em `docs/arena/m35-a-decisao-do-gerente.md`), que aceita, devolve, divide ou pergunta ao proprietário pelo telefone (`ask_owner`); o convocar pela regra, de fora da sala; o `/teto` no telefone; e a rodada de ajustes no mesmo projeto (`adjust_project`). A parte 6 está feita desde 19/dez: a homologação, em que o supervisor sobe cada ponta do ramo num contêiner sem internet, roda os testes da tela, deixa o mundo de demonstração em `127.0.0.1:8767` (por uma entrada que tira os cookies) e manda a foto ao telefone; a ponta que falha abre um pedido de conserto. Faltam a 7 (o primeiro projeto) e o fechamento. Em 19/dez, o usuário mudou a ordem (a emenda da ADR-0101): as provas do M31 e do M32 vão para o M38, as telas novas do projeto (`docs/design/briefing-projeto.md`) entram no M37, e o M36, o FOS 9000, começou, com o plano aprovado no mesmo dia (`docs/planos/m36-o-fos-9000.md`, ADR-0107): a sala dele está no mapa `fos` (`map: fos`, 32 × 16, no demo; o 04 fica na reforma), com a oficina de nove apoios, e a tela rola no zoom de sempre quando a sala é maior que ela. As partes 1 a 5 estão feitas desde 20/dez: o serviço `services/knowledge`, com o acervo por organização (a busca por palavras, a Revisão, o Registro e os arquivos), a janela da tela (a tecla O), as respostas com as fontes conferidas por código e o teto de US$ 10 por mês, a ferramenta `perguntar_ao_fos` nas quatro mãos, as regras da casa nas instruções dos devs e do gerente (lidas de manhã, só num mundo com `organization`), o "vale para todos" e as memórias dos devs, lidas do arquivo. A prova das quarenta perguntas passou em 20/dez (o Sonnet 5.5, 39 de 40; `docs/arena/m36-as-perguntas-do-fos.md`). O escritório vivo roda o mundo `office-campsverso-05` desde 20/dez, com a memória do Tiago, do Kenji e da Lívia copiada do 04. Faltam o uso de verdade e o fechamento. O M37, a reunião e a meta, tem o plano aprovado em 20/dez (`docs/planos/m37-a-reuniao-e-a-meta.md`, ADR-0108) e as partes 1 a 5 feitas no mesmo dia: a reunião como entidade do mundo (`meeting`), conduzida pelo kernel, com a vez, os tetos e três tipos (a abertura, o repasse e a de rota; as duas últimas se chamam sozinhas só no mapa que liga o `meetings.automatic`); o projeto que começa num texto livre (`office.project.requested.v1`), com até cinco perguntas ao proprietário, a especificação (`contracts/data/especificacao.v1.schema.json`), o teto com uma sugestão e o plano que cobre cada história; as telas do projeto, com o mural, o placar e a placa das rodadas; e a voz dos devs (`meeting_voice.py` no controller-runner, os textos em `reuniao.yaml`), com o custo no projeto e a mesa da decisão que espera a reunião de rota. Fora da reunião, um dev continua respondendo só ao gerente. A prova da abertura passou no mesmo dia, por US$ 0,45 (`docs/arena/m37-a-abertura.md`). Faltam a abertura de verdade e o fechamento. O exame e o fechamento, o M39 (era o M38 até 21/dez), têm o plano aprovado em 20/dez (`docs/planos/m39-o-exame-e-o-fechamento.md`, ADR-0109) e a parte 1, as lacunas, feita no mesmo dia, sem modelo: o `cartucho.yaml` de cada cartucho (quem ele estende e a tela que ele pede; o gateway acha o mapa e a arte pela pasta), o `product` e os `parameters` no pedido, a homologação no mundo e nos testes que o plano diz (`homologation`), o gabarito em Python, o nível de autonomia no `make medida` e o ensaio do encaixe, com um cartucho de mentira. A imagem do computador passou a depender só dos pacotes de fora das travas, então um cartucho novo não pede outra. O ensaio com a tela da ficha terminou em 25/dez (`docs/arena/m39-o-ensaio.md`, o nível N1), e os consertos dele estão feitos (`docs/planos/m39-os-consertos-antes-do-exame.md`, ADR-0112): o CI vermelho volta sozinho a quem fez, a conta de um laboratório sem crédito estaciona o pedido e pergunta ao proprietário, a ponta que falhou na homologação é julgada de novo e a parte A da tela 5. Faltam o exame e o fechamento; nenhuma versão muda durante o exame. Antes deles, o M38, a equipagem, está feito (plano em `docs/planos/m38-a-equipagem.md`, ADR-0110, fechado em 23/dez; o estudo em `docs/planos/v0.5-os-modelos-e-o-esforco.md`): cada dev com um perfil de executar e outro de planejar na ficha (`hands` e `hands.plan`: o modelo e o esforço das mãos), o desenho antes do plano, o dev da OpenAI que planeja com o GPT-6.3 Astra, o conserto que sobe de perfil, a DeepSeek nas duas portas, e a OpenAI e o Google direto na porta de modelo (o `direto:` no arquivo do mundo; a emenda de 22/dez). Quatro devs, um por laboratório, no mundo 06, que o escritório vivo roda desde 22/dez: o Tiago (o Opus 5.6 medium nas mãos), o Rafael (no lugar do Kenji; o GPT-6.2 Sol), a Lívia (o Neon high) e a Mei (a DeepSeek). Os perfis saíram da prova dos perfis (`make perfis-prova`, `docs/arena/m38-os-perfis.md`). O lote da noite ficou para depois. A reforma do escritório (ADR-0097; a planta da sessão de arte em `docs/design/briefing-arte-reforma.md`, §7) é a variante `reforma` do mapa (`map: reforma`): o mundo 03 fica na planta de sempre, e o demo e o 04 nascem na nova.

O projeto também é material de aprendizado e de publicações. Clareza, testes e registro das decisões importam tanto quanto o código.

## Documentos de referência

Leia antes de qualquer tarefa não trivial, nesta ordem:

1. `docs/arquitetura/escopo-v0.1.md` — o que construir agora, marcos e critérios de aceite
2. `docs/arquitetura/fazenda-camps-biblia-v0.1.md` — regras e números do mundo
3. `docs/arquitetura/contratos-eventos-v0.md` — envelope, eventos, barramento, portas
4. `docs/arquitetura/kernel-gestao-do-tempo.md` — relógio e políticas de tempo
5. `docs/arquitetura/pesquisa-componentes-plataforma-simulacao.md` — bibliotecas avaliadas
6. `docs/arquitetura/catalogo-eventos-v0.1.md` — eventos e comandos da v0.1 (depois do M0, guia de leitura dos schemas em `contracts/`)
7. `docs/arquitetura/fazenda-boa-vista-biblia.md` — a fazenda 2 do M13: números, regras visíveis e ocultas, o fazendeiro-script 2
8. `docs/arquitetura/fazenda-morada-do-sol-biblia.md` — a fazenda 3 do M16: o ano e as estações, o mapa com raio e marcos e as variantes b, c e d (M19 e M21), os canteiros que voltam a ser grama, as regras ocultas R-001 a R-004, o fazendeiro-script 3 e o oráculo (§16)
9. `docs/arquitetura/escritorio-campsverso-biblia.md` — o escritório do M23 (ADR-0078): o tempo real, a sala, o elenco, o pedido no quadro e os scripts
10. `docs/decisoes/README.md` — índice das ADRs. **Uma ADR aceita prevalece sobre o texto dos documentos acima.**

Se dois documentos conflitarem, ou se faltar uma decisão: **pare e pergunte**. Depois registre a decisão como ADR curto em `docs/decisoes/NNNN-titulo.md`.

## Princípios inegociáveis

1. **Módulos só se conhecem por contrato.** Nenhum serviço importa código de outro serviço. A única dependência compartilhada é o pacote gerado de contratos (`packages/contracts-py`, `packages/contracts-ts`).
2. **O kernel é o único escritor da verdade do mundo.** Controladores *propõem* (`campsverso.cmd.*`); o kernel valida, aplica e publica fatos.
3. **Todo recurso externo passa por uma porta.** SDKs de terceiros (NATS, SQLite, FastAPI etc.) só podem ser importados dentro de adaptadores ou da raiz de composição (`main.py` de cada serviço). O CI verifica isso.
4. **Determinismo.** Sistemas e regras são funções puras de (estado, tick, RNG nomeado). Nunca ler o relógio de parede dentro do kernel de simulação; nunca usar `random` global; ordenar por id sempre que a ordem de iteração afetar o resultado.
5. **Visibilidade é arquitetura.** Regras ocultas e eventos `internal` nunca chegam a controladores. A garantia vem das permissões de assunto do NATS, não de filtros no código.
6. **Eventos são imutáveis e versionados.** Dentro de uma versão maior, só campos opcionais novos. Mudança incompatível = novo tipo `...v2`.
7. **O mundo nunca espera ninguém**, exceto no modo máximo (lockstep), que é exclusivo de controladores `script` e `replay`.
8. **O kernel conhece a física de um mundo, não as fazendas.** O kernel implementa um modelo de mundo genérico: tempo, espaço, entidades, itens, necessidades, ações, avatares, clima e regras (ADR-0025). Culturas, preços, horários, ações e o mapa são dados e código do cartucho em `cartridges/farm/`, compostos a partir dessas primitivas. Cartuchos mudam o mundo só pelas primitivas, então toda mudança de estado vira um evento genérico. Cartuchos podem estender outros cartuchos, do gênero (`farm`) ao cenário (`farm_camps`) (ADR-0031). O kernel nunca importa um cartucho: os dois se encontram só pelas interfaces de `libs/cartridge-api`, e o kernel carrega o cartucho pelo nome definido na configuração (ADR-0011).

## Stack

| Camada | Escolha |
|---|---|
| Backend | Python 3.14 (ADR-0034), `uv` workspaces, asyncio, Pydantic v2, FastAPI |
| Barramento | NATS JetStream (`nats-py`); `InMemoryBus` para testes |
| Modelos | API da Anthropic pelo SDK oficial, só dentro de `libs/adapters` (ADR-0058); o Claude Code pelo Claude Agent SDK, também só ali, com a porta das mãos (ADR-0089); respostas gravadas em fitas JSONL para testar sem custo; o CI nunca chama a API |
| Estado | SQLite (estado + outbox); snapshots em disco; arquivo JSONL |
| Contratos | JSON Schema 2020-12 (fonte da verdade) + AsyncAPI 3.1 (gerado); codegen com `datamodel-code-generator` (Python) e `json-schema-to-typescript` (TS); validação com `jsonschema` e `ajv` com os mesmos códigos de erro (ADR-0033) |
| Frontend | TypeScript 6.0 estrito, `pnpm` 12, Node 24 fixado no projeto, Vite, Phaser 4 (ADR-0053), Vitest (ADR-0032) |
| Qualidade | `ruff`, `pyright` em modo estrito, `pytest` + `hypothesis`, `import-linter`; `eslint`, `dependency-cruiser` |
| CI | GitHub Actions roda `make setup` e `make check` a cada push e pull request (ADR-0035) |
| Infra local | `nats-server` como binário em `.tools/` (ADR-0024; containers antes da AWS); `make` como ponto de entrada |

## Estrutura do repositório

```
campsverso/
  CLAUDE.md
  Makefile
  contracts/                  # FONTE DA VERDADE dos contratos
    common/  envelope/  events/  commands/  realtime/  live/  data/  examples/{valid,invalid}/  domains.json
    asyncapi.yaml             # GERADO a partir dos schemas
    CHANGELOG.md
  packages/
    contracts-py/             # GERADO — não editar à mão
    contracts-ts/             # GERADO — não editar à mão
  libs/
    ports/                    # interfaces das portas (Python)
    cartridge-api/            # interfaces que um cartucho implementa (ADR-0011)
    adapters/                 # nats, inmemory, sqlite, jsonl, blob-local, fastapi (WebSocket), a porta de modelo (Anthropic, fita, medidor), a memória em SQLite...
    world-view/               # projeção genérica do mundo a partir dos eventos (percepção e gateway; ADR-0050)
    mind/                     # a mente genérica do controlador LLM: janela de conversa, ferramentas do catálogo, proposta (ADR-0059); a memória: episódios, caderno, reflexão (ADR-0060)
    economy/                  # a economia que um cartucho escolhe usar: mercado, encomendas, agenda (ADR-0069); o kernel não a importa
    climate/                  # o clima de um mundo ao ar livre: o tempo por estação e a previsão (ADR-0069)
  services/
    kernel/                   # relógio, ECS, grid, ações, regras, outbox
    perception/               # filtro de percepção
    controller-runner/        # controladores script e replay; --helpers serve os ajudantes do mundo, um script cada (ADR-0072)
    gateway/                  # FastAPI + WebSocket; entrada do controlador humano
    archiver/                 # JetStream -> JSONL
    budget/                   # guarda de orçamento: soma o custo das chamadas de modelo e pausa o mundo no teto (ADR-0058)
    codehost/                 # o publicador e o vigia do GitHub: a entrega do dev vira um PR, e o PR volta ao escritório (ADR-0083)
    supervisor/               # o escritório vivo: testa a versão nova numa cópia, troca sozinho e volta se falhar (ADR-0083)
    knowledge/                # o FOS 9000: o acervo da organização, fora do mundo: a busca, a Revisão, as respostas com fontes e as memórias (M36, ADR-0107); só chama modelo com --modelo
    phone/                    # a central do telefone: a linha até o celular do usuário, com as cotas, o fusível e o horário (M29, ADR-0098)
  cartridges/                 # em camadas: gênero → cenário (ADR-0031); cada um com o seu cartucho.yaml: quem estende e a tela que pede (ADR-0109)
    farm/                     # gênero: mecânicas genéricas de fazenda
      sim/                    # itens, culturas, ações, sistemas, regras (carregado pelo kernel)
      script/                 # fazendeiros-script 1, 2 e 3, o oráculo (ADR-0070) e o ajudante (ADR-0072); dependem só dos contratos (carregados pelo controller-runner)
      mind/                   # o que a mente sabe da fazenda: notas do mundo e descrições das ferramentas (ADR-0059)
      art/                    # arte LPC do gênero e o manifesto art.json, com CREDITS.csv (ADR-0053)
      locale/                 # os nomes que a tela mostra, por língua (pt-BR.json; ADR-0075); os ids não mudam
    farm_camps/               # cenário da v0.1: estende farm
      sim/                    # mapa (Tiled), avatar camps, ajustes de números, R-001
      art/                    # o Camps (sprite LPC), o mapa visual e o manifesto do cenário
      mind/                   # o cartão de identidade do Camps; entry point campsverso.minds (ADR-0059)
    farm_boavista/            # a Fazenda Boa Vista, a fazenda 2 do M13 (ADR-0062): estende farm_camps
      sim/                    # mapa sem canteiros com o fogão, boavista.yaml (as mecânicas ligadas por dados), R-001
      art/                    # o mapa visual; o resto vem das camadas farm e farm_camps
      mind/                   # o manual e o catálogo da fazenda 2 sobre o cartão do Camps; entry point camps_boavista
    farm_morada_do_sol/       # a Fazenda Morada do Sol, a fazenda 3 do M16 (ADR-0067): estende farm_boavista
      sim/                    # mapa 64 x 40 e as variantes por receita (M19), morada.yaml (o ano, as estações, os canteiros que voltam, o espantalho, os corvos), R-001 e R-003
      eval/                   # a prova do mundo e a rubrica do juiz (ADR-0070), fora da mente; farm_camps e farm_boavista têm a rubrica
      art/                    # o mapa visual com as árvores LPC por estação e o espantalho
      mind/                   # o manual e o catálogo da fazenda 3; entry point camps_morada
    office/                   # gênero do escritório (ADR-0078): o pedido no quadro, o expediente, o tempo real
      sim/                    # o pedido e as ações, o expediente e o vigia; office.yaml
      script/                 # o dev-script, o vigia e o gerente-script dos testes
      art/                    # os tiles e os móveis LPC (três pacotes e desenho próprio no estilo); a cadeira é um assento
      locale/                 # os nomes e os rótulos das ações
    office_campsverso/        # o escritório do Campsverso: estende office
      fichas/                 # a ficha de cada pessoa (o M34, ADR-0105): quem é, a mente, as mãos, as permissões, a alçada, as funções e os limites
      sim/                    # a sala, o elenco com o assento (o dev nunca é humano; o gerente entra pela porta) e os feriados; data/maps/reforma.tmj, a planta da reforma (ADR-0097)
      art/                    # o Tiago (o dev), o Camps de blazer (o gerente), o vigia e os retratos (ADR-0092), o mapa visual e decor.json; a reforma em map_art, map-visual-reforma.tmj e decor-reforma.json (ADR-0097)
  apps/
    ui/                       # Vite + Phaser
  tools/
    contracts/                # validação, codegen e compatibilidade (Python)
    contracts-ts/             # validação com ajv e codegen TypeScript
  config/
    env/local.yaml            # retenção dos streams, snapshots, arquivo, caminhos
    worlds/                   # um arquivo por mundo: cartucho, seed, data-base, relógio inicial
    nats/                     # usuários e permissões por processo (senhas em .env, fora do git)
  data/                       # gitignored: sqlite, snapshots, archive
  docs/
    arquitetura/  decisoes/  diario/   # diario/README.md: índice e "a v0.1 em números"
    planos/                   # plano de cada marco, aprovado antes do código; futuro.md: tarefas sem marco
    design/                   # referências visuais (Claude Design)
    custos/                   # tempo e tokens por marco (make sessoes) e os créditos de API (creditos.csv), só números
    arena/                    # os relatórios da arena (make arena-report), um por data (ADR-0061); o gabarito e os controles do juiz (ADR-0070); a calibração do revisor (ADR-0083)
    versoes/                  # notas de cada versão (v0.1.0, v0.2.0)
    imagens/                  # um print de cada versão e, desde o M28, de cada marco (o índice no README dela); o mais novo vai na capa
  tests/
    e2e/                      # resistência, determinismo, replay, recuperação
    support/                  # campsverso_testkit: mundos e roteiros para testes (ADR-0040)
    fixtures/llm/           # fitas de teste do controlador LLM e do juiz, magras: hash do pedido e resposta (ADR-0059)
```

## Convenções

- **Idioma:** código, identificadores e nomes de eventos em inglês; documentação, ADRs, diário e textos de UI em português; dados de conteúdo do cartucho (nomes de itens como `rabanete`) em português.
- **Eventos:** `campsverso.<dominio>.<nome_no_passado>.v<major>`. **Comandos:** `campsverso.cmd.<dominio>.<verbo>.v<major>`. Domínios do kernel são reservados; eventos próprios de um cartucho usam como domínio o nome do cartucho que os declara (ex. `campsverso.farm.crop.matured.v1`, mesmo num mundo `farm_camps`).
- **Campos:** payloads em `snake_case` (`applied_tick`, `avatar_id`); atributos do envelope seguem o CloudEvents (`correlationid`) (ADR-0030).
- **IDs:** UUIDv7 para eventos; ids legíveis e estáveis para entidades (`plot-e-03`, `camps`).
- **Envelope:** CloudEvents 1.0 com as extensões definidas no contrato; todo evento publicado é validado contra o schema em desenvolvimento e nos testes.
- **Testes:** escreva o teste junto com o código. Sistemas e ações têm testes de unidade; o fluxo completo tem testes e2e com `InMemoryBus` e com NATS.
- **Commits:** pequenos, um assunto por commit, mensagens em português no formato `tipo: descrição` (`feat:`, `fix:`, `test:`, `docs:`, `chore:`).

## Comandos

```
make help         # lista os alvos
make setup        # instala dependências Python e TS e o nats-server (make tools)
make contracts    # valida schemas e regenera packages/contracts-*
make check        # lint + tipos + testes + teste de arquitetura + validação de contratos; o pytest em paralelo (ADR-0091); antes de cada push
make check-rapido # o check de cada commit (ADR-0091): o make check sem os e2e de tests/e2e, em cerca de 1 minuto; PYTEST_N=0 roda o pytest num processo só
make tools        # baixa o nats-server com versão e sha256 fixados (.tools/)
make secrets      # gera em .env (fora do git) as senhas do NATS que faltam
make up           # sobe o NATS em segundo plano
make stop         # derruba o NATS
make run          # sobe o NATS e o Procfile (honcho): kernel, percepção, script, ajudantes, arquivador, gateway e orçamento
make sandbox      # mundo descartável com tudo ligado, em data/sandbox/<data-hora> (não toca no oficial); MENTE=camps põe o LLM no Camps (ADR-0059; na Boa Vista, MENTE=camps_boavista; na Morada do Sol, MENTE=camps_morada); PAUSADO=1 começa com o relógio parado; TELEFONE=1, no escritório, liga a central da linha ao bot de testes (TELEGRAM_BOT_TOKEN_TESTE no .env; o escritório vivo fica com o TELEGRAM_BOT_TOKEN; ADR-0098)
make escritorio   # o escritório vivo sob o supervisor (ADR-0083): numa pasta só dele (../campsverso-vivo), preso no origin/main; a cada commit novo com o CI verde, avisa as telas, testa a versão nova numa cópia, troca sozinho e volta se falhar (ADR-0086); a 1×, no relógio de São Paulo; entre como o gerente em http://127.0.0.1:8765/?assumir=1, e fora do expediente o Tiago vem pelo chamado (ADR-0086); o mundo e as mentes ficam no estado.json do supervisor, e a subida sem eles repete os da última (o mundo 04; MENTE=tiago_escritorio,kenji_escritorio,livia_escritorio põe uma mente em cada dev, ADR-0093; SEM_MENTE=1 desliga; MUNDO_VIVO=... TROCAR_MUNDO=1 troca de mundo) (make escritorio-aqui roda desta pasta, sem supervisor; make sandbox MUNDO=office-campsverso-demo mostra o dev a 72× em qualquer dia; MENTE=tiago_escritorio põe o modelo na oficina, ADR-0080; GITHUB=1 abre PRs de verdade)
make escritorio-instalar  # o escritório vivo como serviço do usuário (o M32): o launchd no Mac, o systemd no Linux; sobe com o login, volta se cair e não volta numa configuração errada (o --servico sai com 0); SECO=1 só mostra o arquivo; make escritorio-remover tira; só no escritório vivo com o ok do usuário
make aplicar PEDIDO=N  # a entrega do dev da oficina num ramo dev/pedido-N, conferida de novo (ADR-0080); MUNDO= e DADOS=data/sandbox/<pasta>/data para um sandbox
make mundo-novo DE=office-campsverso-03 PARA=office-campsverso-04 QUEM=tiago,kenji  # a memória de quem continua no mundo novo, antes da primeira subida dele (ADR-0096, decisões 12 e 11 do adendo): a data de cada lembrança fica a mesma; DADOS= escolhe a pasta (padrão: ../campsverso-vivo/dados)
make jogar        # o sandbox de quem joga: começa pausado e a tela do jogador assume o Camps ao abrir (MUNDO=farm-morada-do-sol-04); RETOMAR=data/sandbox/<pasta> continua
make ui-build     # compila a UI em apps/ui/dist; o gateway a serve em http://127.0.0.1:8765
make ui           # a UI em modo desenvolvimento (Vite), com proxy para o gateway
make ui-e2e       # a tela no navegador (Playwright), em três servidores próprios: a fazenda 1 (porta 8799; MUNDO=farm-boavista-01 ou farm-morada-do-sol-01 troca), a Morada do Sol pausada (8798) e uma rodada sintética da arena no modo de assistir (8797)
make soak DAYS=30 # resistência em modo máximo, com processos e NATS próprios (SEM_REGRA=1); MUNDO=farm-boavista-01 escolhe o mundo (também em sandbox, run, replay e metrics); no escritório (MUNDO=office-campsverso-teste), LINHA=1 põe a central do telefone com a linha falsa e confere a linha no arquivo (ADR-0098)
make replay DAY=N # reexecuta um dia a partir do snapshot e do diário e compara com o arquivo
make metrics      # métricas da bíblia §13 a partir do arquivo (ARCHIVE=pasta do mundo)
make travas MUNDO=office-campsverso-04  # as travas do telefone e das mentes por dia, com a primeira e a última hora, quem e o que aconteceu, mais os tetos de gasto, os freios (/parar, /religar, /quieto) e a conta da linha, lidos do arquivo (ADR-0098); DE= e ATE= limitam o período; ARCHIVE= escolhe a pasta; não chama modelo
make medida MUNDO=office-campsverso-04 ARCHIVE=../campsverso-vivo/arquivo/office-campsverso-04 DIARIO=../campsverso-vivo/versoes/supervisor.jsonl  # a medida do escritório (o M32, ADR-0103), sem modelo: por pedido (as sessões e o jeito de cada uma, as travas e as reflexões, as mãos, as devoluções, o que o gerente fez, o custo e o tempo), por projeto (o nível de autonomia e as intervenções; as que os fatos não mostram vão em docs/arena/intervencoes.yaml, ADR-0109) e por dia (com as trocas, as quedas e o sono do Mac); DE= e ATE= limitam
make pessoa       # as pessoas que entram no escritório (o M33, ADR-0104), em privado/pessoas.json (fora do git, 600): QUEM=ana PAPEL=player cria e pede a senha no terminal; TROCAR=1, SAIR=1 (derruba as sessões), REMOVER=1; sem QUEM, a lista
make certificado  # a rede de casa (o M33, ADR-0104): a autoridade local, presa ao nome do Mac e aos endereços privados, e o certificado do gateway por um ano, em privado/certificado (fora do git); de novo renova pela mesma autoridade; NOME=, IP=, AUTORIDADE=1 refaz a autoridade
make dependencias # o fixado, o publicado e os avisos (ADR-0102): a consulta ao PyPI, ao npm, ao GitHub, ao endoflife.date e à OSV, sem chave, em data/dependencias/<dia>.json, e o robô escreve a tabela; não troca nada; ESTRITO=1 falha com aviso alto ou crítico fora da triagem do registro
make conferir     # o que a instalação tem e o que falta, nos quatro níveis do README (ADR-0102), sem rede, sem modelo e sem ler o valor das chaves; NIVEL=2 falha se faltar algo até o nível 2
make percepcao    # fotos e deltas da percepção por dia, em bytes e tokens estimados (ADR-0056); CONTAR=20 calibra com count_tokens
make llm-smoke    # uma chamada real pela porta de modelo, numa fita nova a cada vez, medida e publicada pelo contrato (ADR-0058); pede ANTHROPIC_API_KEY no .env
make fita DIAS=2  # grava em processo a fita de teste do controlador LLM, chamando a API (ADR-0059); o CI só a reproduz; CARTUCHO=farm_boavista grava a da fazenda 2, CARTUCHO=farm_morada_do_sol a da fazenda 3, CARTUCHO=office_campsverso a manhã do escritório (o dev com o modelo no repositório de exemplo, `tests/fixtures/oficina`), e com CENA=gerente, gerente-prova ou gerente-laco, o gerente de mente (o M29 e o M34)
make corrida DIAS=7   # N dias em processo com a mente sobre a API, com ou sem memória (ADR-0060); o mundo espera o modelo; CARTUCHO=farm_morada_do_sol escolhe a fazenda
make arena DIAS=30    # as corridas da arena, em sequência, em data/arena/<data>-<rodada> (ADR-0061); SO=nome roda uma só; RODADA=boavista é a segunda rodada (M14), RODADA=morada a verificação do M19, RODADA=ajudantes a contratação forçada (ADR-0073), RODADA=terceira e RODADA=familias o M21, RODADA=procedimento o playbook 4 (ADR-0074), RODADA=conserto o Astra consertado e o Haiku pela OpenRouter (ADR-0076); vários em paralelo no mesmo dia dividem as corridas
make juiz PASTA=data/arena/<rodada>  # o juiz das crenças (ADR-0070): o Opus dá a causa, só o lugar ou não por regra oculta; CONTROLES=docs/arena/juiz-gabarito.yaml julga os controles; CONFERIR=docs/arena/juiz-gabarito.yaml confere sem chamar a API
make revisar PR=N     # o revisor de outra família de novo num PR do dev (ADR-0083): o GPT-6.2 Astra, com o Gemini 4 Neon de reserva (a calibração de 21/nov), e o Gemini primeiro quando o dev programou com um modelo da OpenAI, como o Kenji; comenta no PR; chama a API; MODELO= escolhe um dos revisores do mundo; SECO=1 só imprime
make revisor-calibrar # a calibração do revisor nos casos de tests/fixtures/revisor (três defeitos plantados e um gêmeo limpo), numa fita, com teto de US$ 1; o relatório em docs/arena/revisor-calibracao.md
make gerente-prova    # a prova da decisão do gerente num projeto (ADR-0106, decisão 5): oito casos de tests/fixtures/gerente no Fable 5.2, numa fita, com teto de US$ 5 (TETO=); MODELO= escolhe outro; chama a API; o CI reproduz a fita, e uma mudança no texto da decisão pede gravar de novo (uns US$ 0,40); o relatório em docs/arena/m35-a-decisao-do-gerente.md
make fos-prova        # a prova de perguntas do FOS 9000 (ADR-0107): as quarenta de tests/fixtures/fos, com a nota por código, no Sonnet 5.5, com teto de US$ 5 (TETO=); MODELO= escolhe outro; chama a API; o relatório em docs/arena/m36-as-perguntas-do-fos.md; BUSCA=1 mede só a busca, sem chave nem custo
make abertura-prova   # a prova da abertura de um projeto (ADR-0108): os quatro pedidos de tests/fixtures/abertura pela reunião inteira, com o modelo da ficha de cada dev e a nota por código, com teto de US$ 5 (TETO=); CASO= escolhe um; chama a API; o relatório em docs/arena/m37-a-abertura.md
make conformidade     # a prova de conformidade do escritório (ADR-0077, decisão 11): dois pedidos curtos num repositório de exemplo, para cada um dos cinco modelos; chama a API; MODELOS=a,b escolhe; MAOS=claude_code faz a prova pelo Claude Code (ADR-0089); MAOS=codex pelo Codex e MAOS=antigravity pelo Antigravity, com a chave de cada laboratório no .env (ADR-0093); DIRETO=1 leva os modelos da OpenAI e do Google direto ao laboratório, e não pela OpenRouter (o M38, ADR-0110)
make perfis-prova     # a prova dos perfis (o M38, ADR-0110): quatro pedidos do repositório (um robô, a tela, um conserto e um texto) para cada configuração das mãos (o harness, o modelo e o esforço), no computador do dev, com um teste escondido e o revisor de outra família; chama a API; teto de US$ 30 (TETO=); SO= e PEDIDOS= escolhem; SECO=1 é o ensaio sem custo; RELATORIO=1 escreve docs/arena/m38-os-perfis.md da pasta
make maos             # a comparação das mãos (ADR-0089, decisão 10): três pedidos de robô pelo nosso harness e pelo Claude Code com o Opus 5.5, em data/maos/<data>; as corridas 8 a 10 são o Codex com o GPT-6.2 Astra (ADR-0093, decisão 17); chama a API; SO=1,2 escolhe; PASTA= escolhe a pasta
make maos-relatorio   # a tabela da comparação das mãos em docs/arena/m26-as-maos.md, lida dos fatos de cada corrida (PASTA=data/maos/<data>); DESTINO=docs/arena/m27-os-sistemas.md escreve a do M27; não chama a API
make ensaio-maos      # o ensaio das mãos (ADR-0095): o Claude Code e o Codex de verdade, no cercado, diante de um modelo falso local; confere que sobem, rodam comandos, chamam os robôs e passam pela alfândega da porta; sem custo; a cada troca de versão de um harness e antes de cada prova paga
make computador-imagem # a imagem do computador do dev (ADR-0096), gerada da receita (tools/computador): o robô da receita, o --check do gerador e o docker build, com a tag do hash da receita, dos downloads e dos pacotes de fora das travas (o M32, ADR-0109) e :atual; precisa do Colima ligado no Mac; make ensaio-maos COMPUTADOR=1 põe as mãos de verdade nela, sem custo
make ensaio-homologacao # a homologação do M35 (ADR-0106) na ponta de um ramo deste repositório, no contêiner de verdade, sem modelo e sem o GitHub; a tela fica em http://127.0.0.1:8768 até o Ctrl+C e a foto em data/homologacao; RAMO= escolhe (padrão: o commit de agora); FINAL=1 roda também o gabarito do projeto (data/gabaritos/<projeto>/gabarito.spec.ts e gabarito.py, fora do git); DEMO= e TESTES= são o mundo e os testes da tela do plano do projeto (ADR-0109); SAIR=1 não espera; usa a imagem do make computador-imagem, ou a de IMAGEM=
make homologar        # julga de novo a ponta do ramo do projeto aberto no escritório vivo, mesmo que ela já tenha falhado (ADR-0112): deixa um pedido que o supervisor pega na próxima volta, e o conserto daquela ponta sai do quadro se ela passar; CASA= escolhe a pasta do escritório vivo
make tools-maos       # baixa o Codex (o pacote completo, com o modo código) e o Antigravity CLI com a versão e o hash fixados no Makefile (ADR-0093), em .tools/; fora do make setup e do CI
make arena-report     # o relatório da arena (tabela da bíblia lado a lado, o leste pela memória, a exploração, a prova, o juiz, o valor de saber) em docs/arena/
make arena-humano SANDBOX=data/sandbox/<pasta>  # a partida de um humano no sandbox como mais uma corrida da rodada (ADR-0066); PASTA= escolhe a rodada
make assistir PASTA=data/arena/<rodada>  # o gateway no modo de assistir: as corridas da rodada em http://127.0.0.1:8765/?view=arena, ao vivo ou gravadas, montadas dos fatos (ADR-0068)
make mapa-visual  # regrava o mapa visual das fazendas e do escritório a partir do mapa lógico (ADR-0053)
make mapa-variantes  # regrava as variantes do mapa da Morada do Sol a partir das receitas e confere as promessas (ADR-0070)
make sessoes      # tempo e tokens do Claude Code por turno e por marco em docs/custos (MARCO=M5)
```

Os alvos de marcos futuros já existem e avisam "ainda não implementado (marco Mx)". `make check` inclui `make contracts-check` (validação nos dois validadores e codegen sem diferenças) e `make compat` (compatibilidade com `COMPAT_BASE`, padrão `HEAD`).

## Como trabalhar neste repositório

1. **Um marco por vez** (ver `escopo-v0.1.md`, seção 7). Comece pelo plano, peça confirmação, depois implemente.
2. Ao fim de cada marco: `make check` verde (local e no CI), commit, e uma entrada em `docs/diario/AAAA-MM-DD.md` (o que foi feito, o que deu errado, decisões, números, uma frase "para o LinkedIn").
3. Mudou um contrato? Atualize o schema em `contracts/`, os exemplos, o `CHANGELOG.md` e rode `make contracts`. Nunca edite os pacotes gerados.
4. Ajustes de equilíbrio do mundo (preços, tempos, probabilidades) vão na configuração do cartucho, nunca no kernel.

## Nunca faça

- Importar NATS, SQLite, FastAPI ou qualquer SDK fora de `libs/adapters/` ou da raiz de composição.
- Ler `datetime.now()`/`time.time()` dentro de sistemas, regras ou ações do kernel.
- Escrever estado do mundo fora do kernel, ou decidir regra de jogo na UI.
- Expor pontos de crescimento, regras ocultas ou eventos `internal` à percepção ou aos controladores.
- Chamar um modelo fora da `ModelPort` (ADR-0058) ou da porta das mãos (ADR-0089), ou deixar o CI chamar a API: os testes usam o transporte falso do SDK e as fitas.
- Escrever a regra oculta, ou uma dica dela, no cartão de identidade ou nas notas da mente (princípio 5): o LLM só vê os efeitos.
- Dar à mente mais memória do que a `MemoryPort` (ADR-0060) guarda, ou qualquer item marcado "fora" no escopo da v0.2.
- Apagar ou reescrever arquivos em `data/archive/` (são o registro histórico dos experimentos).
- Trocar de passagem a versão de algo que vem de fora, ou rodar `uv lock --upgrade` sem dizer o pacote: a troca é um trabalho próprio, na janela, com a prova da classe dela (ADR-0094).
- Publicar evento sem schema, ou criar tipo de evento não declarado em `contracts/`.
