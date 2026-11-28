# Plano do M27, complemento — a rede fechada

*Proposto em 26/nov/2026, na reavaliação da arquitetura pedida pelo usuário em 25/nov. **Aprovado em 28/nov/2026, como recomendado,** com a nota do §12. **A ordem mudou no mesmo dia:** a criação começou antes, e a rede fechada entra depois dela e antes do M28 (a emenda da ADR-0095). **Implementado em 28/nov, à noite:** como ficou está no adendo da ADR-0095. Fecha o que o plano do M27 prometeu e não entregou ("o DNS no sandbox", §3) e o que a reavaliação achou na porta das mãos. As decisões estão na ADR-0095, que complementa a ADR-0089 e a ADR-0093.*

**Em uma frase:** a ADR-0089 diz que as mãos trabalham sem a web. Hoje isso vale por omissão, e não por regra. Este plano troca a omissão pela regra em três lugares: a porta das mãos, o Codex e o cercado.

**O que este plano não faz:** ele não liga a pesquisa na web. Ele fecha e mede. Ligar a pesquisa (o pesquisador isolado) é outro plano, e este deixa os dois pontos de encaixe prontos (§1 e §2).

**Pronto quando:**
- **A porta recusa** todo pedido que mande o laboratório sair à rede em nome do dev, nas três línguas: as ferramentas do provedor, o conector MCP remoto e o conteúdo por URL.
- **A porta conta** o uso de ferramentas do provedor que a resposta declarar, e avisa quando o número não for zero.
- **O Codex roda com a pesquisa desligada por escrito,** e um ensaio confere o pedido que ele manda.
- **No cercado:** o DNS não resolve, nenhum soquete local abre e um comando não abre um programa de fora.
- **Uma sonda** roda dentro do perfil de verdade e prova cada item do cercado.
- **As mãos seguem inteiras:** o Claude Code e o Codex passam no ensaio sem custo e, com o ok do usuário, na prova de conformidade paga.
- **O mundo intacto:** nenhum tipo de evento novo; o `make check` verde.

## O que o levantamento mostrou

Tudo abaixo foi lido no código em 26/nov. Os itens 5 a 7 foram ensaiados sem custo, com os programas de verdade dentro de um `sandbox-exec`, diante de um servidor falso local.

1. **A porta é a única fronteira.** A chave da sessão mora dentro do cercado, porque o harness precisa dela. Qualquer comando do dev pode chamar a porta direto, com `curl` e essa chave. O que a porta repassa, o modelo pode pedir. A configuração de um harness não segura nada: ela vale só para o próprio harness.
2. **A porta repassa o corpo como veio.** Ela confere a rota e os cabeçalhos, por lista fechada, e manda o corpo cru ao laboratório (`content=raw` em `_once` e `_stream`, `hands_gate.py`). Nunca olha o que o pedido pede.
3. **Por onde um pedido faz o laboratório sair à rede.** A lista vem da documentação de cada API como a conhecemos. **Conferir de novo, na documentação do dia, antes de fechar a lista:**

   | A língua | As ferramentas do provedor | Outros campos |
   |---|---|---|
   | a Anthropic | `web_search_*`, `web_fetch_*`, `code_execution_*`, `mcp_toolset` | `mcp_servers` no topo; imagem ou documento com `source.type: "url"` |
   | a OpenAI (Responses) | `web_search*`, `mcp` (com `server_url`), `code_interpreter`, `file_search`, `image_generation`, `computer_use*` | `image_url` e `file_url` com `http(s)`; `prompt` (um modelo guardado, que pode trazer ferramentas) |
   | o Gemini | `googleSearch`, `urlContext`, `codeExecution`, `googleSearchRetrieval` | `fileData.fileUri` com `http(s)` |

   Com o `web_fetch` ou uma imagem por URL, o endereço leva o dado: `https://…/x.png?d=<o que se quer tirar>`.
