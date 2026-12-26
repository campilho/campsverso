# Campsverso: ponto de entrada (CLAUDE.md, seção "Comandos").
# Compatível com o GNU Make 3.81 do macOS.

SHELL := /bin/bash
export PATH := $(HOME)/.local/bin:$(PATH)

UV ?= uv
PNPM ?= pnpm
PY := $(UV) run --locked
CONTRACTS := $(PY) python -m campsverso_tools.contracts
COMPAT_BASE ?= HEAD
# O pytest em paralelo, um processo por núcleo (ADR-0091): o worksteal reparte de novo quando um
# processo pega os e2e lentos. PYTEST_N=0 roda num processo só, para depurar um teste.
PYTEST_N ?= auto
PYTEST := $(PY) pytest -n $(PYTEST_N) --dist worksteal

# nats-server com versão e sha256 fixados (ADR-0024). Os hashes vêm do SHA256SUMS da release.
NATS_VERSION := 2.14.10
NATS_SHA256_darwin-arm64 := b0d66c4461596cc4f09fb2a289eed19ecab6374130a108b586f46ea1a61615e8
NATS_SHA256_linux-amd64 := 464f118a8aecf293e405514c1ab2c197a5d9209e58e36a5d05ad9577e5ee9b99
NATS_DIR := .tools/nats-server-v$(NATS_VERSION)
NATS_BIN := .tools/bin/nats-server
# As mãos de fora do M27 (ADR-0093, decisão 6): o Codex do GitHub da OpenAI e o Antigravity CLI do
# Google, com a versão e o hash fixados aqui (lidos dos metadados publicados em 22/nov). O agy se
# atualiza sozinho ao rodar; no cercado das mãos, sem rede nem escrita fora do espaço, não consegue.
# O Codex vem no pacote completo do release (o codex-package): o modo código, que é como ele roda
# comandos, precisa do codex-code-mode-host ao lado do codex (o ensaio de 23/nov).
CODEX_VERSION := 0.179.0
CODEX_SHA256_darwin-arm64 := f5ddaf7d46079c0129c96a7f338aaa45720dc01ff0c27354c211e7beeecc9333
CODEX_SHA256_linux-amd64 := 415bdd1152999b6d54c36986fb8f0b6fcf0ed6dfd1fdeab6f3137273cf1eb3cf
CODEX_DIR := .tools/codex-pacote-v$(CODEX_VERSION)
AGY_VERSION := 1.5.14
AGY_BUILD := 1.5.14-5302690847260672
AGY_SHA512_darwin-arm64 := 26830fd46bfb9200d073cf3e71bf94b707552557b4380ec01afd6e99f3a2b030e65422dab1867f77318078692defc859a7547d17ec4b0b1e9369f13c9c3caea6
AGY_SHA512_linux-amd64 := 83311d3f354567612dc16c1ae2ea9b503d6f6833aa4e138d39aa229da3f3bb99b0e4d7cca0bce4796b0060d6a51d8113eb7449ed5dc0e7900bf217107ea5bff9
AGY_DIR := .tools/agy-v$(AGY_VERSION)
NATS_PID := data/nats/nats-server.pid
NATS_LOG := data/nats/nats-server.log
NATS_ROLES := KERNEL ARCHIVER PERCEPTION CONTROLLER GATEWAY OPERATOR BUDGET MIND HELPERS CODEHOST PHONE KNOWLEDGE

.DEFAULT_GOAL := help
.PHONY: help setup contracts check check-rapido lint fmt types test test-py test-ts arch contracts-check compat escritorio aplicar mundo-novo \
        up stop run ui ui-build sandbox jogar escritorio-aqui soak replay metrics travas ui-e2e mapa-visual mapa-variantes arte-escritorio sessoes tools secrets fita corrida \
        arena arena-report arena-humano assistir juiz fos-prova conformidade perfis-prova maos maos-relatorio revisar revisor-calibrar \
        tools-maos ensaio-maos homologar ensaio-homologacao computador-imagem dependencias conferir pessoa certificado saldos saldo saldos-instalar saldos-remover

help: ## lista os alvos
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-16s %s\n", $$1, $$2}'

setup: tools ## instala dependências Python (uv), TypeScript (pnpm) e o nats-server
	$(UV) sync --locked
	$(PNPM) install --frozen-lockfile

contracts: ## valida os schemas e regenera packages/contracts-* e contracts/asyncapi.yaml
	$(CONTRACTS) check
	$(CONTRACTS) codegen
	$(PNPM) -s contracts:codegen
	$(PNPM) -s contracts:validate

check: lint types test arch contracts-check compat ## lint + tipos + testes + arquitetura + contratos; antes de cada push (ADR-0091)
	@echo "make check: tudo verde."

check-rapido: lint types arch contracts-check compat ## o check de cada commit (ADR-0091): o make check sem os e2e de tests/e2e, em cerca de 1 minuto
	$(PYTEST) --ignore=tests/e2e
	$(PNPM) -s test
	@echo "make check-rapido: verde. Antes do push, o make check completo."

lint: ## ruff e eslint
	$(PY) ruff check .
	$(PY) ruff format --check .
	$(PNPM) -s lint

fmt: ## formata o código Python
	$(PY) ruff check --fix .
	$(PY) ruff format .

types: ## pyright (estrito) e tsc
	$(PY) pyright
	$(PNPM) -s typecheck

test: test-py test-ts ## pytest (em paralelo) e vitest

test-py: ## o pytest, em paralelo; no CI, PYTEST_ARGS="-p campsverso_testkit.fatia --fatia 2/4" roda uma fatia (ADR-0111)
	$(PYTEST) $(PYTEST_ARGS)

test-ts: ## o vitest
	$(PNPM) -s test

arch: ## teste de arquitetura: import-linter e dependency-cruiser
	$(PY) lint-imports
	$(PNPM) -s arch

