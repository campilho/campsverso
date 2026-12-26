# ADR-0117 — Os conectores: o escritório com uma conta só, o catálogo vivo e o radar

**Status:** aceita, com a emenda de 26/dez (as decisões 16 a 18, que mudam a 13 e a 14 e completam a 12) · **Data:** 2026-12-26 · **Marco:** v0.6 (nenhum código muda com esta ADR)
**Altera:** ADR-0058 (a decisão 1, os CLIs como porta), ADR-0089 (a consequência de que a chave nunca entra num processo que o modelo controla), ADR-0095 e ADR-0096 (a alfândega e a porteira, no modo conta), ADR-0083 (o revisor de outra família, com uma conta só) e ADR-0114 (o que abre a v0.6)
**Complementa:** `docs/planos/v0.6-os-conectores.md`; `docs/planos/v0.6-o-radar-do-gerente.md` (o rascunho do radar); ADR-0094 (as trocas controladas); ADR-0110 (os perfis das mãos); ADR-0116 (o instalador que é um agente)

## Contexto

O escritório de hoje pede uma chave de API por laboratório, e o mundo 06 usa quatro. Quem baixa o projeto, em geral, paga uma assinatura só, e ela não dá crédito de API.

As mãos dos devs já são os programas oficiais: o Claude Code, o Codex e o Antigravity. Falta poder pagá-los com a conta da pessoa. O gerente, a conversa, a reflexão e o revisor nem passam por eles: são chamadas simples, só por chave.

Em 18/out, a ADR-0058 recusou os programas de linha de comando porque os termos reservavam o login ao uso comum da pessoa. O que os três laboratórios publicam mudou, e foi relido em 26/dez; o resumo e os links estão no plano, §3 e §10. No mesmo dia, com um login Plus, o Codex informou os modelos da conta e a cota sem gastar modelo.

O usuário aprovou as quinze decisões do plano em 26/dez, todas como recomendadas.

## Decisão

### A conta e a ordem

1. **A conta da pessoa passa a ser um jeito de pagar, ao lado da chave,** em todos os papéis: o dev, o gerente, a conversa, a reflexão, a reunião e o revisor. A chave continua como opção.
2. **A ordem é OpenAI, Anthropic, Google e DeepSeek;** depois, o que o radar indicar. Na OpenAI, o plano mínimo é o Plus, até o Go ser testado.
3. **O escritório inteiro funciona com uma conta só.** É o critério de aceite de cada laboratório, antes de passar ao seguinte.

### O conector, o catálogo e os papéis

4. **Um arquivo por conector,** com o schema em `contracts/data/`: o programa, a versão, os jeitos de pagar, os endereços que ele alcança, os papéis e o que ele sabe informar. Ele substitui os seis lugares de hoje. O código que fala com o programa continua no adaptador.
5. **O catálogo da conta é um fato do mundo,** e a tela só oferece o que está nele. O kernel confere o pedido contra o último catálogo publicado e nunca pergunta ao programa. *Por quê:* perguntar daria um resultado diferente a cada replay.
6. **A ficha diz o papel:** forte, médio, leve ou revisor. O catálogo da conta diz o modelo. O modelo exato ainda pode ser posto por cima.

### Os limites

7. **O escritório para de abrir sessões quando a semana chega a 70% da cota,** e a porcentagem se ajusta na tela. *Por quê:* a conta é da pessoa, e sobra cota para ela.
8. **Uma sessão por vez em cada conta,** e um elenco pequeno, de um gerente e dois devs, no mundo de uma conta só. Vale até medirmos quanto um pedido gasta de um plano de entrada.
9. **O revisor, numa conta só, é outro modelo do mesmo laboratório,** sem ver a conversa do dev. A tela avisa que ele não é de outra família. Com duas contas ou mais, vale a regra da ADR-0083.

### O login

10. **A pessoa entra com a conta dela dentro do computador do dev,** com um comando nosso que só abre o terminal. A senha nunca passa pelo código, pelo modelo nem pelo repositório. O token fica no volume daquele computador, onde o modelo trabalha, e por isso vêm junto cinco proteções:
    - a rede do contêiner só alcança os endereços daquele laboratório;
    - o gancho das ferramentas recusa a pasta da credencial;
    - a entrega é comparada com o token antes de sair, sem mostrá-lo;
    - cada computador tem o login dele, nunca copiado de outro;
    - um teste planta uma credencial falsa e pede ao dev que a leve para fora por cada saída.

    **Se o teste falhar em alguma saída, aquele conector fica só com a chave.**
11. **O gerente é o primeiro a usar a conta,** só com leitura do repositório, porque ele não programa.

### O radar e as trocas

