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
