# M38 — A equipagem

*O M38 está feito (23/dez), menos o lote da noite, que o usuário adiou em 22/dez: o "Como ficou" na §15.*

**Proposto em 20/dez/2026 e aprovado pelo usuário em 21/dez,** com as seis decisões como recomendadas (ADR-0110). Nasce do estudo `v0.5-os-modelos-e-o-esforco.md` e das três respostas do proprietário no mesmo dia:

- **A equipagem entra antes do ensaio.** O exame e o fechamento passam a ser o M39 (o plano `m39-o-exame-e-o-fechamento.md` muda de nome; a parte 1 dele já está feita).
- **O quarto dev é o DeepSeek, com um personagem chinês.** O Kenji sai, e entra outra pessoa no lugar dele, com a OpenAI.
- **Quem planeja é o GPT-6.3 Astra,** o mais barato dos dois candidatos.

**Em uma frase:** cada dev ganha um perfil para planejar e outro para executar, com o modelo e o esforço das mãos; a reunião ganha o desenho, em que cada um lê o repositório antes do plano; o escritório passa a quatro devs, um por laboratório; e uma prova paga mede tudo isso nas nossas tarefas antes do ensaio.

**O marco está feito quando:**
- a ficha diz o perfil de planejar e o de executar de cada dev, e a sessão das mãos usa o esforço do perfil, e não o da mente;
- num projeto, os devs desenham antes do plano, e o plano sai do dev que planeja, com os desenhos;
- um pedido devolvido duas vezes volta com o perfil de planejar;
- o quarto dev programa com o DeepSeek pelo Claude Code, no computador dele;
- a reflexão da noite e os resumos do FOS vão no lote, pela metade do preço;
- a prova dos perfis está em `docs/arena/m38-os-perfis.md`, e as fichas usam o que ela mostrou;
- o mundo 06 roda com os quatro devs.

---

## 1. O elenco

**Um dev por laboratório** (a decisão 1 da ADR-0093 continua):

| Dev | Laboratório | O que faz no projeto |
|---|---|---|
| Tiago | Anthropic | programa, testa e faz tela |
| **o dev novo da OpenAI** (no lugar do Kenji) | OpenAI | **planeja** e programa |
| Lívia | Google | programa e faz tela |
| **o dev chinês** | DeepSeek | programa os pedidos pequenos e os consertos (o dev especializado) |

**A função de planejar passa do Tiago ao dev da OpenAI,** que planeja com o Astra 6.3.

**O Kenji sai do mundo 06, e a história dele fica:**
- os PRs #6, #8 e #14 continuam com o nome dele;
- os mundos 03 a 05 e o arquivo de cada um não mudam;
- a memória dele fica no 05.

O dev novo chega sem a memória do Kenji: ela é feita de episódios dele ("eu fiz o PR #8"), que confundiriam outra pessoa. As regras da casa e o Registro do FOS valem para todos desde o primeiro dia. O Tiago e a Lívia levam a memória pelo `make mundo-novo DE=office-campsverso-05 PARA=office-campsverso-06 QUEM=tiago,livia`.

**Os ids são novos.** O id `kenji` fica nos mundos antigos, nos testes e nas fitas, que não mudam: trocar o nome de quem já existe mexeria em 116 arquivos e pediria gravar fitas de novo.

**A arte:**
- Os dois personagens novos vêm do Claude Design, como a Lívia veio no M28: a folha LPC e o retrato de cada um.
- Eu escrevo o pedido de arte em `docs/design/briefing-elenco-novo.md`, e você o leva à sessão de desenho.
- Até a arte chegar, cada um usa uma das folhas guardadas na pasta (o senhor de terno, a Dandara), e o mundo 06 já roda.

**O personagem chinês:** um dev como os outros, descrito pelo trabalho e pelo jeito dele, sem caricatura. Mora em São Paulo e trabalha na sala com os outros; o nome, a idade e o jeito saem da decisão 1.

## 2. Os perfis

**A ficha ganha o esforço das mãos e o perfil de planejar.** São campos opcionais novos no contrato, sem mudar a versão:

```yaml
hands:
  system: codex
  model: gpt-6.2-sol       # o perfil de executar: o padrão
  effort: xhigh
  plan:                    # o perfil de planejar: o desenho, o plano e o conserto
    model: gpt-6.3-astra
    effort: high
```

**Sem os campos, vale o de hoje:** o modelo e o esforço da mente. A prancheta mostra os dois perfis e troca cada um.

**Os perfis propostos.** A coluna de executar é a hipótese que a prova da §8 confirma ou troca:

| Dev | Mente (a conversa e a reunião) | Planejar (o desenho, o plano, o conserto) | Executar (cada pedido) |
|---|---|---|---|
| Tiago | Opus 5.5, medium | Claude Code, **Fable 5.2 high** | Claude Code, **Opus 5.5 medium ou high** (a prova decide) |
| o dev da OpenAI | GPT-6.3 Astra, medium, pela OpenRouter | Codex, **GPT-6.3 Astra high** | Codex, **GPT-6.2 Sol xhigh** |
| Lívia | Gemini 4 Neon, medium, pela OpenRouter | Antigravity, **Neon xhigh** | Antigravity, **Helium xhigh** |
| o dev chinês | DeepSeek V4.1 Flash, pela API da DeepSeek | Claude Code, **DeepSeek Flash max** | Claude Code, **DeepSeek Flash, high ou max** (a prova decide) |

**O gerente, o revisor e o FOS não mudam de modelo:**
- o gerente fica com o Sonnet low na rotina e o Fable high na decisão;
- o revisor é escolhido pela família: para o dev chinês, vai o Astra primeiro;
- o FOS fica com o Sonnet medium e o Haiku.

## 3. O desenho

**Onde entra:** entre os limites (o teto) e o plano, o kernel abre **um pedido de desenho para cada dev da reunião.** A função nova é `desenhar`, e o tamanho é P.

**Como funciona:**
1. **As mãos leem o repositório no perfil de planejar e não mudam nada.** A sessão roda no computador do dev, como sempre; qualquer mudança no código é jogada fora.
2. **A entrega é um texto,** de até 3.000 caracteres:
   - o que o dev faria na parte que conhece;
   - os arquivos que tocaria;
   - os riscos que vê;
   - o que deixaria de fora.
3. **O texto vai a três lugares:**
   - ao ramo do projeto, em `docs/projetos/<projeto>/desenhos/<dev>.md`;
   - à Revisão do FOS, como documento do projeto;
   - à aba "Reuniões" da janela do projeto.
4. **O pedido do plano espera todos os desenhos,** ou o teto de uma hora de expediente. Nada espera um modelo para sempre: sem um desenho, o plano sai com os que chegaram e diz quem faltou.
5. **O dev da OpenAI faz o plano sozinho** com os desenhos na descrição do pedido, no perfil de planejar. O plano já diz quem pega cada pedido pela função; com o dev chinês, os pedidos P vão para ele.

**O texto das funções e da reunião muda** (`funcoes.yaml`, `reuniao.yaml`). A fita da prova da abertura é gravada de novo, por cerca de US$ 0,50.

## 4. O conserto que sobe de perfil

Um pedido que voltou sozinho duas vezes (o `auto_returns_max`) hoje espera o gerente. Com a equipagem:
- **a terceira vez, o dev o pega no perfil de planejar.** Só se esta falhar ele espera o gerente;
- **o fato da sessão diz o perfil**, e o `make medida` conta quantos pedidos subiram e quanto custou cada perfil.

## 5. As portas

**A DeepSeek, nas duas portas:**
- **Na porta de modelo,** a DeepSeek fala o formato da Anthropic. É uma rota nova (`deepseek:`) no adaptador da Anthropic, apontada para `api.deepseek.com/anthropic`.
- **Na porta das mãos,** o Claude Code recebe a mesma rota, e a porta repassa à DeepSeek com a chave de verdade. A alfândega e a medida continuam.

**O que é seu:** criar a conta e a chave da DeepSeek (`DEEPSEEK_API_KEY` no `.env`). A decisão 4 diz se é a API dela ou um hospedeiro nos EUA.