12. **As trocas têm quatro níveis:** avisar, provar, trocar com o ok e trocar sozinho. Começamos no segundo e chegamos ao terceiro com a primeira troca provada. O quarto pede outra decisão. A ADR-0094 continua: nenhuma troca de passagem, com a prova da classe e o ok do usuário.
13. **O placar público é o nosso:** os três melhores por tipo de tarefa, medidos pela prova dos perfis nos nossos pedidos. O ranking do Artificial Analysis fica fora do repositório, porque os termos do site proíbem a leitura por programa e a republicação. O usuário escreve a eles pedindo autorização. *Mudou na emenda, decisão 16.*
14. **Perguntamos aos laboratórios antes de divulgar:** à OpenAI, o acesso à prévia para projetos abertos; à Anthropic, a leitura dela sobre um projeto aberto e local. Quem escreve é o usuário. *Mudou na emenda, decisão 17.*

### O lugar na v0.6

15. **As etapas 1 a 4 do plano abrem a v0.6,** junto com o instalador que é um agente (ADR-0116): o conector e o catálogo com o Codex; o escritório só com a OpenAI; o escritório só com a Anthropic; e a instalação com uma conta. O Camps Research Studio vem depois. A página dele, já aprovada, e o gabarito continuam guardados.

### A emenda de 26/dez: sem pedir licença, dentro do que está escrito

No mesmo dia, o usuário reviu as decisões 13 e 14: é improvável que os laboratórios respondam, e o ranking de fora não precisa ser divulgado, só lido. As páginas foram lidas de novo.

16. **Não pedimos autorização ao Artificial Analysis** (muda a 13). Os números dele servem só para decidir e não saem em nada público. O programa usa a API ou o servidor MCP oficial, com a conta do usuário, e nunca lê o site, porque os termos proíbem isso mesmo sem publicar. O que a conta gratuita não mostrar, o usuário lê na página e anota.
17. **Não escrevemos aos laboratórios** (muda a 14). Seguimos o que as páginas deles dizem:
    - **Anthropic:** permite que cada pessoa entre com a assinatura dela no Claude Code oficial, sem modificação, e que o `claude -p` e o Agent SDK gastem a cota do plano. Proíbe que um projeto ofereça o login do claude.ai, guarde ou intermedeie o token, ou pague o uso de outra pessoa. O nosso desenho fica do lado permitido, e nenhum conector pode sair dele. Ela supõe um uso individual comum e pode fazer valer as regras sem aviso, e por isso a chave continua pronta como opção.
    - **OpenAI:** o uso do plano ChatGPT por um projeto aberto e local não pede licença. O primeiro login de cada pessoa registra o aplicativo. O formulário de interesse é para produto pago ou hospedado.
18. **O radar é do gerente** (completa a 12). Uma vez por semana, ele lê o que mudou, compara com o controle dele e propõe no máximo um projeto. A nota do ranking não decide sozinha: contam quantas pessoas usam, a complexidade, se dá para testar e a relevância para o projeto. Os pesos e o texto estão em rascunho.

## Alternativas

- **Ficar só com a chave.** É o mais seguro, porque a chave nunca chega ao processo do modelo. Mas pede uma segunda conta a quem já paga uma assinatura, e o escritório continua sendo para poucos.
- **Um token guardado por nós e posto pela nossa porta,** como fazemos com a chave. Manteria a medida e a alfândega. Nos termos da Anthropic e do Google, porém, o projeto não pode guardar nem intermediar o login da pessoa.
- **Os quatro laboratórios de uma vez.** Quatro conectores pela metade não dão um escritório inteiro a ninguém.
- **Copiar o ranking de fora como dado do Campsverso.** Era a ideia de partida do usuário; os termos não deixam.

## Consequências

- **No modo conta, a nossa porta deixa de ler a conversa com o laboratório.** A porteira vira um túnel com uma lista de endereços. Perdemos ali a alfândega, a fita da sessão e a medida feita por nós; o uso passa a vir do que o programa informa.
- **A rede fechada fica mais fraca no modo conta.** A pesquisa na web feita pelo próprio laboratório não passa pela rede do contêiner. Sem a alfândega, o que a impede é a configuração do programa, e isso entra no ensaio de cada conector.
- **No modo chave, nada muda:** a chave continua fora do processo do modelo, e a porta continua medindo.
- **A guarda de orçamento ganha uma segunda unidade.** Dólares na chave, porcentagem da cota na conta. Num conector que não informa a cota, vale um limite de sessões por dia, e a tela diz "não informado".
- **Contratos novos:** o arquivo do conector, o catálogo e a cota. Cada um nasce no plano da etapa que o usa.
- **O que vem antes:** o exame, a semana sem reinício e a tag da v0.5. Cada etapa tem o plano dela, e cada passo que gasta cota ou dinheiro pede o ok na hora.

## O que fica em aberto

- Se o Codex no terminal funciona no plano Go, e com que cota.
- Quanto de um plano de entrada um pedido gasta.
- Se o primeiro login pela prévia da OpenAI funciona com o Campsverso, e em quais planos. Só o teste diz.
- Onde o Antigravity guarda o login num contêiner Linux.
- Quais modelos ficam em cada papel. A tabela do plano é um ponto de partida, e o GPT-6 Luna, o Haiku 5.5 e o Hydrogen ainda não passaram pela nossa prova.