contracts-check: ## valida contratos e exemplos sem escrever nada; falha se o codegen mudar algum arquivo
	$(CONTRACTS) check
	$(CONTRACTS) codegen --check
	$(PNPM) -s contracts:validate
	$(PNPM) -s contracts:codegen -- --check

compat: ## mesma versão maior só ganha campos opcionais (compara com COMPAT_BASE, padrão HEAD)
	$(CONTRACTS) compat --base $(COMPAT_BASE)

up: tools secrets ## sobe o NATS em segundo plano (log em data/nats/nats-server.log)
	@mkdir -p data/nats
	@if [ -f $(NATS_PID) ] && kill -0 "$$(cat $(NATS_PID))" 2>/dev/null; then \
	  echo "NATS já está no ar (pid $$(cat $(NATS_PID)))"; \
	else \
	  set -a; . ./.env; set +a; \
	  $(PY) python -m campsverso_adapters.nats_cast config/nats/nats.conf config/worlds > data/nats/nats.conf || exit 1; \
	  nohup $(NATS_BIN) -c data/nats/nats.conf -sd data/nats/jetstream \
	    -P $(NATS_PID) -l $(NATS_LOG) >/dev/null 2>&1 & \
	  for _ in $$(seq 50); do grep -q "Server is ready" $(NATS_LOG) 2>/dev/null && break; sleep 0.1; done; \
	  grep -q "Server is ready" $(NATS_LOG) || { echo "o NATS não subiu; veja $(NATS_LOG)"; exit 1; }; \
	  echo "NATS no ar em 127.0.0.1:4222 (pid $$(cat $(NATS_PID)))"; \
	fi

stop: ## derruba o NATS que o make up subiu
	@if [ -f $(NATS_PID) ] && kill -0 "$$(cat $(NATS_PID))" 2>/dev/null; then \
	  $(NATS_BIN) --signal stop=$(NATS_PID) && echo "NATS parado"; \
	else \
	  echo "NATS não está no ar"; \
	fi

run: up ui-build ## sobe os cinco processos com o honcho (Procfile); UI em http://127.0.0.1:8765/?view=operator
	$(PY) honcho start -f Procfile

escritorio: tools secrets ## o escritório vivo sob o supervisor (ADR-0083): numa pasta só dele (../campsverso-vivo; CASA= troca), preso no origin/main, que ele testa numa cópia e troca sozinho a cada mesclagem, e volta se falhar; entre como o gerente em http://127.0.0.1:8765/?assumir=1; o diário da troca em ../campsverso-vivo/versoes/supervisor.jsonl; o mundo e as mentes ficam no estado.json, e a subida sem eles repete os da última (o mundo 05 na primeira); MENTE=tiago_escritorio,kenji_escritorio,livia_escritorio troca as mentes, uma por dev (ADR-0093), com ,gerente_escritorio o gerente de mente atende as mãos (ADR-0098), e SEM_MENTE=1 volta ao dev-script; MUNDO_VIVO=office-campsverso-NN TROCAR_MUNDO=1 troca de mundo; LOGIN=sim|nao liga ou desliga a entrada com a senha e REDE=sim|nao a rede de casa (o M33, ADR-0104; lembrados como as mentes; a rede só com o login); LEMBRAR=1 só anota no estado.json e sai (com o serviço parado, antes do make escritorio-instalar)
	uv run --locked --env-file .env python -m campsverso_supervisor.main $(if $(CASA),--home $(CASA),) $(if $(MUNDO_VIVO),--world config/worlds/$(MUNDO_VIVO).yaml,) $(if $(TROCAR_MUNDO),--trocar-mundo,) $(if $(MENTE),--mind $(MENTE),) $(if $(SEM_MENTE),--sem-mente,) $(if $(LOGIN),--login $(LOGIN),) $(if $(REDE),--rede $(REDE),) $(if $(LEMBRAR),--so-lembrar,)

escritorio-instalar: ## o escritório vivo como serviço do usuário (o M32): no Mac, um agente do launchd (~/Library/LaunchAgents/local.campsverso.escritorio.plist), no Linux, a unidade do systemd do usuário; sobe com o login, volta se cair e não volta numa configuração errada; os logs em ../campsverso-vivo/logs; pare antes o supervisor da aba do terminal; SECO=1 só mostra o arquivo; CASA= troca a casa
	$(PY) python -m campsverso_supervisor.servico $(if $(SECO),mostrar,instalar) $(if $(CASA),--home $(CASA),)

escritorio-remover: ## tira o serviço do escritório vivo: o supervisor desce em ordem, e o make escritorio volta a ser o jeito de subir
	$(PY) python -m campsverso_supervisor.servico remover

escritorio-aqui: up ui-build ## o escritório vivo a partir desta pasta, sem o supervisor (o de antes do M25), para ver uma mudança antes de publicá-la: a 1×, no relógio de São Paulo
	MUNDO=office-campsverso-03 SCRIPT=dev $(PY) honcho start -f Procfile

aplicar: ## a entrega do dev num ramo (ADR-0080): make aplicar PEDIDO=1 [MUNDO=office-campsverso-demo DADOS=data/sandbox/<pasta>/data]; confere de novo e cria dev/pedido-N, sem mexer no seu checkout
	$(PY) python -m campsverso_testkit.aplicar --pedido $(PEDIDO) --world config/worlds/$(or $(MUNDO),office-campsverso-03).yaml $(if $(DADOS),--data-dir $(DADOS),)

