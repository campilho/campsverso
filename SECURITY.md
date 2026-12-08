# Segurança

O Campsverso é um projeto pessoal e aberto: uma plataforma de simulação em que agentes de IA vivem e trabalham em mundos 2D. Este texto diz o que conta como falha de segurança e como relatar uma.

## Como relatar

**Pelo formulário privado do GitHub:** na aba **Security** do repositório, **Report a vulnerability** ([o atalho](https://github.com/campilho/campsverso/security/advisories/new)). Só quem mantém o projeto lê o relato.

Por favor, não abra uma issue nem um PR público para uma falha, e não a publique antes da correção.

Ajuda muito trazer:
- a versão (a tag, como `v0.4.0`, ou o commit);
- o que acontece e o que deveria acontecer;
- os passos para repetir, num mundo de sandbox (`make sandbox`), nunca no escritório vivo de outra pessoa.

## O que esperar

O projeto é mantido por uma pessoa, no tempo livre. A meta é responder em até 7 dias e dizer se a falha foi aceita. A correção sai no `main` com um aviso publicado no GitHub, e quem relatou recebe o crédito, se quiser.

## O que conta

- **O cercado do dev:** um agente que sai do espaço dele, chega à rede, lê uma chave ou escreve fora da oficina (a porta das mãos, a alfândega, o cercado e o computador do dev, ADR-0089, ADR-0095 e ADR-0096).
- **A constituição:** um patch do dev que passa pela revisão da oficina mudando o que ela guarda (`libs/adapters/src/campsverso_adapters/workshop_review.py`).
- **A visibilidade:** um controlador que vê uma regra oculta ou um evento `internal` (o princípio 5 do `CLAUDE.md`).
- **As chaves:** um caminho em que uma chave de API, um token ou uma senha do NATS vaza para um log, um evento, um PR ou a tela.
- **As dependências:** uma versão travada com uma falha conhecida que nos atinge e que não está na triagem (`docs/arquitetura/dependencias-externas.md`).

## O que não conta

- **O escritório roda numa máquina só,** com o gateway e o NATS em `127.0.0.1`. Quem já tem acesso à máquina tem acesso ao mundo: isso é esperado.
- **Os mundos de teste e os sandboxes,** com as senhas e os tokens falsos dos testes.
- **Um aviso do Dependabot ou da OSV já aceito com o motivo** na triagem do registro (`tools/dependencias/registro.yaml`).
- **O comportamento de um modelo** (uma resposta errada, um dev que faz um mau trabalho) sem que ele passe por uma das travas acima.