4. **A medida só conhece tokens.** O `UsageReader._take` lê quatro campos. As pesquisas vêm em outro lugar: na Anthropic, em `usage.server_tool_use`; na OpenAI, em `tool_usage.web_search.num_requests`. A fita da prova do Codex traz esse campo 36 vezes, sempre com zero. A conferir: onde o Gemini declara.
5. **O Codex 0.171 não oferece a pesquisa hoje** (o ensaio):
   - o pedido dele tem só três espaços de nomes, com ferramentas dos tipos `custom` e `function`: `functions` (o `exec`, o `wait`, o `request_user_input`…), `clock` e `collaboration` (o `spawn_agent`…);
   - nenhuma menção a `web_search` no corpo inteiro;
   - a chave `web_search` existe no `config.toml`, com os valores `disabled`, `cached`, `indexed` e `live`. Outro valor, e o Codex não sobe;
   - com `"live"` e o nosso provedor, a ferramenta continuou fora do pedido.

   A brecha está fechada pelo comportamento desta versão, e não por uma regra nossa.
6. **O DNS resolve dentro do cercado** (o ensaio):

   | O perfil | O DNS (`pypi.org`) | A conexão para fora | Os soquetes locais |
   |---|---|---|---|
   | o de hoje | resolve | cortada | todos abrem |
   | sem a regra `(remote unix-socket)` | falha | cortada | nenhum abre |
   | com a regra e o `mDNSResponder` negado | falha | cortada | os outros abrem |

   A regra abre todos os soquetes locais da máquina, e não só o do DNS: o do agente de SSH do usuário, por exemplo. O Codex sobe e chama o modelo sem nenhum soquete local. **Não ensaiado:** o Codex rodando comandos pelo modo código, e o Claude Code.
7. **Um comando no cercado abre um programa de fora.** O perfil começa com `(allow default)`. O `/usr/bin/open`, de dentro dele, abriu a Calculadora, que rodou fora do cercado. Pelo mesmo caminho, `open "https://…?d=<dado>"` abre o navegador do usuário, com os logins dele. É mais largo que o DNS: um comando, qualquer tamanho. Com `(deny lsopen)` no perfil, o `open` falhou. **O perfil do testador tem o mesmo buraco** (`workshop_local.py`), e ele roda o código que o dev escreveu. **Não ensaiado:** os Apple Events (`osascript`) e os outros serviços Mach.

## 1. A alfândega da porta

Uma função pura por língua, que diz o que um pedido tem de proibido. A porta a chama em todo `POST`, depois de conferir a chave e antes do teto e da contagem. Vale para as rotas medidas e para as que só passam (o `count_tokens` também leria uma URL).

- **As ferramentas, por lista fechada.** Passa só o que roda do nosso lado:
  - a Anthropic: a entrada sem `type`, ou com `type: "custom"`;
  - a OpenAI: `function`, `custom` e `namespace` (aberto por dentro), no campo `tools` e nos itens `additional_tools` da entrada;
  - o Gemini: a entrada só com `functionDeclarations`.

  A lista é o que o ensaio vê cada harness mandar (§5, passo 1). Um tipo desconhecido é recusado, com o nome dele na mensagem.
- **Os campos de topo e o conteúdo por URL, por lista de negação:** os da tabela do levantamento. Conteúdo embutido (`base64`, `data:`) passa.
- **Recusar, nunca reescrever.** A porta responde 403, com o formato de erro da língua, e a sessão termina com o motivo, como já acontece no teto. O corpo não muda: o hash do pedido e a fita continuam fiéis.
- **O aviso.** A porta guarda o que recusou (`gate.blocked`). As mãos o repassam pelo `warn` que já existe (`hands.gate_blocked`), e ele vai no `reason` do `workshop.session_finished.v1`.
- **O ponto de encaixe.** A porta recebe o conjunto de ferramentas do provedor permitidas, vazio por padrão. Quem chama hoje passa o vazio. O pesquisador, no plano dele, abre uma porta própria com `web_search`.

Onde: uma função `forbidden(body)` no `Dialect` (`hands_gate.py`, `hands_dialects.py`), com as regras num módulo novo, `hands_customs.py`.

## 2. A medida