mundo-novo: ## a memória de quem continua no mundo novo (ADR-0094; ADR-0096, decisão 12): make mundo-novo DE=office-campsverso-05 PARA=office-campsverso-06 QUEM=tiago,livia [DADOS=../campsverso-vivo/dados]; antes da primeira subida do mundo novo; o tempo de cada lembrança anda a diferença entre os começos dos dois mundos, e a data fica a mesma
	@test -n "$(DE)" -a -n "$(PARA)" -a -n "$(QUEM)" || { echo "uso: make mundo-novo DE=<mundo> PARA=<mundo> QUEM=dev,dev [DADOS=pasta]"; exit 1; }
	$(PY) python -m campsverso_testkit.mundo_novo --de $(DE) --para $(PARA) --quem $(QUEM) $(if $(DADOS),--data-dir $(DADOS),)

ui-build: ## compila a UI em apps/ui/dist, que o gateway serve
	$(PNPM) -s --filter @campsverso/ui build

ui: ## UI em modo desenvolvimento (Vite em http://127.0.0.1:5173), ligada ao gateway de make run ou sandbox
	$(PNPM) --filter @campsverso/ui dev

sandbox: tools ui-build ## mundo descartável com tudo ligado, em data/sandbox/<data-hora>; MENTE=camps põe o LLM no Camps (ADR-0059; na Boa Vista, MENTE=camps_boavista); PAUSADO=1 começa parado; GITHUB=1 faz as entregas do escritório virarem PRs (ADR-0083); TELEFONE=1 liga a central do escritório ao bot de testes (TELEGRAM_BOT_TOKEN_TESTE no .env; ADR-0098); PORTA=8766 sobe o gateway em outra porta, ao lado do escritório vivo na 8765; RETOMAR=data/sandbox/<pasta> continua um sandbox de onde parou (pause antes do Ctrl+C para voltar pausado; ADR-0074); Ctrl+C para parar
	$(if $(or $(MENTE),$(TELEFONE)),uv run --locked --env-file .env,$(PY)) python -m campsverso_testkit.sandbox --world config/worlds/$(MUNDO).yaml --out $(or $(RETOMAR),data/sandbox/$$(date +%Y%m%d-%H%M%S)) $(if $(RETOMAR),--retomar,) $(if $(MENTE),--mind $(MENTE),) $(if $(PAUSADO),--pausado,) $(if $(GITHUB),--github,) $(if $(CHAVE),--chave $(CHAVE),) $(if $(TELEFONE),--telefone,) $(if $(PORTA),--port $(PORTA),)

jogar: tools ui-build ## o sandbox de quem joga: começa pausado e a tela do jogador assume o Camps ao abrir; make jogar MUNDO=farm-morada-do-sol-04; RETOMAR=data/sandbox/<pasta> continua de onde parou (pause antes do Ctrl+C)
	$(PY) python -m campsverso_testkit.sandbox --world config/worlds/$(MUNDO).yaml --out $(or $(RETOMAR),data/sandbox/$$(date +%Y%m%d-%H%M%S)) $(if $(RETOMAR),--retomar,) --jogar

maos: ## a comparação das mãos (ADR-0089, decisão 10): três pedidos de robô pelo nosso harness e pelo Claude Code com o Opus 5.5, e o Fable 5.2 no Claude Code num deles, em data/maos/<data>; as corridas 8 a 10 são o Codex com o GPT-6.2 Astra (ADR-0093, decisão 17); chama a API; SO=1,2 escolhe as corridas; PASTA= escolhe a pasta
	uv run --locked --env-file .env python -m campsverso_testkit.maos $(if $(SO),--so $(SO),) $(if $(PASTA),--out $(PASTA),)

maos-relatorio: ## a tabela da comparação das mãos em docs/arena/m26-as-maos.md, lida dos fatos de cada corrida (PASTA=data/maos/<data>; o padrão é a de hoje); DESTINO=docs/arena/m27-os-sistemas.md escreve a do M27; não chama a API
	uv run --locked python -m campsverso_testkit.maos --relatorio $(if $(PASTA),--out $(PASTA),) $(if $(DESTINO),--destino $(DESTINO),)

ensaio-maos: ## o ensaio das mãos (ADR-0095, decisão 6): o Claude Code e o Codex de verdade, no cercado, diante de um modelo falso local; confere que sobem, rodam comandos e chamam os robôs, e que a alfândega da porta deixa passar o pedido de cada um; sem custo e sem a API; a cada troca de versão de um harness e antes de cada prova paga; SO=codex escolhe; PASTA= escolhe a pasta (padrão: data/maos/ensaio-<data-hora>); COMPUTADOR=1 roda no computador do dev, no Docker (ADR-0096); SO=antigravity, só com COMPUTADOR=1, ensaia o agy diante de um Gemini falso
	uv run --locked python -m campsverso_testkit.ensaio $(if $(SO),--so $(SO),) $(if $(PASTA),--out $(PASTA),) $(if $(COMPUTADOR),--computador,) $(if $(IMAGEM),--imagem $(IMAGEM),)

homologar: ## julga de novo a ponta do ramo do projeto aberto no escritório vivo, mesmo que ela já tenha falhado (ADR-0112): deixa um pedido que o supervisor pega na próxima volta; se passar, o pedido de conserto dela sai do quadro sozinho; um gabarito que mudou é julgado de novo sem isto; CASA= escolhe a pasta do escritório vivo (padrão: ../campsverso-vivo)
	@test -d "$(or $(CASA),../campsverso-vivo)" || { echo "não há escritório vivo em $(or $(CASA),../campsverso-vivo)"; exit 1; }
	@mkdir -p "$(or $(CASA),../campsverso-vivo)/homologacao"
	@touch "$(or $(CASA),../campsverso-vivo)/homologacao/pedido"
	@echo "Pedido feito: o supervisor homologa a ponta na próxima volta. O resultado vai ao diário dele, à tela e ao telefone."

