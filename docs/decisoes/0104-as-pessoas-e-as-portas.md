# ADR-0104 — As pessoas e as portas: o login, os papéis, a sessão assinada, a rede de casa e os assentos (decisões do plano do M33)

**Status:** aceita · **Data:** 2026-12-14 · **Marco:** M33
**Complementa:** `docs/planos/m33-as-pessoas-e-as-portas.md`; ADR-0101 (o plano macro da v0.5, §1 e a decisão 2); ADR-0102 (a constituição e o registro das dependências); ADR-0103 (a soltura do gerente e o `/teto` pelo telefone)

## Contexto

O M33 é o terceiro marco da v0.5 (ADR-0101). O escritório passa a saber quem está na tela.

O levantamento de 14/dez, no código do `8adfbe4`, achou o que pesa nas decisões:
- **não há login,** e a permissão é a visão que o endereço pede (`?view=operator`). Quem abre essa visão pausa o relógio, muda os tetos e pareia o telefone;
- **todo navegador é o mesmo controlador** (`human/camps-browser`). O kernel deixa um controlador tomar o avatar de outro sem conferir nada, e qualquer tela o solta;
- **a troca de versão reinicia o gateway,** uns 12 s; o que o gateway guardar só na memória se perde nela;
- **o gateway escuta só em `127.0.0.1`** e já confere a origem do WebSocket; o `/aviso` e o `/alerta` só atendem a própria máquina;
- **o `cryptography` já está no `uv.lock`,** puxado pelo `mcp` pelo `pyjwt`; o `mkcert` não lança versão desde a v1.4.4, de 2022; o `openssl` do Mac é o LibreSSL 3.3.6;
- **o `hashlib.scrypt` com N = 2^17** leva 0,18 s nesta máquina e precisa do `maxmem` em 256 MiB.

O usuário aprovou o plano em 14/dez, com as sete decisões como recomendadas.

## Decisão

1. **A sessão é um cookie assinado, sem estado no servidor:** a pessoa, a geração e a validade, assinados com HMAC-SHA256 por uma chave do `.env` (`GATEWAY_SESSION_KEY`). A sessão sobrevive à troca de versão. Subir a geração de uma pessoa derruba todas as sessões dela. O cookie é `HttpOnly`, `SameSite=Strict` e, com HTTPS, `Secure`, e vale 30 dias.
2. **O login fica desligado no sandbox e nos testes** (`gateway.login: false`: toda tela local é o proprietário, como hoje), ligado no escritório vivo e obrigatório com a rede de casa.
3. **O certificado sai da biblioteca `cryptography`,** que passa a dependência direta das ferramentas, com a classe no registro das dependências. A autoridade local tem as restrições de nome do X.509 e só vale para o nome do Mac na rede e o endereço dele. O certificado vale um ano.
4. **O `take` entra no comando de posse, e a regra fica no kernel:** um avatar com um controlador humano não passa a outro humano sem `take: true`, e o kernel recusa com `seat_taken`. O campo é opcional e novo no `cmd.avatar.possess.v1`, compatível. O gateway só o põe para quem o papel deixa tomar.
5. **A visão do convidado é uma terceira visão no servidor** (`guest`): a do jogador sem as memórias, sem as decisões e sem o custo, e sem comando nenhum.
6. **O arquivo das pessoas fica em `privado/pessoas.json`,** fora do git, com a permissão 600. O hash é o `scrypt` da biblioteca padrão, com N = 2^17, r = 8 e p = 1 e um sal de 16 bytes; a senha tem 12 caracteres ou mais e é pedida no terminal pelo `make pessoa`, nunca por argumento.
7. **O registro nesta ADR.**

## Consequências

- **Um contrato muda, de forma compatível:** o `take` opcional no `cmd.avatar.possess.v1`. O motivo `seat_taken` e o controlador `human/<pessoa>` cabem nos campos de texto de hoje.
- **A lista de comandos de uma tela sai do papel,** em `config/papeis.yaml`, e não mais da visão. O `?view=` passa a ser só um pedido.
- **A linha do tempo e o arquivo passam a dizer quem** pausou o relógio, subiu o teto ou assumiu o gerente.
- **O sandbox, o `make jogar` e a maior parte do `make ui-e2e` não mudam** para quem os usa: o login fica desligado neles.
- **O que o usuário faz:** a pessoa dele pelo `make pessoa`, a chave da sessão no `.env` pelo `make secrets`, a autoridade instalada no tablet e no celular, a prova pela rede de casa e um convidado de verdade.
