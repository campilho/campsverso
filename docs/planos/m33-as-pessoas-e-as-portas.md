# M33 — As pessoas e as portas

**Aprovado pelo usuário em 14/dez/2026,** com as sete decisões como recomendadas (ADR-0104).

**Em uma frase:** o escritório passa a saber quem está na tela. Cada pessoa entra com a senha dela e um papel, e o papel decide, no servidor, o que ela vê e o que ela pode fazer. O gerente tem um assento, de uma pessoa por vez. A rede de casa abre o escritório ao tablet e ao celular, só com o login e com HTTPS.

**O M33 está feito quando** (o plano macro, §1):
- o usuário entra como operador no Mac e como jogador no tablet e no celular, pela rede de casa;
- um convidado só assiste: não vê as memórias nem o custo, e nenhum comando dele passa;
- duas pessoas não assumem o gerente ao mesmo tempo: a segunda vê "o gerente está com Fulano";
- o `?view=operator` no endereço não dá mais nada a quem não é operador.

## O que o levantamento mostrou

### O gateway, hoje

- **Não há login.** As rotas ficam no adaptador `realtime_fastapi.py`, o único que importa o FastAPI e o uvicorn. O WebSocket abre em `/ws?view=player|operator`, e a visão é o que o endereço disser.
- **A permissão é a visão.** O gateway confere só se o comando está na lista da visão (`service.py`, linhas 638 e 639). Quem abre `?view=operator` pausa o relógio, muda os tetos de gasto e pareia o telefone.
- **O que já protege:** o gateway escuta só em `127.0.0.1`. O WebSocket recusa uma página de outro site pela origem, e o `/aviso` e o `/alerta` só atendem a própria máquina, sem cabeçalho de origem.
- **A filtragem já é do servidor.** O estado do jogador sai cortado pela percepção e sem o custo (`state.py`), e os eventos `internal` e `observer` vão só ao operador. Isso fica; o que muda é quem escolhe a visão.

### A posse

- **Todo navegador é o mesmo controlador,** `human/camps-browser`, nas duas visões. Por isso duas telas assumem o gerente juntas sem conflito: o kernel vê o mesmo controlador e responde `no_change`.
- **O kernel deixa um controlador tomar o lugar do outro** sem conferir nada: o segundo `possess` troca o controlador e publica o `avatar.possessed.v1` com o anterior. E qualquer tela solta o avatar.
- **O conserto do M32** solta o gerente 2 minutos depois que a última tela fecha, e o aviso de inatividade o solta depois de 10 minutos parado. Os dois passam a valer por pessoa.

### O que já existe e serve

- **As senhas do NATS** já saem do `secrets` e ficam no `.env`. **O código do pareamento do telefone e o crachá da porta das mãos** já comparam com o `hmac.compare_digest`. O M33 usa o mesmo jeito, sem biblioteca nova.
- **O motivo de uma recusa é um texto livre** (`token`), e o id do controlador também, até 128 caracteres. `human/<pessoa>` e um motivo novo, `seat_taken`, cabem sem contrato novo.
- **O uvicorn 0.55 tem o HTTPS** (`ssl_certfile` e `ssl_keyfile`; conferido na versão instalada). O publicado é o 0.56, e a troca fica fora do M33 (ADR-0094).
- **Não há toque na tela.** O menu de ações abre só com o botão direito (`main.ts`, linha 928).

## 1. As pessoas

- **O arquivo das pessoas fica fora do git,** em `privado/pessoas.json`, com a permissão só do dono da máquina (600). O escritório vivo lê o do repositório de trabalho, como já lê o `.env`.
- **Cada pessoa tem:** o login (um id legível, `camps`), o nome que a tela mostra, o papel, a permissão de ensinar o FOS (falsa por padrão; o M36 a usa), o hash da senha e uma geração, que sobe para derrubar todas as sessões dela.
- **O `make pessoa`** cria, troca a senha, muda o papel e tira (`QUEM=`, `PAPEL=`, `TROCAR=1`, `REMOVER=1`). A senha é pedida duas vezes no terminal (`getpass`), nunca por argumento, e precisa de 12 caracteres ou mais.
- **O hash é o `scrypt` da biblioteca padrão** (a decisão 2 da ADR-0101), com N = 2^17, r = 8 e p = 1, o mínimo da OWASP, e um sal de 16 bytes. Nesta máquina, uma conferência leva 0,18 s. O `hashlib.scrypt` precisa do `maxmem` em 256 MiB: com o padrão, ele recusa esse N (conferido).
- **A porta:** `IdentityPort` em `libs/ports`, com `check(login, senha)` e `person(id)`. O adaptador do arquivo fica em `libs/adapters`. Um provedor de identidade padrão entra um dia no lugar dele, quando houver contas e convites.

