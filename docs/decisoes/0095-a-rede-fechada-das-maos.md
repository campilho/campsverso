# ADR-0095 — A rede fechada das mãos: a alfândega da porta, a medida e o cercado (decisões do complemento do plano do M27)

**Status:** aceita, com a emenda de 28/nov à tarde (a decisão 8) e o adendo de como ficou · **Data:** 2026-11-28 · **Marco:** M27
**Complementa:** `docs/planos/m27-a-rede-fechada.md`; ADR-0089 (as mãos e a porta das mãos); ADR-0093 (as mãos de fora); ADR-0094 (as trocas controladas: o ensaio é a prova da classe A)

## Contexto

A ADR-0089 diz que as mãos trabalham sem a web. O levantamento de 26/nov mostrou que isso valia por omissão, e não por regra:

- **A porta das mãos é a única fronteira,** e repassa o corpo do pedido como veio. Um pedido pode mandar o laboratório sair à rede em nome do dev: as ferramentas do provedor, um conector MCP remoto, um conteúdo por URL.
- **A medida só conhece tokens.** Uma pesquisa feita pelo laboratório não apareceria em lugar nenhum.
- **O Codex 0.171 não oferece a pesquisa** por ser esta versão, e não por uma regra nossa.
- **No cercado,** o DNS resolve, todos os soquetes locais abrem e um comando abre um programa de fora (`open`), que roda sem o cercado.

O plano foi aprovado em 28/nov, como recomendado. Ao aprovar, o usuário lembrou que o M28 traz as máquinas virtuais, onde o controle da rede fica melhor.

**O que o projeto escuta, conferido em 28/nov** com o escritório vivo rodando: o NATS e o gateway em `127.0.0.1`, e no código a porta das mãos e as pilhas do supervisor também. Pelo endereço da rede de casa, as portas recusam a conexão. O WebSocket do gateway só aceita a origem local.

## Decisão

1. **Recusar, nunca reescrever o pedido.** A porta responde 403 e a sessão termina com o motivo. A falha aparece, e a fita continua fiel.
2. **Lista fechada para as ferramentas; lista de negação para os campos de topo e as URLs.** Um tipo de ferramenta desconhecido é recusado, com o nome dele. A lista fechada inteira quebraria a cada campo novo e inofensivo de um harness.
3. **O campo opcional `provider_tools` no `llm.call.completed.v1`,** sem preço por enquanto. Com a lista de permitidas vazia, uma contagem acima de zero quer dizer que a alfândega falhou: as mãos avisam e a sessão termina. O preço entra com o pesquisador.
4. **A regra dos soquetes locais sai inteira** do perfil. Libera-se pelo caminho só o que o ensaio provar necessário.
5. **`(deny lsopen)` nos dois perfis agora,** o das mãos e o do testador. O perfil com `(deny default)` fica para o M28.
6. **O `make ensaio-maos` é um alvo permanente,** sem custo: cada harness de verdade, no cercado, diante de um modelo falso local que grava o pedido. Roda a cada troca de versão de um harness e antes de cada prova paga.
7. **As duas provas de conformidade pagas no fim,** por menos de US$ 1, com o ok do usuário.
8. **Antes da criação do M27,** para o Tiago e o Kenji já trabalharem com a rede fechada. *Não se cumpriu, e a emenda no fim desta ADR troca a ordem: depois da criação e antes do M28.*
9. **O registro nesta ADR.**
10. **O cercado do macOS fica no mínimo,** porque é provisório (a nota da aprovação):
    - continuam valendo com a máquina virtual a alfândega, a medida, a linha do Codex e o ensaio;
    - do cercado entram só as decisões 4 e 5 e a sonda;
    - os Apple Events entram se forem uma regra simples; se não forem, vão para o `futuro.md` e ficam com a máquina virtual.

## Consequências

- **Um campo opcional novo num contrato,** e nenhum tipo de evento novo.
- **Sem custo até o ensaio final.** As duas provas pagas esperam o ok.
- **A ordem do trabalho é a do plano (§5):** o ensaio em modo de observação, a alfândega, a medida, a linha do Codex, o cercado com a sonda, o ensaio de novo e as provas.
- **Este plano não liga a pesquisa na web.** Ele fecha e mede, e deixa o ponto de encaixe: a porta recebe o conjunto de ferramentas do provedor permitidas, vazio por padrão. O pesquisador isolado tem plano próprio.
- **A troca de versão de um harness ganha a prova dela:** o ensaio é o que a ADR-0094 pede para a classe A.
- **Para o plano do M28:** uma máquina virtual não alcança o `127.0.0.1` do Mac. A porta das mãos vai precisar escutar no endereço da rede interna da máquina virtual, e nunca em todas as interfaces. Será a primeira porta do projeto fora do `127.0.0.1`, e a chave da sessão continua sendo o que a protege.
- **Fica mais difícil:** um harness que mande de boa-fé um campo novo é recusado, e o escritório para até a lista ser revista. O ensaio existe para pegar isso antes.

