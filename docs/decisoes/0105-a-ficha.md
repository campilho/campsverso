# ADR-0105 — A ficha: um dado por pessoa, as permissões no kernel e a alçada do gerente (decisões do plano do M34)

**Status:** aceita · **Data:** 2026-12-16 · **Marco:** M34
**Complementa:** `docs/planos/m34-a-ficha.md`; ADR-0072 (os traços do avatar, "a ficha" do kernel); ADR-0073 (especializar onde o gargalo foi medido); ADR-0098 (o gerente de mente); ADR-0101 (o plano macro da v0.5, §5 e §7); ADR-0103 (o detector de trava e os freios); ADR-0104 (os papéis das pessoas)

## Contexto

O M34 é o quarto marco da v0.5 (ADR-0101). Cada pessoa do mundo ganha uma ficha.

O levantamento de 16/dez, no código do `0d19270`, achou o que pesa nas decisões:
- **uma pessoa está em oito lugares:** o elenco do cenário, o `codehost.names` do mundo, a tradução, o `art.json`, o cartão em `.md`, a seção `minds:` de cada mundo, as cotas do `office.yaml` e os limites da sessão fixos no código;
- **dois arquivos se chamam `gerente.md`:** o cartão do Camps, no cenário, e as instruções da sessão do gerente, no gênero;
- **o que cada um pode é conferido pelo avatar, e não por quem o controla:** cada ação do escritório declara o papel (`OfficeAction.role`), e a mente do gerente só não aceita nem arquiva pedidos porque o código dela não tenta. Para o kernel, ela poderia;
- **a alçada não existe como conceito:** a regra "na dúvida, ligue" está em prosa no texto da mente do gerente;
- **as mentes dos cartuchos não podem importar a `cartridge-api`** (o import-linter, ADR-0059), e o gateway não pode importar a mente (princípio 1).

O usuário aprovou o plano em 16/dez, com as nove decisões como recomendadas.

## Decisão

1. **A ficha é um arquivo por pessoa, no cenário** (`cartridges/office_campsverso/fichas/<id>.yaml`), com o schema em `contracts/data/ficha.v1.schema.json`. O schema é a fonte da verdade, como nos eventos. As fichas entram na constituição: o dev não muda a própria ficha nem a de outro.
2. **A mente e as mãos: a ficha dá o padrão, e o mundo pode trocar.** O sandbox, as provas e a arena continuam escolhendo o modelo pelo mundo. A ordem: o mundo, depois a ficha, depois o padrão do código.
3. **As permissões ficam no kernel, por tipo de controlador** (`AvatarTraits.permissions`), para qualquer cartucho. A ação fora da lista sai recusada com `not_permitted`. As ações de corpo (andar, esperar, falar) não entram na lista. O `replay` recebe a união das permissões do avatar. Sem o mapa, tudo é permitido, como hoje.
4. **Os papéis do gênero viram dado** (a tabela `roles:` no `office.yaml`), e o `OfficeAction.role` sai do código. Fica uma regra só, num lugar só.
5. **A alçada, no M34, tem só as duas decisões do critério:** pausar um dev em laço, depois da trava e da reflexão, e convocar um dev dentro da janela. A tabela inteira entra como dado. As decisões do projeto e o gerente de dois andares ficam no M35.
6. **Os papéis na equipe** (`funcoes`: `planejar`, `programar`, `testar`, `tela`): o catálogo e o mecanismo entram agora. Os três devs ficam com `programar` até o M35.
7. **As instruções são publicadas pela mente, como fato, com o hash; as memórias vêm por pergunta e resposta no NATS,** com um contrato em `contracts/live/`. O gateway não importa a mente nem abre o banco de outro serviço.
8. **Quem vê o quê:**
   - a ficha, todos os papéis;
   - as instruções, o proprietário, o operador e o jogador;
   - as memórias, só o proprietário e o operador.
9. **O registro nesta ADR.**

### O leitor da ficha (o passo 1)

O plano punha o leitor em `libs/cartridge-api`. Ali, a mente do cenário não o alcança: o import-linter proíbe às mentes dos cartuchos a `cartridge-api`. **O leitor é o modelo gerado do contrato** (`DataFichaV1`, no pacote de contratos), que todos já podem importar. É a única dependência compartilhada do princípio 1.
- O modelo gerado é tolerante (ignora o campo que não conhece, ADR-0016). A conferência estrita, com o schema, fica nos adaptadores, ao ler o mundo, e num teste de cada ficha. Uma ficha com um campo errado não sobe.
- Os nomes dos campos são em inglês, como os dos contratos.
- O schema mora numa pasta nova, `contracts/data/`: são dados sem envelope, como as mensagens, mas lidos de arquivo e não de um canal. Cada ficha começa com `type: campsverso.data.ficha.v1`.

## Consequências

- **Um tipo novo de contrato,** `contracts/data/`, nos dois validadores e no gerador. Nenhum contrato muda.
- **O elenco do cenário fica com o assento** (o controlador do começo, quem pode assumir, a porta, o telefonista). A ficha tem a pessoa: o nome, o artigo, o papel, o cartão, a mente, as mãos, o plantão e, nas partes seguintes, as permissões, as funções e os limites.
- **O `codehost.names` e os nomes da tradução passam a vir da ficha.** O mundo ainda pode pôr um nome por cima.
- **O `gerente.md` do gênero vira `gerente-sessao.md`.**
- **Os mundos antigos continuam subindo:** um teste confere que o mundo de demonstração produz os mesmos fatos antes e depois da parte 1.
- **O kernel ganha uma recusa nova, `not_permitted`,** e uma conferência por proposta. Ela é uma busca num conjunto pequeno.
- **O que o usuário faz:** ler e corrigir as fichas, que têm os textos dele (o cartão e a alçada).