ensaio-homologacao: ## a homologação do M35 (ADR-0106) na ponta de um ramo deste repositório, no contêiner de verdade, sem modelo e sem o GitHub: a preparação, os testes da tela, o mundo de demonstração e a foto, em data/homologacao; a tela fica em http://127.0.0.1:8768 até o Ctrl+C; RAMO=projeto/ficha escolhe (padrão: o commit de agora); FINAL=1 roda também o gabarito do projeto (data/gabaritos/<projeto>); DEMO= e TESTES= são o mundo e os testes do plano do projeto (ADR-0109); SAIR=1 não espera; usa a imagem do make computador-imagem, ou a de IMAGEM=
	uv run --locked python -m campsverso_testkit.homologacao $(if $(RAMO),--ramo $(RAMO),) $(if $(IMAGEM),--imagem $(IMAGEM),) $(if $(FINAL),--final,) $(if $(SAIR),--sair,) $(if $(DEMO),--mundo $(DEMO),) $(if $(TESTES),--testes $(TESTES),)

perfis-prova: ## a prova dos perfis (o M38, ADR-0110): quatro pedidos do repositório (um robô, a tela, um conserto e um texto) para cada configuração das mãos (o harness, o modelo e o esforço), no computador do dev, com os testes, um teste escondido e o revisor de outra família; chama a API; teto de US$ 30 (TETO=); SO=1,3 escolhe as configurações; PEDIDOS=robo,tela escolhe os pedidos; SECO=1 é o ensaio, sem modelo e sem custo; RELATORIO=1 só escreve docs/arena/m38-os-perfis.md da pasta (PASTA=data/perfis/<data>); a sessão já feita não roda de novo
	uv run --locked --env-file .env python -m campsverso_testkit.perfis $(if $(SO),--so $(SO),) $(if $(PEDIDOS),--pedidos $(PEDIDOS),) $(if $(PASTA),--out $(PASTA),) $(if $(TETO),--teto $(TETO),) $(if $(IMAGEM),--imagem $(IMAGEM),) $(if $(SECO),--seco,) $(if $(RELATORIO),--relatorio,)

conformidade: ## a prova de conformidade do escritório (ADR-0077, decisão 11): dois pedidos curtos num repositório de exemplo, para cada modelo; chama a API. MODELOS=claude-sonnet-5-5,claude-opus-5-5 escolhe; MAOS=claude_code faz a prova pelo Claude Code (ADR-0089), com o Opus 5.5; MAOS=codex pelo Codex, com o GPT-6.2 Astra e a OPENAI_API_KEY; MAOS=antigravity pelo Antigravity, com o Gemini 4 Neon e a GEMINI_API_KEY (ADR-0093); COMPUTADOR=1 com as mãos de fora no computador do dev, no Docker (ADR-0096); DIRETO=1 chama a OpenAI e o Google direto, sem a OpenRouter (ADR-0110, decisão 16)
	uv run --locked --env-file .env python -m campsverso_testkit.conformidade $(if $(MODELOS),--modelos $(MODELOS),) $(if $(MAOS),--maos $(MAOS),) $(if $(COMPUTADOR),--computador,) $(if $(IMAGEM),--imagem $(IMAGEM),) $(if $(DIRETO),--direto,)

DIAS ?= 1

# farm_boavista grava a fita da fazenda 2 (ADR-0062). O comentário fica na linha de cima: o make
# guarda os espaços antes de um `#` no valor da variável (o CI de 20/out subiu `config/worlds/.yaml`).
CARTUCHO ?= farm_camps

fita: ## grava em processo a fita de teste do controlador LLM, chamando a API (ADR-0059): make fita DIAS=1 [CARTUCHO=farm_boavista]; CARTUCHO=office_campsverso grava a manhã do escritório, e com CENA=gerente, CENA=gerente-prova ou CENA=gerente-laco, o gerente de mente (o M29 e o M34)
	uv run --locked --env-file .env python -m campsverso_testkit.fita --days $(DIAS) --cartridge $(CARTUCHO) $(if $(CENA),--cena $(CENA),)

corrida: ## N dias em processo com a mente sobre a API, com ou sem memória (ADR-0060): make corrida DIAS=7 [SEM_MEMORIA=1] [CARTUCHO=farm_morada_do_sol]
	uv run --locked --env-file .env python -m campsverso_testkit.corrida --days $(DIAS) $(if $(SEM_MEMORIA),--sem-memoria,) $(if $(CARTUCHO),--cartucho $(CARTUCHO),)

ARENA_DIAS ?= 30
# No macOS, o caffeinate segura o Mac acordado enquanto a arena roda (horas de chamadas à API);
# sem ele, o Mac dorme quando ninguém mexe e as corridas param junto (19/out).
CAFFEINATE := $(shell command -v caffeinate >/dev/null 2>&1 && echo "caffeinate -i")

# A pasta padrão é uma por dia e por rodada: vários `make arena` em paralelo no mesmo dia caem na
# mesma pasta e dividem as corridas pela reserva (ADR-0063). Com a hora no nome, cada processo
# criava a sua pasta e rodava a rodada inteira sozinho (20/out, três vezes a mesma corrida).
ARENA_PASTA = $(or $(PASTA),data/arena/$(shell date +%Y%m%d)-$(or $(RODADA),camps))

arena: ## as corridas da arena em sequência, em data/arena/<data>-<rodada> (ADR-0061): make arena [RODADA=boavista] [ARENA_DIAS=30] [SO=haiku-memoria] [PASTA=data/arena/x]; vários em paralelo dividem a rodada
	$(CAFFEINATE) uv run --locked --env-file .env python -m campsverso_testkit.arena --days $(ARENA_DIAS) $(if $(RODADA),--rodada $(RODADA),) $(foreach s,$(SO),--only $(s)) --out $(ARENA_PASTA)

assistir: ui-build ## assistir as corridas de uma rodada da arena na tela, ao vivo ou gravadas (ADR-0068): make assistir PASTA=data/arena/<rodada>; abre em http://127.0.0.1:8765/?view=arena
	@test -n "$(PASTA)" || { echo "uso: make assistir PASTA=data/arena/<rodada>"; exit 1; }
	$(PY) python -m campsverso_gateway.main --watch $(PASTA)