## 2. Os papéis

Os papéis e as permissões ficam no repositório, como dado, em `config/papeis.yaml`: a visão de cada papel e os comandos que ele manda.

| Papel | Vê | Faz |
|---|---|---|
| **O proprietário** | tudo | tudo; cuida das pessoas pelo terminal; pode tomar um assento |
| **O operador** | a visão do operador, ou a do jogador, se escolher | o relógio, os tetos e o pareamento do telefone; assume o gerente |
| **O jogador** | a visão do jogador | assume o gerente: anda, fala, escreve os pedidos, aceita e devolve |
| **O convidado** | a visão do jogador, sem as memórias e sem o custo | nada: só assiste |

- **O servidor decide.** O `?view=` passa a ser só um pedido: o gateway entrega a visão que o papel permite, e a lista de comandos sai do papel, e não da visão.
- **A visão do convidado é uma terceira visão no servidor** (`guest`), a do jogador sem as memórias, sem as decisões e sem o custo, e sem comando nenhum.
- **Quem fez o quê:** o controlador passa a ser a pessoa (`human/camps`), e o `actor` dos comandos de operação também. A linha do tempo e o arquivo passam a dizer quem pausou o relógio ou subiu o teto.

## 3. A sessão

- **A página de entrada** (`/entrar`) é HTML simples, fora do Phaser, com o login e a senha. Ela é servida mesmo sem sessão; o resto, incluindo a UI e o `/content`, pede a sessão. O `/health` continua aberto, porque o supervisor o usa.
- **A sessão é um cookie assinado,** sem estado no servidor: a pessoa, a geração e a validade, assinados com HMAC-SHA256 por uma chave do `.env` (`GATEWAY_SESSION_KEY`, gerada pelo `make secrets`). Assim a sessão sobrevive à troca de versão, que reinicia o gateway. O cookie é `HttpOnly`, `SameSite=Strict` e, com HTTPS, `Secure`; vale 30 dias.
- **O WebSocket só abre com a sessão válida,** e a origem continua conferida. A sessão é conferida de novo a cada reconexão.
- **As tentativas erradas ganham espera crescente,** por login e por endereço: 1 s, 2 s, 4 s, até 5 minutos, na memória do gateway. A mensagem de erro é a mesma para o login que não existe e para a senha errada.
- **Sair** (`/sair`) apaga o cookie. Derrubar todas as sessões de uma pessoa é subir a geração dela no `make pessoa`.
- **O registro:** quem entrou, quem errou e quem saiu vão ao log do gateway, sem a senha. Não há fato novo do mundo; a posse já diz quem é o controlador.
- **O sandbox e os testes sem login:** `gateway.login: false` faz de toda tela local o proprietário, como hoje. É o padrão do `make sandbox`, do `make jogar` e da maior parte do `make ui-e2e`. O escritório vivo liga o login, e a rede de casa recusa subir sem ele.

## 4. A rede de casa

- **Desligada por padrão** (`gateway.lan: false`). Ligada, o gateway escuta na rede local, só com o login e só com HTTPS: sem um dos dois, ele recusa subir, com o motivo na tela do terminal.
- **O certificado é nosso:** o `make certificado` cria uma autoridade local e o certificado do gateway, para o nome do Mac na rede (`<nome>.local`) e o endereço dele. A chave da autoridade fica em `privado/`; só o certificado público dela vai ao tablet e ao celular. **A autoridade só vale para esses nomes** (as restrições de nome do X.509): se a chave vazar, ela não assina um banco.
- **O certificado vale um ano,** e o `make conferir` avisa um mês antes.
- **Instalar no aparelho:** no iPhone e no iPad, pelo AirDrop, depois o perfil em Ajustes e a confiança total; no Android, pelo instalador de certificados do sistema. O passo a passo vai ao README, no nível 4.
- **O `/aviso` e o `/alerta` continuam só da própria máquina.**

