# ADR-0110 — A equipagem: os perfis dos devs, o desenho antes do plano e o quarto dev (decisões do plano do M38)

**Status:** aceita · **Data:** 2026-12-21 · **Marco:** M38
**Complementa:** `docs/planos/m38-a-equipagem.md`; `docs/planos/v0.5-os-modelos-e-o-esforco.md` (o estudo); ADR-0101 (a emenda de 21/dez); ADR-0093 (um dev por laboratório); ADR-0105 (a ficha); ADR-0106 (o projeto); ADR-0108 (a reunião)
**Emenda:** ADR-0109 (o exame e o fechamento passam a ser o M39)

## Contexto

Antes do ensaio da tela da ficha, o usuário pediu um estudo amplo: os testes da Artificial Analysis, o esforço de cada modelo, o uso dos harnesses, o lote, o FOS, o gerente, um dev novo e os modelos de peso aberto. O estudo mostrou que:
- todos os devs rodam com o esforço `medium`, e as mãos herdam o esforço da mente, sem um campo próprio;
- o esforço muda muito o resultado e o custo, e o melhor ponto é outro em cada modelo;
- o plano de um projeto sai sem que nenhum dev tenha lido o repositório;
- o lote, pela metade do preço, não é usado.

O usuário aprovou o plano em 21/dez, com as seis decisões como recomendadas.

## Decisão

1. **A equipagem é um marco próprio, o M38,** antes do ensaio e do exame, que passam a ser o M39.
2. **A ficha tem o perfil de executar e o de planejar das mãos,** cada um com o modelo e o esforço. Sem eles, vale o de antes: o modelo e o esforço da mente.
3. **O desenho vem antes do plano:** cada dev da reunião lê o repositório com as mãos, no perfil de planejar e sem mudar nada, e entrega um texto de até 3.000 caracteres. O plano espera os desenhos por até uma hora de expediente.
4. **Quem planeja é o dev da OpenAI,** com o GPT-6.3 Astra no esforço `high`.
5. **O pedido devolvido duas vezes volta no perfil de planejar** antes de esperar o gerente.
6. **Um dev por laboratório, quatro no escritório:** o Tiago (Anthropic), o Rafael (OpenAI, no lugar do Kenji), a Lívia (Google) e a Mei (DeepSeek), que pega os pedidos pequenos e os consertos.
7. **O Kenji sai sem passar a memória.** A história dele fica nos mundos 03 a 05 e nos PRs. O Rafael começa com as regras da casa e o Registro do FOS.
8. **O elenco novo trabalha no mundo 06.** O demo e os testes ficam com o elenco de hoje até o exame fechar, para não gravar fitas de novo.
9. **A DeepSeek pela API dela,** com o preço fora do pico, que cobre o nosso expediente inteiro. O Claude Code a usa pela rota no formato da Anthropic; o OpenCode é a reserva.
10. **A reflexão da noite e os resumos do FOS vão no lote** da Anthropic.
11. **A prova dos perfis** mede as configurações nas nossas tarefas, até US$ 30, e as fichas usam o que ela mostrar.
12. **O marco custa até US$ 35.**

## Emenda de 21/dez: o mundo escolhe a equipe

O elenco do cartucho valia para todos os mundos, e as funções vinham só da ficha. Pôr o Rafael e a Mei no elenco os traria também ao demo e aos testes (contra a decisão 8), e tirar o "planejar" do Tiago mudaria o mundo 05 vivo. O usuário decidiu em 21/dez que **o mundo escolhe o elenco e as funções**, no caminho do editor de mapas e de personagens que a v0.5 deixou para depois (ADR-0101, decisão 5): o arquivo do mundo passa a ser o lugar que esse editor um dia vai escrever.

13. **O arquivo do mundo dá parâmetros ao cartucho** (`parametros:`). O kernel só os entrega pelo `WorldBuilder.parameters` e não os lê; cada cartucho os lê como quiser. Sem eles, o cartucho monta o mundo de sempre.
14. **No escritório, os parâmetros são o elenco, as funções e as mesas:** `elenco` diz os devs que nascem no mundo, `funcoes` vale por cima das da ficha, e `mesas` dá a mesa a quem chega (a de quem não está no elenco fica livre). Quem está marcado `extra` no elenco do cartucho (o Rafael e a Mei) só nasce no mundo que o pede.
15. **A equipe é uma só para todos os processos:** as fichas de um mundo são as de quem não é dev e as dos devs dele, com as funções do mundo. O "Para quem" da tela, os nomes, a mesa de decisão do gerente e as instruções da mente leem a mesma equipe que o kernel monta; a mente se refaz com as funções do mundo (`Mind.with_functions`).

## Emenda de 22/dez: a OpenAI e o Google direto na porta de modelo, e o lote para depois