arena-humano: ## a partida de um humano no sandbox como corrida da arena: make arena-humano SANDBOX=data/sandbox/<pasta> [PASTA=rodada] [NOME=humano]
	@test -n "$(SANDBOX)" || { echo "uso: make arena-humano SANDBOX=data/sandbox/<pasta> [PASTA=data/arena/<rodada>]"; exit 1; }
	$(PY) python -m campsverso_tools.arena_humano $(SANDBOX) $(if $(PASTA),--arena $(PASTA),) $(if $(NOME),--name $(NOME),)

revisar: ## o revisor de outra família de novo num PR do dev (ADR-0083, parte 3): make revisar PR=N; chama a API; DADOS= a pasta de dados (padrão: a do escritório vivo, ../campsverso-vivo/dados); SECO=1 imprime o comentário sem postar; MODELO= escolhe um dos revisores do mundo (o do Kenji é o google/gemini-4-neon)
	@test -n "$(PR)" || { echo "uso: make revisar PR=N [DADOS=pasta] [SECO=1] [MODELO=modelo]"; exit 1; }
	uv run --locked --env-file .env python -m campsverso_codehost.revisar --pr $(PR) --data-dir $(or $(DADOS),../campsverso-vivo/dados) $(if $(SECO),--dry-run,) $(if $(MODELO),--model $(MODELO),)

revisor-calibrar: ## a calibração do revisor (ADR-0083, parte 3): os casos de tests/fixtures/revisor nos dois modelos, numa fita, com teto de US$ 1 (TETO=); chama a API; o relatório em docs/arena/revisor-calibracao.md
	uv run --locked --env-file .env python -m campsverso_tools.revisor calibrar --teto $(or $(TETO),1)

gerente-prova: ## a prova da decisão do gerente num projeto (ADR-0106, decisão 5): os oito casos de tests/fixtures/gerente no Fable 5.2, numa fita, com teto de US$ 5 (TETO=); MODELO= escolhe outro; chama a API; o relatório em docs/arena/m35-a-decisao-do-gerente.md
	uv run --locked --env-file .env python -m campsverso_tools.gerente provar --teto $(or $(TETO),5) $(if $(MODELO),--model $(MODELO),)

abertura-prova: ## a prova da abertura de um projeto (ADR-0108): os quatro pedidos de tests/fixtures/abertura pela reunião inteira, com o modelo da ficha de cada dev, numa fita, com teto de US$ 5 (TETO=); CASO= escolhe um; chama a API; o relatório em docs/arena/m37-a-abertura.md
	uv run --locked --env-file .env python -m campsverso_tools.abertura provar --teto $(or $(TETO),5) $(if $(CASO),--case $(CASO),)

fos-prova: ## a prova de perguntas do FOS 9000 (ADR-0107): as quarenta de tests/fixtures/fos no Sonnet 5.5, com teto de US$ 5 (TETO=); MODELO= escolhe outro; chama a API; o relatório em docs/arena/m36-as-perguntas-do-fos.md; BUSCA=1 mede só a busca, sem chave nem custo
	$(if $(BUSCA),$(PY) python -m campsverso_testkit.fos busca,uv run --locked --env-file .env python -m campsverso_testkit.fos provar --teto $(or $(TETO),5) $(if $(MODELO),--model $(MODELO),))

juiz: ## o juiz das crenças (ADR-0070): make juiz PASTA=data/arena/<rodada> [SO=nome] julga as corridas com memória; make juiz CONTROLES=docs/arena/juiz-gabarito.yaml julga os controles; make juiz CONFERIR=docs/arena/juiz-gabarito.yaml confere, sem chamar a API; JUIZ=openai/gpt-6-astra troca o juiz (ADR-0074)
	@test -n "$(PASTA)$(CONTROLES)$(CONFERIR)" || { echo "uso: make juiz PASTA=data/arena/<rodada> | CONTROLES=gabarito | CONFERIR=gabarito [JUIZ=modelo]"; exit 1; }
	$(if $(PASTA),uv run --locked --env-file .env python -m campsverso_tools.judge $(if $(JUIZ),--model $(JUIZ),) julgar $(PASTA) $(foreach s,$(SO),--only $(s)),)
	$(if $(CONTROLES),uv run --locked --env-file .env python -m campsverso_tools.judge $(if $(JUIZ),--model $(JUIZ),) controles $(CONTROLES),)
	$(if $(CONFERIR),$(PY) python -m campsverso_tools.judge $(if $(JUIZ),--model $(JUIZ),) conferir $(CONFERIR),)

arena-report: ## o relatório da arena em docs/arena/AAAA-MM-DD.md, da arena mais recente ou de PASTA=data/arena/x
	$(PY) python -m campsverso_tools.arena $(PASTA)

DAYS ?= 30
# O arquivo do mundo em config/worlds/; farm-boavista-01 é a fazenda 2 (M13). Comentário na linha de cima, como acima.
MUNDO ?= farm-camps-01
ARCHIVE ?= data/archive/$(MUNDO)
EVERY ?= 20
export MUNDO

soak: tools ## resistência com processos e NATS próprios: make soak DAYS=30 (SEM_REGRA=1 desliga a R-001; LINHA=1, no escritório, a linha falsa)
	$(PY) python -m campsverso_testkit.soak --days $(DAYS) --world config/worlds/$(MUNDO).yaml \
	  --out data/soak/$$(date +%Y%m%d-%H%M%S) $(if $(SEM_REGRA),--sem-regra,) $(if $(LINHA),--linha,)