## Emenda de 28/nov, à tarde: a rede fechada entra depois da criação

**O que aconteceu.** A decisão 8 pedia a rede fechada antes da criação do M27. A criação começou no mesmo dia, antes de qualquer parte do plano ser implementada. O escritório vivo abriu dois PRs com "A receita do computador do dev": o #6, do Kenji, às 16:38 UTC, e o #7, do Tiago, às 16:43 UTC. A ordem escrita não se cumpriu.

**Com que rede os dois trabalharam.** A mesma de todos os pedidos desde o M26, sem a web por omissão:
- **As mãos do Tiago** (o Claude Code) têm sete ferramentas e as duas do mundo, e nenhuma delas é de web.
- **O Codex 0.171 do Kenji** não oferece a pesquisa.
- **Nenhuma das brechas do contexto estava fechada.** A medida que mostraria uma saída à rede pelo laboratório é parte deste plano, então os fatos da criação não provam que ela não aconteceu.

**A decisão 8, de novo.** A rede fechada entra **depois da criação e antes do M28:**
- a criação segue com a rede como está, sem parar o escritório no meio;
- o trabalho começa quando a criação terminar, com os PRs dela mesclados ou fechados;
- o M28 não começa sem ela. O marco desta ADR continua o M27.

**O que não muda.** As decisões 1 a 7, a 9 e a 10. As provas pagas da decisão 7 seguem no fim do trabalho, com o ok.

## Adendo: como ficou (28/nov, à noite)

A rede fechada entrou no mesmo dia, depois do merge do PR #6, na ordem do plano (§5).
- **O ensaio em modo de observação** (`make ensaio-maos`, o alvo permanente da decisão 6): o Claude Code do SDK e o Codex 0.171.0, de verdade, no cercado, diante de um modelo falso em processo. O falso da OpenAI pede ao Codex um comando pelo modo código e o testador pelo `/mcp`. Os dois subiram, rodaram o comando e chamaram o robô. O Claude Code manda as ferramentas sem tipo; o Codex, o `exec` livre e funções, no `tools` e nos `additional_tools`. Nenhum dos dois manda nada que a alfândega recuse. Um pedido de cada, sem os textos longos, ficou nas fixtures (`tests/fixtures/maos`).
- **A alfândega** (`hands_customs.py`): uma função por língua, chamada em todo `POST`, nas rotas medidas e nas que só passam, antes do teto e da contagem. Os campos de topo negados são o `mcp_servers` e o `container` na Anthropic, o `prompt` na OpenAI e o `cachedContent` no Gemini; o conteúdo por URL é negado nas três. A recusa é um 403 no formato da língua, e a sessão acaba com o motivo (`a porta recusou …`) e o aviso `hands.gate_blocked`.
- **A medida:** os três leitores contam as ferramentas do provedor (o `server_tool_use` da Anthropic, o `tool_usage` da OpenAI, o `groundingMetadata`, o `urlContextMetadata` e o código do Gemini), e o `llm.call.completed.v1` leva o `provider_tools`. Com uma contagem acima de zero, a porta recusa o resto da sessão (`hands.provider_tool_used`).
- **O Codex por escrito:** `web_search = "disabled"` no `config.toml` da sessão.
- **O cercado:** sem a regra dos soquetes locais e com o `(deny lsopen)`, nos dois perfis. A sonda (`test_hands_fence.py`) roda um script dentro de cada perfil: no das mãos, o DNS, a conexão para fora, o `mDNSResponder`, outro soquete local e o `open` falham, e a porta abre; no do testador, nada abre. Os Apple Events não foram ensaiados, para não abrir no Mac do usuário os pedidos de permissão do sistema: vão para o `futuro.md`, com a máquina virtual do M28.
- **O ensaio de novo,** com a alfândega e o cercado novos: os dois passaram, e a saída de erro do Codex veio limpa. Nenhum harness precisou de um soquete local.
- **As provas pagas** (decisão 7), com o ok do usuário: o Claude Code com o Opus 5.5 passou com 7 respostas, por US$ 0,043; o Codex com o GPT-6.2 Astra, com 12 respostas, por US$ 0,337.