Até aqui, as mãos falavam direto com o laboratório (ADR-0093, decisão 2), mas a porta de modelo só ia direto à Anthropic e à DeepSeek, que fala no formato da Anthropic; as mentes do dev da OpenAI e da Lívia e o revisor de outra família iam pela OpenRouter (ADR-0093, decisão 3). O usuário já tem créditos na OpenAI e no Google, e decidiu em 22/dez que a porta de modelo também vai direto a eles.

16. **A porta de modelo fala com a OpenAI e com o Google direto,** cada um na língua dele, com a chave que as mãos já usam (`OPENAI_API_KEY`, `GEMINI_API_KEY`). O provedor direto ganha a língua (a da Anthropic, a da OpenAI ou a do Gemini), e o mundo escolhe, por modelo, quem vai direto. No mundo 06, as mentes do Rafael e da Lívia e o revisor passam a ir direto; a OpenRouter continua nos mundos e nas arenas de antes. Pede a conformidade curta das mentes e do revisor, em centavos.
17. **O `cache_discount` da OpenRouter sai do marco** (era o item 7 do plano): com as mentes e o revisor direto, o cache é o que o laboratório cobra, e a OpenRouter fica sem uso no mundo 06.
18. **O lote da noite fica para depois** (era a decisão 10): no mundo 06 só a mente do Tiago passa pela Anthropic, e o lote pouparia uns US$ 1,50 por mês. Está no `futuro.md`, com a conta.


## Como ficou (23/dez, o fechamento)

- **O "pronto quando" do plano:**
  - **os perfis:** a ficha tem `hands` (executar), com o sistema, o modelo e o esforço, e dentro dele `plan` (planejar), com o modelo e o esforço. A sessão das mãos leva o perfil do pedido, e não o esforço da mente. A prancheta e a devolução mostram o perfil, e o `make medida` separa as sessões por perfil;
  - **o desenho antes do plano:** a função `desenhar` lê o repositório no perfil de planejar e entrega um texto de até 3.000 caracteres. O plano espera os desenhos por até uma hora de expediente, e o mural os põe numa fase só deles, "O desenho";
  - **o conserto que sobe:** a terceira volta de um pedido vai no perfil de planejar;
  - **a Mei:** passou na conformidade de 21/dez e fez as quatro tarefas da prova pelo Claude Code com a DeepSeek, por US$ 0,14 a configuração;
  - **o lote:** adiado (a decisão 18);
  - **a prova:** está em `docs/arena/m38-os-perfis.md`. Das 14 configurações, 12 fizeram as quatro tarefas depois das três correções da prova, e o esforço maior não fez nenhuma tarefa que o menor não fez. As fichas do Tiago (Opus 5.6 medium) e da Lívia (Neon high) mudaram, e as do Rafael e da Mei ficaram;
  - **o mundo 06:** está no escritório vivo desde 22/dez. O push de 23/dez trouxe a rota direta (`direto:` no arquivo do mundo, lido pelo `for_world`) e as fichas novas. O vivo trocou às 00:59, com 14 segundos fora do ar, e as mentes subiram sem aviso de chave.
- **A rota direta** (decisões 16 e 17):
  - A OpenAI vai pela Responses API, com `store: false` e o raciocínio cifrado guardado num bloco próprio, que volta como veio.
  - O Google vai pelo `generateContent`, com as partes guardadas inteiras, para a assinatura do pensamento voltar na mesma parte.
  - O que o Gemini manda como resposta quebrada vira um erro que se tenta de novo.
  - As mãos do Claude Code só recebem os provedores diretos na língua da Anthropic.
  - A conformidade curta passou nos dois, por US$ 0,20: todas as respostas vieram do laboratório, com o cache lido.
- **Os três erros da prova** estão no relatório:
  - o conserto num caminho protegido pela constituição, que rodou de novo no robô `resumo`;
  - um caso injusto no teste escondido;
  - cinco graves falsos do revisor no texto.
  
  A tabela gerada fica como a prova a deu, e a corrigida vem logo abaixo dela.
- **O teto do Google:** o projeto do AI Studio tem um teto de gasto por mês, e ao bater nele o Antigravity recebe o 429. O usuário subiu o teto. Quem cuida dele é o proprietário, como os saldos.
- **Fica para depois** (`futuro.md`):
  - o Helium ou o Hydrogen para a Lívia, já que o Antigravity fixado não tem o Helium;
  - uma linha nas instruções do revisor para conferir os números na fonte, com uma calibração nova;
  - o lote da noite.
- **Os números:**
  - 22 commits, 206 arquivos, 14.767 linhas a mais e 623 a menos;
  - no `make check` do push, 2.240 testes em Python e 321 na tela, mais os 27 da tela no navegador, no Linux;
  - a API custou US$ 14,20, para o teto de US$ 35.