- **Os leitores** (`UsageReader`, `ResponsesReader`, `GeminiReader`) passam a ler o uso de ferramentas do provedor que a resposta declarar: um mapa do nome à contagem.
- **O contrato:** um campo opcional `provider_tools` no `llm.call.completed.v1` (um objeto, do nome à contagem), presente só quando algum número passa de zero. O `ModelResponse` ganha o campo, e o decorador da medida o copia.
- **O alarme:** com a lista de permitidas vazia, uma contagem acima de zero quer dizer que a alfândega falhou. As mãos avisam (`hands.provider_tool_used`) e a sessão termina.
- **Sem preço por enquanto.** O preço por pesquisa entra na tabela do ambiente junto com o pesquisador. Até lá, nada pode ser cobrado: a alfândega recusa.

## 3. O Codex por escrito

- O `codex_config()` ganha a linha `web_search = "disabled"`.
- Um teste confere a linha no `config.toml` gerado.
- O ensaio do §5 confere o pedido de verdade a cada troca de versão.

## 4. O cercado

- **Os soquetes locais:** tirar a regra `(allow network-outbound (remote unix-socket))` do `sandbox_profile()`. Se o ensaio mostrar que um harness precisa de um soquete, liberar aquele, pelo caminho, com o motivo num comentário.
- **Abrir programas:** `(deny lsopen)` nos dois perfis, o das mãos (`hands_fence.py`) e o do testador (`workshop_local.py`).
- **Os Apple Events:** ensaiar o `osascript` de dentro do perfil e, se passar, negar (`appleevent-send`). A sintaxe é a conferir nesta versão do macOS.
- **A sonda:** um teste que gera o perfil pela função de verdade, roda um script dentro dele e confere:
  - o DNS falha;
  - a conexão para fora falha, e a da porta das mãos abre;
  - o `mDNSResponder` e outro soquete local não abrem;
  - o `open` não abre um programa (e a sonda o fecha, se abrir).

  Só no Mac, como os outros testes do cercado. O `test_hands_antigravity.py` já roda código dentro de um perfil.
- **O `futuro.md`:** sai "o DNS no sandbox das mãos"; entram os serviços Mach, que ficam sem ensaio.

## 5. A ordem do trabalho

1. **O ensaio, em modo de observação.** Um alvo `make ensaio-maos`, sem custo: cada harness de verdade, no cercado, diante de um modelo falso local que grava o pedido. Ele escreve, por harness, os tipos de ferramenta, os campos de topo e as fontes de conteúdo. Para o Codex, o método de 26/nov: um servidor que grava o corpo do `POST /v1/responses` e responde 400; o `codex` do pacote, com o `CODEX_HOME` próprio. Para os comandos, a OpenAI falsa do ensaio de 23/nov, que pede ferramentas. O Claude Code entra do mesmo jeito, diante de uma Anthropic falsa. O Antigravity fica com os testes do conector: ele não cabe no cercado (ADR-0093, emenda).
2. **A alfândega,** com as listas do passo 1 e um teste por língua: cada item da tabela é recusado, e o pedido de cada harness passa.
3. **A medida** e o campo opcional do contrato (`make contracts`, os exemplos e o `CHANGELOG.md`).
4. **A linha do Codex.**
5. **O cercado e a sonda.**
6. **O ensaio de novo,** agora com a alfândega e o cercado novos: as mãos sobem, rodam comandos e chamam os robôs.
7. **As provas pagas,** com o ok do usuário: `make conformidade MAOS=claude_code` e `MAOS=codex`.
8. **O registro:** a ADR, o diário, o `futuro.md` e a linha do `CLAUDE.md`.

**Antes da criação do M27.** A receita do computador sai de um "Para todos" ao vivo, com o Tiago e o Kenji trabalhando. É melhor que eles já trabalhem com a rede fechada.

*Não se cumpriu: a criação começou em 28/nov à tarde, antes de este plano ser implementado. Pela emenda da ADR-0095, a rede fechada entra depois da criação e antes do M28.*

## 6. Contratos

- `llm.call.completed.v1`: o campo opcional `provider_tools`.
- Mais nada. Nenhum tipo novo.

## 7. Testes do marco

- **A alfândega:** por língua, cada ferramenta do provedor, o `mcp_servers`, a URL em imagem e em arquivo; o pedido de cada harness, gravado no ensaio, passa inteiro; a recusa não conta como chamada nem gasta o teto.
- **A medida:** uma resposta com pesquisas declaradas gera o campo; com zero, o evento sai como hoje; as fitas de hoje tocam sem mudar.
- **O Codex:** a linha no `config.toml`.
- **O cercado:** a sonda, nos dois perfis.
- **O que não pode quebrar:** `make check` e `make ui-e2e`.