## 5. Os assentos

- **Cada avatar que um humano assume tem um assento, de uma pessoa por vez.** A mesma pessoa em dois aparelhos divide o assento, como hoje: o mesmo controlador, o `no_change` do kernel.
- **No kernel, a regra é genérica:** um avatar com um controlador humano não passa a outro humano. O kernel recusa com `seat_taken`, a não ser que o comando traga `take: true`. É um campo opcional novo no `cmd.avatar.possess.v1`, compatível. O gateway só põe o `take` para quem o papel deixa tomar, o proprietário.
- **Soltar** só vale para quem está no assento, ou para o proprietário.
- **A tela:** a segunda pessoa vê "o gerente está com Fulano" no lugar do "Assumir", e assiste. A que perdeu o assento vê "Fulano tomou o gerente".
- **A soltura do M32** (2 minutos depois da última tela da pessoa, e o aviso de 10 minutos parado) passa a contar por pessoa.

## 6. A tela no toque

O mínimo para testar, como pede o plano macro:
- o toque longo (meio segundo) abre o menu de ações, como o botão direito;
- os painéis cabem na tela pequena, com a fila e a prancheta em tela cheia no celular;
- o resto vira a lista de achados, em `docs/design/achados-do-toque.md`, que é o objetivo do exercício.

## 7. Quem faz o quê

| Quem | O quê |
|---|---|
| **Nós** | tudo do M33 |
| **O usuário** | a pessoa dele pelo `make pessoa`, a autoridade instalada no tablet e no celular, a prova pela rede de casa e um convidado de verdade (outra pessoa da casa) |

## 8. Ordem do trabalho

Cada passo é um commit, com o `check-rapido` verde. Os pushes ficam no fim de cada parte, com o ok do usuário e o `make check` completo, fora do expediente.

**Parte 1: as pessoas e a sessão**
0. A ADR-0104, com as decisões aprovadas.
1. A `IdentityPort`, o arquivo das pessoas e o `make pessoa`, com os testes (o hash, a geração, a senha curta recusada).
2. O cookie assinado, a página de entrada, o `/sair` e a espera crescente, com os testes.
3. O WebSocket e as rotas com a sessão; o `gateway.login` e o sandbox sem login.
   *Push 1, com o login ainda desligado no escritório vivo.*

**Parte 2: os papéis e os assentos**
4. O `config/papeis.yaml`, a visão e os comandos pelo papel, a visão do convidado.
5. O controlador e o `actor` pela pessoa.
6. O `take` no contrato, o `seat_taken` no kernel, com os testes de propriedade; o soltar só de quem está no assento.
7. A tela: "o gerente está com Fulano", a tomada e a soltura por pessoa; o `make ui-e2e` com duas pessoas.
   *Push 2, com o login ligado no escritório vivo, à noite e com o usuário.*

**Parte 3: a rede de casa e o toque**
8. O `make certificado`, com as restrições de nome, e o `make conferir` com a validade.
9. O `gateway.lan`, o HTTPS e a recusa sem login ou sem certificado.
10. O toque longo e os painéis na tela pequena.
    *Push 3.*

**Parte 4: as provas, com o usuário**
11. A autoridade no tablet e no celular, o operador no Mac e o jogador no tablet ao mesmo tempo.
12. O convidado de verdade, que só assiste, e a segunda pessoa que tenta assumir o gerente.
13. A lista de achados do toque.

**O roteiro da prova (a parte 4),** escrito em 15/dez para a noite, depois do push e do login ligado no escritório vivo:

1. **A rede de casa no vivo.** O usuário roda o `make certificado` (a autoridade e o certificado em `privado/certificado`). Depois: `make escritorio-remover`, `make escritorio REDE=sim LEMBRAR=1` e `make escritorio-instalar`. O firewall do Mac está desligado (conferido em 15/dez), então não aparece o pedido de "aceitar conexões".
2. **As pessoas de teste:** `make pessoa QUEM=jogador PAPEL=player NOME="Jogador"` e, para quem da casa for assistir, `make pessoa QUEM=<login> PAPEL=guest`. Depois da prova, `REMOVER=1` tira as que não ficam.
3. **A autoridade nos aparelhos.** No iPhone e no iPad: o `autoridade.crt` pelo AirDrop, o perfil em Ajustes, depois a confiança total em Ajustes > Geral > Sobre > Certificados Confiáveis. No Android, sem AirDrop: o arquivo pelo e-mail para si mesmo ou pelo Drive, depois o instalador de certificados de CA do sistema (pede o bloqueio da tela). Anotar se o aparelho aceitou a autoridade com as restrições de nome (o risco do §12) e qual é o caminho do menu no aparelho.
4. **O passo 11:** o Camps (o proprietário) no Mac, em `http://127.0.0.1:8765/`, na visão do operador; o `jogador` no tablet, em `https://<nome>.local:8766/`, assume o gerente, anda pelo toque, abre o menu com o toque longo e escreve um pedido curto na prancheta. O Mac vê o mesmo mundo e o `human/jogador` na posse.
5. **O passo 12:** a pessoa convidada, no celular dela, entra e só assiste: sem "Assumir", sem memórias e sem custo. Com o gerente no tablet, a convidada vê "O gerente está com Jogador", e o Camps, que é o proprietário, vê "Tomar o gerente" no celular; ele toma, e o tablet vê "Camps tomou o gerente".
6. **O que anotar em `docs/design/achados-do-toque.md`:** a lista "a conferir" de lá, e tudo o que travar, cortar ou sumir na tela pequena, com o aparelho e o navegador.

*Em 15/dez, à noite: o login e a rede de casa ligados no escritório vivo (o `ea7817c`), o Mac e um Galaxy S24 entraram, com a autoridade aceita. Em 16/dez, o usuário deixou o resto da prova para o fim de semana e pediu o acesso mais simples: a autoridade ficou opcional no README, e sem ela o navegador avisa uma vez e segue. A conferir: o WebSocket do Safari do iPhone depois do aviso.*

*Em 19/dez: o usuário faz o iPad e o iPhone no fim de semana, possivelmente no domingo, 20/dez. Um de cada vez basta: o Camps no Mac, o `jogador` no iPad e o convidado no iPhone.*

**O fechamento:** o "Como ficou" na ADR-0104 e neste plano, o diário, o `CLAUDE.md`, o README, o `make sessoes MARCO=M33` e o print do marco.

## 9. Testes do marco

- **Unidade:** o hash e a conferência (com um N pequeno nos testes, pela configuração), a assinatura e a validade do cookie, a geração que derruba, a espera crescente, o papel que decide a visão e os comandos.
- **Propriedade (`hypothesis`):** nenhuma sequência de posses e solturas de duas pessoas deixa o avatar com uma pessoa que não o assumiu por último sem `take`.
- **O gateway:** o `?view=operator` sem o papel recebe a visão do jogador; o convidado não manda nenhum comando; o WebSocket sem sessão é recusado; o `/aviso` continua só local.
- **O `make ui-e2e`:** a entrada, a saída, o convidado e duas pessoas disputando o gerente, num servidor com o login ligado.
- **A rede de casa:** o gateway recusa subir com `lan` sem login ou sem certificado; um teste com o certificado gerado na hora, pelo `httpx` com a autoridade.

## 10. Custo

**Nenhuma chamada de modelo.** O M33 é todo nosso e sem API. O custo é o tempo.

## 11. Decisões