## Como ficou (16/dez, o fechamento)

- **O "pronto quando" do plano:**
  - **as cinco fichas** (`tiago`, `kenji`, `livia`, `gerente` e `vigia`) são o único lugar da pessoa: o elenco ficou com o assento, e o nome, o cartão, a mente, as mãos, o plantão, as permissões, a alçada, as funções e os limites saem delas. O `codehost.names` saiu do mundo 04;
  - **o kernel recusa o que a ficha não dá, com `not_permitted`,** para qualquer cartucho. O teste de propriedade (`test_nenhuma_sequencia_passa_uma_acao_fora_da_ficha`) confere que nenhuma sequência de propostas faz passar uma ação fora da lista;
  - **um dev não pausa outro** (`test_um_dev_nao_pausa_outro`), e **a mente do gerente não aceita, não devolve, não arquiva e não escreve pedidos** (`test_a_mente_do_gerente_pausa_e_nao_aceita_nem_escreve`);
  - **a mente do gerente pausa um dev em laço,** pelo roteiro do testkit (`laco.py`) e pela fita `gerente-laco`. O modelo pausou dizendo que o caminho novo repetia o que já tinha falhado, e o pedido foi para "Travado" pela pausa antes do máximo de reflexões;
  - **as rotas da ficha** (`/fichas`, `/fichas/<id>`, `/fichas/<id>/instrucoes` e `/fichas/<id>/memorias`) estão no gateway, com a guarda dos papéis em `config/papeis.yaml` (`fichas:`). O convidado vê a ficha sem o cartão e sem a alçada; o jogador vê também as instruções; só o proprietário e o operador veem as memórias.
- **O convocar ficou para o M35,** por decisão do usuário em 16/dez (a decisão 5 previa as duas decisões). Fora do expediente, o gerente sai da sala com os devs, e o kernel recusa a ação de um avatar ausente (`absent`). Ele só estaria na sala numa visita pelo `/abrir`, e aí quem escolhe quem vem é o usuário. Convocar de verdade pede que o gerente aja de fora da sala, o que é trabalho do M35, com o gerente de dois andares. A permissão (`summon` no `llm` da ficha do gerente) já está lá.
- **O gatilho do laço não depende do momento em que a mente olha.** Um pedido em "fazendo" entra quando travou duas vezes ou mais, contando as reflexões feitas e a trava aberta (`stuck_times`). Assim, a mente não perde o laço quando o dev reflete antes de ela olhar. O modelo é chamado uma vez a cada trava nova, com `pausar` ou `deixar_seguir`; a falha do modelo deixa o dev seguir, e o kernel estaciona no máximo de reflexões. Decidida a pausa, a mente vai ao quadro e usa a ação do botão, e o fato sai com `via: tela`.
- **As quatro ferramentas vão em toda chamada do gerente,** com o mesmo texto da mesa, para o começo do pedido ser igual e o cache valer. As três fitas do gerente foram gravadas de novo, com o ok do usuário: 5 chamadas, US$ 0,016. Nas mãos, o modelo fez o mesmo de 6/dez.
- **Os limites e as funções têm o mecanismo e nenhum número novo.** Nenhuma ficha tem `limits` ainda: valem os do `office.yaml` e os do código. `programar` tem o texto vazio, para a sessão dos devs não mudar até o M35.
- **As memórias por pergunta e resposta** puseram `ask` e `answer` na porta do barramento, nos três barramentos. No `nats.conf`, só o gateway publica em `live.mind.memories.*`, e a mente responde com `allow_responses`. Sem resposta em 3 segundos, a rota dá 503.
- **As instruções** saem como `cognition.instructions.published.v1` (as partes e o hash), da mente do dev ao subir e da mente do gerente. O gateway guarda a última de cada um num arquivo próprio, fora da linha do tempo.
- **O replay:** o `make replay` de um dia do mundo 04 não diria nada sobre o M34. Os dias do arquivo foram gravados por versões com as mudanças do M33 no kernel (os assentos), e a diferença viria delas. No lugar dele, o mesmo dia do escritório de teste rodou com o código de antes do M34 (`8142d64`) e com o de depois (`63bb6cf`): os 11.584 fatos são idênticos, menos o hash da foto (`snapshot.created`), que leva o hash do código.
- **Um e2e quebrado desde a parte 1:** o do sandbox com telefone ainda procurava os nomes no mundo. O `check-rapido` não roda os e2e, e o conserto veio no fim (`2af594b`). Daqui para a frente, os e2e do escritório rodam ao fim de cada parte.
- **Fica para depois:** o nome dos avatares na foto da percepção. A mente do gerente lê "tiago levantou a mão", com o id, porque a foto não traz o nome de exibição dos avatares. Vem de antes do M34, e as fitas foram gravadas assim (`futuro.md`).
- **Os números:** 12 commits, 110 arquivos, 6.572 linhas a mais e 292 a menos; no `check-rapido`, 1.601 testes em Python e 270 na tela, mais 118 nos e2e. A API custou US$ 0,016.