## 8. Custo

Zero até o passo 6: o ensaio usa modelos falsos locais. As duas provas de conformidade do passo 7 custam menos de US$ 1 (a do Codex custou US$ 0,34 em 23/nov).

## 9. Riscos

- **A alfândega recusa algo que um harness manda de boa-fé,** e o escritório para. O passo 1 existe para isso, e a mensagem da recusa diz o tipo. A prova de conformidade pega o resto.
- **Um harness precisa de um soquete local.** Libera-se aquele, pelo caminho.
- **Um laboratório cria um campo novo que sai à rede.** As ferramentas estão em lista fechada. Os campos de topo e as URLs estão em lista de negação: rever a cada troca de versão, no ensaio.
- **O Linux.** O cercado não existe lá. A alfândega vale em qualquer sistema, porque mora na porta.

## 10. Fora deste plano

- **Ligar a pesquisa na web:** o pesquisador isolado, com plano próprio.
- **O proxy de saída com lista de domínios:** o computador do M28.
- **O perfil com `(deny default)`:** trocar a base do perfil. O isolamento de verdade vem com o computador do M28.
- **A porta de modelo das mentes:** os pedidos dela são montados pelo nosso código, sem ferramentas do provedor.
- **O `request_user_input` e o `collaboration` do Codex:** o ensaio mostrou que ele os oferece ao modelo. Interessam ao "dev pergunta" do M29.

## 11. Decisões

Aprovadas em 28/nov, todas como recomendado (ADR-0095).

1. **Recusar, nunca reescrever o pedido.** *Recomendação: recusar. A falha aparece, e a fita continua fiel.*
2. **Lista fechada para as ferramentas; lista de negação para os campos de topo e as URLs.** *Recomendação: sim. A lista fechada inteira quebraria a cada campo novo e inofensivo de um harness.*
3. **O campo opcional `provider_tools` no `llm.call.completed.v1`, sem preço por enquanto.** *Recomendação: sim. O preço entra com o pesquisador.*
4. **Tirar a regra dos soquetes locais inteira,** em vez de negar só o do DNS. *Recomendação: tirar inteira, e liberar pelo caminho só o que o ensaio provar necessário.*
5. **`(deny lsopen)` nos dois perfis agora; o perfil com `(deny default)` fica para o M28.** *Recomendação: sim.*
6. **O `make ensaio-maos` como alvo permanente,** rodado a cada troca de versão de um harness e antes de cada prova paga. *Recomendação: sim.*
7. **As duas provas de conformidade pagas no fim,** menos de US$ 1, com o ok. *Recomendação: sim.*
8. **Antes da criação do M27.** *Recomendação: sim.* Trocada no mesmo dia pela emenda da ADR-0095: depois da criação e antes do M28.
9. **O registro na ADR-0095,** que complementa a ADR-0089 e a ADR-0093. *Recomendação: sim.*

## 12. A nota da aprovação: o que o M28 muda

Ao aprovar, o usuário lembrou que o M28 traz as máquinas virtuais, e que o controle da rede fica melhor nelas.

- **O que continua valendo com a máquina virtual:** a alfândega e a medida, que moram na porta e valem em qualquer sistema; a linha do Codex; o ensaio.
- **O que é provisório:** as regras do cercado do macOS (§4). Por isso elas ficam no mínimo: tirar a regra dos soquetes, pôr o `(deny lsopen)` e a sonda. Os Apple Events entram só se forem uma regra simples; se não forem, vão para o `futuro.md` e ficam com a máquina virtual.
- **Para o plano do M28:** em 28/nov, tudo o que o projeto escuta está em `127.0.0.1` (o NATS, o gateway, a porta das mãos e as pilhas do supervisor), e pelo endereço da rede de casa as portas recusam. Uma máquina virtual não alcança o `127.0.0.1` do Mac. A porta das mãos vai precisar escutar no endereço da rede interna da máquina virtual, e nunca em todas as interfaces: será a primeira porta do projeto fora do `127.0.0.1`.