replay: ## reexecuta um dia gravado do mundo e compara com o arquivo: make replay DAY=N [MUNDO=farm-boavista-01]
	@test -n "$(DAY)" || { echo "uso: make replay DAY=N [MUNDO=farm-boavista-01]"; exit 1; }
	$(PY) python -m campsverso_kernel.main --replay-day $(DAY) --world config/worlds/$(MUNDO).yaml

metrics: ## métricas da bíblia §13 a partir do arquivo: make metrics [ARCHIVE=pasta do mundo]
	$(PY) python -m campsverso_tools.metrics $(ARCHIVE)

travas: ## as travas por dia, os freios e a linha, a partir do arquivo (ADR-0098): make travas MUNDO=office-campsverso-06 [ARCHIVE=pasta] [DE=AAAA-MM-DD] [ATE=AAAA-MM-DD]
	$(PY) python -m campsverso_tools.limits_report $(ARCHIVE) $(if $(DE),--de $(DE),) $(if $(ATE),--ate $(ATE),)

medida: ## a medida do escritório (o M32, ADR-0103), a partir do arquivo e do diário do supervisor, sem modelo: por pedido (as sessões e o jeito de cada uma, as travas e as reflexões, as mãos, as devoluções, o que o gerente fez, o custo e o tempo), por projeto (o nível de autonomia e as intervenções, com as de docs/arena/intervencoes.yaml; ADR-0109) e por dia (com as trocas, as quedas e o sono do Mac); make medida MUNDO=office-campsverso-06 ARCHIVE=../campsverso-vivo/arquivo/office-campsverso-06 [DIARIO=../campsverso-vivo/versoes/supervisor.jsonl] [DE=AAAA-MM-DD] [ATE=AAAA-MM-DD]
	$(PY) python -m campsverso_tools.medida $(ARCHIVE) $(if $(DIARIO),--diario $(DIARIO),) $(if $(DE),--de $(DE),) $(if $(ATE),--ate $(ATE),) --intervencoes $(or $(INTERVENCOES),docs/arena/intervencoes.yaml)

conferir: ## o que a instalação tem e o que falta, nos quatro níveis do README (ADR-0102): sem rede, sem modelo e sem escrever nada; das chaves, só o nome; NIVEL=2 falha se faltar algo até o nível 2; MUNDO_VIVO= escolhe o mundo do nível 4 (padrão: o do escritório vivo, ou o mais novo)
	$(PY) python -m campsverso_supervisor.conferir --nivel $(or $(NIVEL),1) $(if $(MUNDO_VIVO),--mundo $(MUNDO_VIVO),)

pessoa: ## as pessoas que entram no escritório (o M33, ADR-0104), em privado/pessoas.json (fora do git, 600): sem QUEM, a lista; QUEM=ana PAPEL=player cria e pede a senha duas vezes no terminal (12 caracteres ou mais; nunca por argumento); TROCAR=1 troca a senha; PAPEL= e NOME= mudam; SAIR=1 derruba as sessões abertas; ENSINA=sim|nao; REMOVER=1 tira; PESSOAS= escolhe o arquivo; os papéis: owner, operator, player e guest
	@$(PY) python -m campsverso_gateway.pessoa $(QUEM) --arquivo $(or $(PESSOAS),privado/pessoas.json) $(if $(PAPEL),--papel $(PAPEL),) $(if $(NOME),--nome "$(NOME)",) $(if $(TROCAR),--trocar,) $(if $(SAIR),--sair,) $(if $(ENSINA),--ensina $(ENSINA),) $(if $(REMOVER),--remover,)

certificado: ## a rede de casa (o M33, ADR-0104): a autoridade local, presa ao nome do Mac e à rede de casa, e o certificado do gateway, por um ano, em privado/certificado (fora do git; as chaves em 600); rodar de novo renova pela mesma autoridade; NOME=mac.local e IP=192.168.0.20 trocam o que ele acha sozinho; AUTORIDADE=1 refaz a autoridade (e a instalação nos aparelhos); PASTA= escolhe a pasta; só o autoridade.crt vai ao tablet e ao celular (README, nível 4)
	@$(PY) python -m campsverso_gateway.certificado --pasta $(or $(PASTA),privado/certificado) $(if $(NOME),--nome $(NOME),) $(if $(IP),--ip $(IP),) $(if $(AUTORIDADE),--autoridade,)

dependencias: ## o fixado, o publicado e os avisos (ADR-0102): consulta o PyPI, o npm, o GitHub, o endoflife.date e a OSV, sem modelo, grava data/dependencias/<dia>.json e passa ao robô; ESTRITO=1 falha com aviso alto ou crítico sem triagem
	@arquivo=data/dependencias/$$(date +%F).json; \
	$(PY) python -m tools.dependencias.consulta --saida $$arquivo || exit 1; \
	$(PY) python -m tools.robos.dependencias --publicado $$arquivo || exit 1; \
	$(if $(ESTRITO),$(PY) python -m tools.dependencias.consulta --estrito $$arquivo,true)

saldos: ## o painel de saldos: quanto resta em cada provedor de modelo, o gasto do escritório por dia e a validade das chaves; lê a OpenRouter e a DeepSeek, estima os outros pelo anotado e não chama modelo; a página fica em data/saldos/painel.html; ABRIR=1 abre
	@uv run --locked $(if $(wildcard .env),--env-file .env,) python -m tools.saldos.painel atualizar $(if $(ARQUIVO),--arquivo $(ARQUIVO),)
	@$(if $(ABRIR),open data/saldos/painel.html,true)

saldo: ## anota o saldo visto no site, ou a validade da chave: make saldo CONTA=openai USD=29.01 (ou BRL=100.33) VENCE=2027-02-21; as contas: anthropic, openai, google, openrouter e deepseek
	@$(PY) python -m tools.saldos.painel anotar $(CONTA) $(if $(USD),--usd $(USD),) $(if $(BRL),--brl $(BRL),) $(if $(VENCE),--vence $(VENCE),)