1. **O cookie assinado, sem estado no servidor.** *Recomendo:* a troca de versão reinicia o gateway, e uma sessão guardada na memória derrubaria todo mundo a cada troca; a geração por pessoa dá o "sair de todos os aparelhos". *Na alternativa, a sessão numa tabela SQLite do gateway:* dá para listar e derrubar uma sessão só, mas o gateway ganha um banco que hoje não tem.
2. **O login desligado no sandbox e nos testes** (`gateway.login: false`, toda tela local é o proprietário), ligado no escritório vivo, e obrigatório com a rede de casa. *Recomendo:* o sandbox e o `make ui-e2e` continuam simples, e o que importa, o escritório vivo e a rede, fica fechado. *Na alternativa, o login sempre:* mais uniforme, mas cada teste e cada sandbox pediriam uma pessoa.
3. **O certificado pela biblioteca `cryptography`,** que já está no `uv.lock` (puxada pelo `mcp`, pelo `pyjwt`) e passa a direta das ferramentas, com a classe no registro das dependências. *Recomendo:* as restrições de nome e os testes ficam em Python, iguais no Mac e no Linux. *Na alternativa, o `mkcert`:* é o padrão para certificados locais, mas não lança versão desde a v1.4.4, de 2022, é mais um binário para fixar, e a autoridade dele vale para qualquer nome (o próprio README avisa que quem tem a chave dela emite certificados para qualquer domínio). *Ou o `openssl` da linha de comando:* sem dependência nova, mas o do Mac é o LibreSSL 3.3.6, e o do Linux, outro.
4. **O `take` no comando de posse, e a regra no kernel.** *Recomendo:* é o "no kernel, a regra é genérica" do plano macro, e vale para qualquer cartucho. *Na alternativa, a regra só no gateway:* mais simples, mas um segundo gateway, ou um script, passaria por cima.
5. **A visão do convidado no servidor,** como uma terceira visão. *Recomendo:* esconder no navegador não esconde nada. *Na alternativa, a visão do jogador para o convidado, sem os comandos:* ele veria as memórias do avatar que estiver assumido.
6. **O arquivo das pessoas em `privado/pessoas.json`.** *Recomendo:* fica junto da chave do App e da lista de palavras, fora do git, e o escritório vivo já roda do repositório de trabalho. *Na alternativa, na casa do escritório vivo:* separaria as pessoas do sandbox e do vivo, mas cada lugar pediria o seu `make pessoa`.
7. **O registro numa ADR-0104.**

## 12. Riscos

- **O iOS e as restrições de nome:** se o iPhone não aceitar a autoridade com restrições, a saída é uma autoridade sem elas, guardada com o mesmo cuidado. A prova da parte 4 diz.
- **O cookie com `SameSite=Strict`** não vai num link aberto de outro app (o Telegram, por exemplo); a pessoa cai na página de entrada uma vez. Se incomodar, `Lax`, que ainda barra os envios de outros sites.
- **O Wi-Fi de casa não é uma rede confiável:** por isso o HTTPS desde o começo, e o `/aviso` e o `/alerta` nunca saem da máquina.
- **A troca de versão no meio de uma partida no tablet** derruba o WebSocket por uns 12 s; a sessão sobrevive, e a tela reconecta sozinha, como hoje.

## 13. O que fica para depois

- as contas e os convites, com um provedor de identidade padrão (OIDC);
- a entrada pela internet, fora da rede de casa;
- o resto do toque, pela lista de achados;
- o `/teto +N` pelo telefone, com o login (a decisão 9 da ADR-0103).

## Fontes

Consultadas em 14/dez/2026:
- OWASP, Password Storage Cheat Sheet: o Argon2id primeiro, e o `scrypt` com N = 2^17, r = 8 e p = 1 quando ele falta — https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html
- mkcert, as versões (a v1.4.4 é a última) e o uso no iOS e no Android — https://github.com/FiloSottile/mkcert/releases e https://github.com/FiloSottile/mkcert
- uvicorn, o publicado no PyPI (0.56.0) — https://pypi.org/project/uvicorn/; os parâmetros de HTTPS conferidos na versão instalada (0.55.0), porque a documentação não abriu
- o levantamento do gateway, do kernel e da UI neste repositório, em 14/dez

Consultadas em 15/dez/2026, para a parte 3:
- Apple, "Confiar nos perfis de certificado instalados manualmente no iOS, iPadOS e visionOS" (26/mar/2025): Ajustes > Geral > Sobre > Certificados Confiáveis, e "Ativar Confiabilidade Total para Certificados Raiz" — https://support.apple.com/pt-br/102390
- Google, "Adicionar e remover certificados" (a ajuda do Pixel): Configurações > Segurança e privacidade > Mais configurações de segurança > Criptografia e credenciais > Instalar um certificado; a página só mostra o de Wi-Fi, e o de CA fica para a prova da parte 4 — https://support.google.com/pixelphone/answer/2844832?hl=pt-BR
- uvicorn 0.55.0 instalado: o `ssl_certfile` e o `ssl_keyfile` do `Config`, e o `capture_signals` que cada servidor instala (por isso os dois endereços sobem sem ele)
- cryptography 50.0.2, já no `uv.lock`: o `NameConstraints` e a verificação com o `PolicyBuilder`, que os testes usam para provar que a autoridade não assina outro nome