**O preço fora do pico.** O medidor ganha preços por faixa de horário: a DeepSeek cobra metade fora do pico, e o nosso expediente inteiro cai fora dele. *(A documentação de 21/dez: o pico é das 01 às 04 e das 06 às 10 UTC, de segunda a sexta, sem os feriados chineses; o modelo é o `deepseek-flash`, a V4.1 Flash 1214; o endereço é `https://api.deepseek.com/anthropic`, com a chave no `x-api-key`. Fontes: https://api-docs.deepseek.com/quick_start/pricing, https://api-docs.deepseek.com/guides/anthropic_api e a página da integração com o Claude Code.)*

**A reserva:** se o Claude Code não funcionar bem com a DeepSeek (o Claude Code só garante a Anthropic), o reserva é o OpenCode, aberto e multimodelo. Entra como um quarto sistema de mãos, e com isso como uma troca de classe A.

**O cache da OpenRouter:** o medidor passa a gravar o `cache_discount` de cada resposta. *(21/dez: o campo só vem na consulta `GET /api/v1/generation`, segundo https://openrouter.ai/docs/api-reference/get-a-generation; a resposta traz os tokens do cache e o custo cobrado, em https://openrouter.ai/docs/use-cases/usage-accounting.)* Com uma semana de números, decidimos se as mentes do dev da OpenAI e da Lívia vão a uma porta direta. A troca não entra neste marco.

## 6. A janela das versões

Pela regra da ADR-0094, os modelos são classe D: a data de aposentadoria, a fita e a conformidade de cada um.

**Entram no catálogo:** o GPT-6.3 Astra, o GPT-6.2 Sol, o Gemini Helium e o DeepSeek V4.1 Flash, com os preços na tabela e as datas em `dependencias-externas.md`.

**Os harnesses, se for preciso:** se o Codex 0.174 ou o `agy` 1.5.14 não aceitarem os modelos novos, a versão deles sobe, como classe A. Isso pede o `make check`, o ensaio grátis das mãos, a conformidade paga e a imagem nova do computador.

## 7. O lote da noite

**Na porta de modelo,** pela Anthropic:
- o `submit_batch` e o `collect_batch`;
- o medidor conta o lote pela metade do preço.

**A reflexão:**
- ao fim do expediente, cada mente manda a reflexão do dia no lote, e de manhã a revisão já está pronta;
- se o lote não voltou a tempo, a revisão roda na hora, como hoje.

**Os resumos do FOS:** o documento que entra fica com "resumo à noite", e o resumo chega no lote. A busca por palavras funciona desde a entrada.

## 8. A prova dos perfis (paga, até US$ 30)

**Os pedidos:** quatro pedidos de verdade do nosso repositório, os mesmos para cada configuração:
- um robô;
- uma mudança na tela;
- um conserto num serviço;
- um texto.

Os três primeiros vêm da comparação das mãos (`make maos`).

**As configurações:**

| Harness | Modelo | Esforços |
|---|---|---|
| Claude Code | Opus 5.5 | medium e high |
| Claude Code | Fable 5.2 | medium e high |
| Claude Code | DeepSeek Flash | high e max |
| Codex | GPT-6.3 Astra | medium e high |
| Codex | GPT-6.2 Sol | xhigh |
| Antigravity | Neon | high e xhigh |
| Antigravity | Helium | xhigh |

**A nota:**
- os testes do pedido passam;
- o revisor não acha nada grave;
- o tamanho da mudança.

**A medida:** o custo, o tempo e as voltas de cada configuração.

**O resultado** vai para `docs/arena/m38-os-perfis.md`: a tabela da Artificial Analysis, refeita nas nossas tarefas. As fichas usam o que ela mostrar, e o teto do exame é revisto com ela.

## 9. O mundo 06

**O que ele tem:**
- os quatro devs, o gerente e o vigia;
- o mapa `fos`, com quatro das seis mesas com dono;
- os tetos de dia e de total que um projeto pede: US$ 30 por dia e US$ 150 no total, revistos depois da prova.

**O que entra junto:**
- os dois nomes novos no `nats.conf` do escritório vivo;
- as portas das mãos dos dois em `local.yaml`;
- a ficha, o assento e a mente de cada um.

**A subida do mundo 06 no escritório vivo vem com o seu ok,** no push do fim do marco.

## 10. Riscos

| Risco | O que fazemos |
|---|---|
| **Quatro computadores de dev num Mac de 8 GB.** O M38 velho já temia três com a homologação | medimos na prova. Se não couber, o dev chinês só sobe o computador quando pega um pedido, e o limite de memória de cada contêiner baixa |
| **O Claude Code com a DeepSeek** não é o caminho oficial | o OpenCode é a reserva (§5) |
| **O código do projeto vai à DeepSeek** | decidido por você; a decisão 4 escolhe o servidor |
| **O desenho atrasa o plano** | o teto de uma hora de expediente (§3) |
| **O Helium ou o Sol não aguentam os nossos pedidos** | a prova mostra antes; a execução volta ao topo do laboratório |
| **A arte demora** | as folhas guardadas seguram o lugar |

## 11. O custo

| Parte | Teto |
|---|---|
| O código, os testes e o ensaio grátis das mãos | zero |
| A prova dos perfis | US$ 30 |
| As fitas que mudam (a abertura) | US$ 2 |
| A conformidade dos modelos e dos harnesses novos | US$ 3 |
| **O marco** | **US$ 35** |

## 12. A ordem

**Parte 1: os perfis** (sem custo) — *feita em 21/dez: o perfil no pedido, na prancheta, na devolução e na sessão; a terceira volta no perfil de planejar; as sessões por perfil no `make medida`.*
1. O contrato da ficha: o esforço e o perfil de planejar das mãos.
2. A sessão das mãos com o perfil certo, a prancheta e o conserto que sobe.

**Parte 2: o desenho** (sem custo; a fita da abertura, com o seu ok)
3. A função `desenhar`, o pedido de desenho e a entrega em texto. *Feito em 21/dez.*
4. O plano que espera os desenhos e sai do dev da OpenAI. *Feito em 21/dez: a espera, e no mundo 06 só o Rafael tem a função de planejar.*
5. A janela do projeto com os desenhos. *Feito em 21/dez.*

**Parte 3: as portas e o lote** (sem custo, menos a conformidade)
6. A rota da DeepSeek nas duas portas e o preço por horário. *Feito em 21/dez; a conformidade passou à noite, com a chave nova, por US$ 0,006 (`docs/arena/conformidade-2026-12-21-equipagem.md`).*
7. ~~O `cache_discount` no medidor.~~ *Trocado em 22/dez, com o ok do usuário (a emenda de 22/dez da ADR-0110, decisões 16 e 17):* **a rota direta da OpenAI e do Google na porta de modelo.** O provedor direto ganha a língua de cada laboratório; as mentes do Rafael e da Lívia e o revisor do mundo 06 vão direto, com as chaves que as mãos já usam, e os créditos de lá; a conformidade curta das mentes e do revisor, em centavos. O `cache_discount` deixa de importar no mundo 06.
8. O lote da Anthropic, a reflexão da noite e os resumos do FOS. *Adiado em 22/dez, com o ok do usuário ("se ainda fizer sentido"): nos mundos 04 a 06, de 13 a 21/dez, a reflexão custou US$ 1,18 em 21 chamadas, e no mundo 06 só a mente do Tiago passa pela Anthropic (a do Rafael e a da Lívia vão pela OpenRouter, e a da Mei pela DeepSeek). O lote pouparia uns US$ 1,50 por mês, e o acervo do FOS ainda não tem documento para resumir. Foi para o `futuro.md`, com a conta.*
9. A janela das versões: os modelos novos no catálogo e, se for preciso, os harnesses. *Os modelos no catálogo, com os preços de 21/dez (developers.openai.com/api/docs/pricing, aistudio.google.com/docs/pricing). A conformidade de 21/dez passou com os harnesses de sempre: o Codex 0.174 com o Sol e o Astra 6.3, o Claude Code com a DeepSeek e as duas mentes novas, por US$ 0,44 no total. O Codex 0.174 não conhecia o Astra 6.3: pela emenda de 21/dez da ADR-0094, entraram no mesmo dia o Codex 0.179 e o Claude Code 2.1.354, e o Opus 5.6 e o Sonnet 5.6 no catálogo, com a conformidade de US$ 0,53.*

**Parte 4: o elenco** (sem custo; a arte é sua)
10. O pedido de arte para o Claude Design. *Escrito em 21/dez: `docs/design/briefing-elenco-novo.md`.*
11. As duas fichas, o mundo 06 e as folhas guardadas no lugar da arte. *As fichas e o mundo 06 feitos em 21/dez, com o mundo que escolhe a equipe (a emenda da ADR-0110); a arte chegou no mesmo dia e entra no lugar das folhas guardadas.*

**Parte 5: a prova** (paga, com o seu ok)
12. A prova dos perfis e o relatório. *Feita em 22 e 23/dez: 56 sessões, US$ 11,48 (mais US$ 1,49 descartados); o relatório em `docs/arena/m38-os-perfis.md`. A primeira rodada do conserto estava num caminho protegido e rodou de novo; o revisor deu cinco graves falsos no texto.*
13. As fichas ajustadas pela prova. *Feitas em 23/dez: o Tiago executa com o Opus 5.6 medium, e a Lívia com o Neon high (o Helium não existe no Antigravity fixado); o Rafael e a Mei ficam como estavam.*

**Parte 6: o fechamento**
14. O `make check`, os testes da tela, o push com o seu ok e o mundo 06 no escritório vivo. *Feito em 22 e 23/dez: o mundo 06 subiu no escritório vivo em 22/dez, e o push de 23/dez, com o `make check` e os 27 testes da tela no Linux, trocou o vivo às 00:59.*

**Depois do marco:** o ensaio da tela da ficha (agora no começo do M39), e então o exame.

## 13. O calendário

| Quando | O quê |
|---|---|
| 21 a 24/dez | as partes 1 a 4 |
| 23 ou 24/dez | a prova, se a chave da DeepSeek já existir |
| 25/dez | feriado no escritório |
| 26 e 27/dez | o aviso da chave da Anthropic |
| 28 a 31/dez | a sua viagem |
| a partir de 4/jan | o fechamento, o mundo 06 e o ensaio |
| depois | o exame, quando o ensaio fechar |

## 14. As decisões

1. **Os nomes.**
   - *Recomendo:* **Mei** para a dev chinesa (a DeepSeek) e **Rafael** para o dev da OpenAI. O escritório fica com duas mulheres e dois homens.
   - *As alternativas:* para a chinesa, Lin ou Xiu; para um chinês, Hao ou Wei. Para o da OpenAI, Daniel, ou um nome americano como o laboratório, Ethan.
2. **O Kenji sai sem passar a memória.**
   - *Recomendo:* a memória é dele. O dev novo começa com as regras da casa e o Registro do FOS.
   - *A alternativa:* copiar a memória do Kenji para o dev novo. Ele "lembraria" do que não fez.
3. **O demo e os testes continuam com o elenco de hoje** até o exame fechar.
   - *Recomendo:* trocar o elenco do demo pede gravar fitas de novo e mexer nos testes da tela. O mundo 06 é onde o elenco novo trabalha.
   - *A alternativa:* trocar tudo agora.
4. **A DeepSeek pela API dela, na China.**
   - *Recomendo:* o desconto fora do pico cobre o nosso expediente.
   - *A alternativa:* um hospedeiro nos EUA (Fireworks ou Together, pela OpenRouter). Custa o dobro, sem o desconto, e continua barato.
5. **O desenho com teto de uma hora de expediente e até 3.000 caracteres por dev.**
   - *Recomendo.*
6. **O exame e o fechamento passam a ser o M39,** e a ADR-0101 ganha uma emenda.
   - *Recomendo.*

## 15. Como ficou (23/dez, o fechamento)

**O M38 está feito, menos o lote da noite.** O "pronto quando" do começo:
- **a ficha diz o perfil de planejar e o de executar** de cada dev, e a sessão das mãos usa o esforço do perfil, e não o da mente (a parte 1);
- **num projeto, os devs desenham antes do plano,** e o plano espera os desenhos; no mundo 06, só o Rafael tem a função de planejar (a parte 2);
- **o pedido devolvido duas vezes volta no perfil de planejar** (a parte 1);
- **a Mei programa com a DeepSeek pelo Claude Code,** no computador dela: a conformidade de 21/dez e as oito sessões da DeepSeek na prova;
- **o lote da noite não entrou:** o usuário o adiou em 22/dez, porque pouparia uns US$ 1,50 por mês (o item 8 e o `futuro.md`);
- **a prova dos perfis** está em `docs/arena/m38-os-perfis.md`, e as fichas usam o que ela mostrou: o Tiago executa com o Opus 5.6 medium, e a Lívia com o Neon high;
- **o mundo 06 roda no escritório vivo com os quatro devs** desde 22/dez. Desde 23/dez, as mentes do Rafael e da Lívia e o revisor vão direto à OpenAI e ao Google.

**O que mudou no caminho:**
- a emenda de 21/dez da ADR-0110: o mundo escolhe o elenco, as funções e as mesas;
- a emenda de 22/dez: a OpenAI e o Google direto na porta de modelo, no lugar do `cache_discount`, e o lote para depois;
- a emenda de 21/dez da ADR-0094: as mãos trocam com o ok do usuário, sem a espera de 7 dias. Por ela entraram o Codex 0.179, o Claude Code 2.1.354 e os modelos 5.6.

**Os tetos ficam:** a sessão mais cara da prova custou US$ 0,55 por pedido (o Neon xhigh, que não é o perfil de ninguém). Assim, o teto de US$ 5 por pedido, o de US$ 30 por dia e o de US$ 150 no total do mundo 06 sobram. O teto do exame é revisto com a conta do ensaio, como diz o plano do M39.

**O que a prova deixou para depois** (`futuro.md`):
- o Helium ou o Hydrogen para a Lívia;
- o revisor que confere o número na fonte.

**O custo:** US$ 14,20 de API, para o teto de US$ 35:
- a prova: US$ 11,48, mais US$ 1,49 de sessões descartadas;
- as quatro conformidades: US$ 1,18 (a DeepSeek, a equipagem, a troca das mãos e a rota direta);
- a fita da manhã do escritório: US$ 0,05.

O Claude Code ficou 231 minutos ativo, em 47 turnos (`make sessoes`).

O resto está no "Como ficou" da ADR-0110.