saldos-instalar: ## o painel de saldos se atualiza de hora em hora, por um agente do launchd do usuário; make saldos-remover tira
	@$(PY) python -m tools.saldos.servico instalar

saldos-remover: ## o painel de saldos para de se atualizar sozinho; os dados ficam
	@$(PY) python -m tools.saldos.servico remover

percepcao: ## tokens da percepção por dia a partir do arquivo (ADR-0056): make percepcao [ARCHIVE=pasta] [EVERY=20] [CONTAR=20]
	$(if $(CONTAR),uv run --locked --env-file .env,$(PY)) python -m campsverso_tools.perception_budget $(ARCHIVE) --every $(EVERY) $(if $(CONTAR),--contar $(CONTAR),)

llm-smoke: ## uma chamada real pela porta de modelo, medida e publicada pelo contrato (ADR-0058): make llm-smoke [MODEL=claude-haiku-5-5] [CONSELHEIRO=claude-opus-4-8]; um modelo com rota na tabela (MODEL=openai/gpt-6-astra) vai pela OpenRouter e pede OPENROUTER_API_KEY (ADR-0074)
	uv run --locked --env-file .env python -m campsverso_tools.llm_smoke --model $(or $(MODEL),claude-haiku-5-5) \
	  --cassette data/llm/smoke-$$(date +%Y%m%d-%H%M%S).jsonl $(if $(CONSELHEIRO),--advisor $(CONSELHEIRO),)

ui-e2e: tools ui-build ## a tela no navegador (Playwright): a fazenda 1 (8799), a Morada do Sol (8798), a arena (8797), o escritório (8796), as pessoas com o login (8795) e a mão levantada (8793) [MUNDO=farm-boavista-01]
	pnpm --filter @campsverso/ui exec playwright test

mapa-variantes: ## regrava as variantes do mapa da Morada do Sol a partir das receitas (ADR-0070); depois, make mapa-visual
	$(PY) python -m campsverso_tools.map_variants

mapa-visual: ## regrava o mapa visual das fazendas e do escritório a partir do mapa lógico (ADR-0053)
	$(PY) python -m campsverso_tools.visual_map

arte-escritorio: ## copia as folhas da arte do escritório (docs/design/escritorio-arte) para os cartuchos e monta o tileset (ADR-0082); depois, make mapa-visual
	$(PY) python -m campsverso_tools.office_art

sessoes: ## tempo e tokens por turno e por marco em docs/custos (MARCO=M5 marca os turnos novos)
	$(PY) python -m campsverso_tools.sessions $(if $(MARCO),--marco $(MARCO),)

secrets: ## gera em .env (fora do git) as senhas do NATS e a chave da sessão do gateway (o M33, ADR-0104) que ainda faltam
	@touch .env && chmod 600 .env
	@# Uma última linha sem quebra (uma chave colada à mão) receberia a senha nova grudada nela.
	@[ -z "$$(tail -c1 .env)" ] || echo >> .env
	@for role in $(NATS_ROLES); do \
	  grep -q "^NATS_$${role}_PASSWORD=" .env || echo "NATS_$${role}_PASSWORD=$$(openssl rand -hex 24)" >> .env; \
	done
	@grep -q "^GATEWAY_SESSION_KEY=" .env || echo "GATEWAY_SESSION_KEY=$$(openssl rand -hex 32)" >> .env
	@grep -q "ANTHROPIC_API_KEY=" .env || { echo "# ANTHROPIC_API_KEY=cole-aqui-a-chave-da-console (ADR-0058; o make llm-smoke, o CONTAR=20, o make fita e o sandbox com MENTE usam)" >> .env; echo "aviso: ANTHROPIC_API_KEY ausente em .env; o make llm-smoke precisa dela"; }
	@grep -q "OPENROUTER_API_KEY=" .env || echo "# OPENROUTER_API_KEY=cole-aqui-a-chave-da-openrouter (ADR-0074; o GPT-6 Astra e o Gemini 4 Argon)" >> .env
	@grep -q "OPENAI_API_KEY=" .env || echo "# OPENAI_API_KEY=cole-aqui-a-chave-da-openai, com limite de gasto no painel (ADR-0093; as mãos do Codex)" >> .env
	@grep -q "GEMINI_API_KEY=" .env || echo "# GEMINI_API_KEY=cole-aqui-a-chave-do-google-ai-studio, com limite de gasto no painel (ADR-0093; as mãos do Antigravity)" >> .env

tools: $(NATS_DIR)/nats-server ## baixa ferramentas locais com versão fixa (nats-server), conferindo o sha256

$(NATS_DIR)/nats-server:
	@set -euo pipefail; \
	case "$$(uname -s)-$$(uname -m)" in \
	  Darwin-arm64) platform=darwin-arm64; expected=$(NATS_SHA256_darwin-arm64) ;; \
	  Linux-x86_64) platform=linux-amd64; expected=$(NATS_SHA256_linux-amd64) ;; \
	  *) echo "sem nats-server fixado para $$(uname -s)-$$(uname -m)"; exit 1 ;; \
	esac; \
	name=nats-server-v$(NATS_VERSION)-$$platform; \
	mkdir -p .tools/download .tools/bin; \
	echo "baixando $$name.tar.gz do GitHub da NATS"; \
	curl -fsSL -o .tools/download/$$name.tar.gz \
	  https://github.com/nats-io/nats-server/releases/download/v$(NATS_VERSION)/$$name.tar.gz; \
	actual=$$( (command -v sha256sum >/dev/null && sha256sum .tools/download/$$name.tar.gz \
	  || shasum -a 256 .tools/download/$$name.tar.gz) | cut -d' ' -f1); \
	if [ "$$actual" != "$$expected" ]; then \
	  echo "sha256 não confere: $$actual (esperado $$expected)"; rm -f .tools/download/$$name.tar.gz; exit 1; \
	fi; \
	rm -rf $(NATS_DIR) && mkdir -p $(NATS_DIR); \
	tar -xzf .tools/download/$$name.tar.gz -C $(NATS_DIR) --strip-components=1; \
	ln -sf ../nats-server-v$(NATS_VERSION)/nats-server $(NATS_BIN); \
	echo "nats-server $(NATS_VERSION) em $(NATS_BIN)"

# A pasta de cada mão leva a versão no nome e o `.pronto` marca a instalação inteira. Um download com
# o hash errado fica em .tools/download e é sobrescrito na próxima tentativa.
tools-maos: $(CODEX_DIR)/.pronto $(AGY_DIR)/.pronto ## baixa o Codex e o Antigravity CLI com versão fixa (ADR-0093), conferindo o hash; fora do make setup e do CI

$(CODEX_DIR)/.pronto:
	@set -euo pipefail; \
	case "$$(uname -s)-$$(uname -m)" in \
	  Darwin-arm64) name=codex-package-aarch64-apple-darwin; expected=$(CODEX_SHA256_darwin-arm64) ;; \
	  Linux-x86_64) name=codex-package-x86_64-unknown-linux-musl; expected=$(CODEX_SHA256_linux-amd64) ;; \
	  *) echo "sem Codex fixado para $$(uname -s)-$$(uname -m)"; exit 1 ;; \
	esac; \
	file=.tools/download/$$name-$(CODEX_VERSION).tar.gz; \
	mkdir -p .tools/download .tools/bin $(CODEX_DIR); \
	echo "baixando $$name.tar.gz ($(CODEX_VERSION)) do GitHub da OpenAI"; \
	curl -fsSL -o $$file https://github.com/openai/codex/releases/download/rust-v$(CODEX_VERSION)/$$name.tar.gz; \
	actual=$$( (command -v sha256sum >/dev/null && sha256sum $$file || shasum -a 256 $$file) | cut -d' ' -f1); \
	if [ "$$actual" != "$$expected" ]; then echo "sha256 não confere: $$actual (esperado $$expected)"; exit 1; fi; \
	tar -xzf $$file -C $(CODEX_DIR); \
	program=$$(find $(CODEX_DIR) -type f -path '*/bin/codex' -perm -u+x | head -1); \
	host=$$(find $(CODEX_DIR) -type f -path '*/bin/codex-code-mode-host' -perm -u+x | head -1); \
	if [ -z "$$program" ] || [ -z "$$host" ]; then echo "o pacote do Codex veio sem o codex ou sem o codex-code-mode-host"; exit 1; fi; \
	ln -sf "../$${program#.tools/}" .tools/bin/codex; \
	touch $@; \
	echo "Codex $(CODEX_VERSION), o pacote com o modo código, em .tools/bin/codex"

$(AGY_DIR)/.pronto:
	@set -euo pipefail; \
	case "$$(uname -s)-$$(uname -m)" in \
	  Darwin-arm64) path=darwin-arm/cli_mac_arm64.tar.gz; expected=$(AGY_SHA512_darwin-arm64) ;; \
	  Linux-x86_64) path=linux-x64/cli_linux_x64.tar.gz; expected=$(AGY_SHA512_linux-amd64) ;; \
	  *) echo "sem Antigravity CLI fixado para $$(uname -s)-$$(uname -m)"; exit 1 ;; \
	esac; \
	file=.tools/download/agy-$(AGY_VERSION).tar.gz; \
	mkdir -p .tools/download .tools/bin $(AGY_DIR); \
	echo "baixando o Antigravity CLI $(AGY_VERSION) do armazenamento público do Google"; \
	curl -fsSL -o $$file https://storage.googleapis.com/antigravity-public/antigravity-cli/$(AGY_BUILD)/$$path; \
	actual=$$( (command -v sha512sum >/dev/null && sha512sum $$file || shasum -a 512 $$file) | cut -d' ' -f1); \
	if [ "$$actual" != "$$expected" ]; then echo "sha512 não confere: $$actual (esperado $$expected)"; exit 1; fi; \
	tar -xzf $$file -C $(AGY_DIR); \
	program=$$(find $(AGY_DIR) -type f -name antigravity | head -1); \
	if [ -z "$$program" ]; then echo "o pacote do Antigravity CLI veio sem o programa"; exit 1; fi; \
	chmod +x "$$program"; \
	ln -sf "../$${program#.tools/}" .tools/bin/agy; \
	touch $@; \
	echo "Antigravity CLI $(AGY_VERSION) em .tools/bin/agy (sem o agy install: nada muda no shell)"

# A imagem do computador do dev (ADR-0096, decisão 6). O contexto da construção é um tar só com o que o
# Dockerfile copia, e não a pasta do repositório: o docker do Homebrew, sem o buildx, manda o contexto
# inteiro para a máquina do Colima, e o .env nunca vai junto. Fora do make check: a construção baixa
# da internet, e é o único momento com rede do computador.
IMAGEM_COMPUTADOR := campsverso-computador

computador-imagem: ## a imagem do computador do dev (ADR-0096): o robô confere a receita, o gerador confere o Dockerfile e o docker build a constrói, com a etiqueta do hash da receita, dos downloads e das travas, e a :atual; baixa da internet, fora do make check
	$(PY) python -m tools.robos.receita
	$(PY) python -m tools.computador.imagem --check
	@set -euo pipefail; tag=$$($(PY) python -m tools.computador.imagem --etiqueta); \
	echo "construindo $$tag"; \
	$(PY) python -m tools.computador.imagem --contexto - \
	  | docker build -f tools/computador/Dockerfile -t "$$tag" -t $(IMAGEM_COMPUTADOR):atual -; \
	echo "imagem $$tag e $(IMAGEM_COMPUTADOR):atual"
