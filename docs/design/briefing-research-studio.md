# Pedido de tela: o Camps Research Studio (rascunho de um cartucho futuro)

Pedido do usuário em 06/12. É o rascunho de um cartucho futuro: nada daqui vale para a v0.4.

O desenho está na página 17 do canvas, com 17 quadros. Os prints estão em [research-studio/](research-studio/). A arte nova, dividida com o CampsCast, está em [cartuchos-novos/](cartuchos-novos/).

## O pedido do usuário

- **O que é:** um escritório de pesquisa com um grupo de agentes. Eles fazem pesquisa de mercado, comparação de concorrentes, avaliação de produtos, relatórios de investimento e afins.
- **O pedido:** nada de quadro kanban. É uma lista com o catálogo dos produtos disponíveis; quem pede escolhe um produto e passa os parâmetros.
  - Exemplo: "um relatório detalhado de todos os escritórios de contabilidade no Brasil".
  - Esse pedido ativa o produto "relatório de mercado com todos os CNPJs do Brasil, filtrado pelo CNAE".
- **O mapa:** feito com o editor de mapas da página 14, com os componentes que já existem. A arte nova entra na biblioteca.
- **A recepção:** nova no mapa. Mostra o logo, o nome e a versão, para saber em que escritório você está.
- **As variações:** três, e cada uma muda o conceito inteiro: o mapa, a recepção e o jeito de pedir.

## As três variações

| | A · A biblioteca de relatórios | B · O balcão de atendimento | C · A mesa de operações |
|---|---|---|---|
| **Mapa** | 30 × 20 | 39 × 24 | 46 × 28 |
| **Pedir** | o catálogo e o formulário | a conversa com o atendente vira uma ordem de serviço | o assistente em quatro passos e a fila por célula |
| **Recepção** | o painel de madeira e quatro vitrines, uma por família de produto | dois guichês, o letreiro da senha e as cadeiras de espera | o painel grafite e dois totens |
| **Salas** | o salão dos analistas, a biblioteca, os arquivos, a copa | a sala de dados, a investigação, dois salões, a reunião de entrega, os arquivos, a copa | quatro células (uma por família), a central de operações, o FOS 9000, a biblioteca, a sala técnica, o auditório, a copa, a reunião |
| **A favor** | o mais simples e o mais barato; as vitrines mostram no mapa o que o escritório vende | pede qualquer coisa; a conversa pega o que o formulário não pega; a reunião de entrega é boa de assistir | aguenta volume; o assistente não deixa faltar parâmetro; o FOS 9000 entra de verdade |
| **Contra** | o que não está no catálogo precisa de outra porta | cada atendimento é uma conversa com o modelo; mais lento para quem já sabe o que quer | o mais caro; muita tela para quem pede pouco; quatro células pedem pelo menos oito analistas |

**A recomendação é a A**, com duas peças das outras.
- Do B, o atendente fica como a porta para o que não está no catálogo ("não achou? fale com a Mei").
- Do C, a estimativa de tempo e custo antes de encomendar.
- O C vale quando o volume crescer.

## A recepção

- **Onde fica:** logo acima da porta. Na ordem, de cima para baixo:
  - o painel solto, com o logo, o nome e a placa da versão;
  - quem atende, atrás do balcão;
  - o balcão;
  - quem chega, na frente dele.
- **A placa:** traz a versão do cartucho (v0.1) e a do Campsverso.
  - No jogo, a tela escreve a placa, como faz com a placa da versão de hoje.
  - Os números dos quadros são de exemplo.
- **No alto da tela:** o logo, o nome e a versão também aparecem ao lado do "Campsverso".
- **O letreiro:** a peça para pendurar na parede do fundo, com as letras de metal ou a caixa acesa. Serve para quando a recepção encosta no fundo.

## A tela do jogador

- **O painel especializado:** o quadro dos pedidos sai e entra o painel do escritório:
  - na A, o catálogo, com as encomendas e as entregues;
  - na B, o atendimento, com as ordens e as entregues;
  - na C, a mesa de operações, com as entregues e a capacidade.
- **O pedido:** é um produto com parâmetros, não um cartão em branco. Cada produto declara:
  - o que pede (um schema);
  - quanto custa;
  - quem faz.
- **A entrega:** é um arquivo, a planilha e o PDF. Na tela, só "Abrir", como no FOS 9000: baixa e abre no navegador ou no aplicativo.
- **O humano:** entra como o cliente, pela porta, e vai até a recepção. O botão da barra de baixo vira "Soltar o cliente".

## O catálogo

Cada produto é um dado do cartucho (`produtos.yaml`). Ele traz o schema dos parâmetros, o modelo do entregável, a estimativa e a linha de quem faz. Os tempos e os custos são estimativas de exemplo.

| Produto | Família | Parâmetros | Entrega |
|---|---|---|---|
| Mercado por CNAE | mercado | CNAE, UF e município, porte, situação, aberto desde, as colunas, a profundidade | XLSX + PDF de 4 páginas |
| Tamanho de mercado | mercado | o setor, a região, o ano, o método | PDF com as contas e as fontes |
| Comparação de concorrentes | concorrência | de 2 a 6 empresas, os critérios e os pesos | PDF com a tabela e a análise |
| Monitor de concorrente | concorrência | a empresa, o que olhar, a frequência | um PDF curto por semana |
| Avaliação de produto | produto | o produto, os critérios, de onde tirar as avaliações | PDF com a nota e os trechos |
| Pesquisa de preços | produto | o item, as lojas, a região do frete | XLSX com o preço e a data |
| Relatório de investimento | investimento | a empresa listada, o horizonte, os indicadores | PDF: números, riscos e tese; não é recomendação |
| Panorama de setor | investimento | o setor, a região, o período | PDF com os players e as notícias |

- **Mercado por CNAE:** parte dos dados abertos do CNPJ (Receita Federal). A contagem sai na prévia, antes de cobrar.
  - Contabilidade é o CNAE 6920-6/01; consultoria e auditoria contábil e tributária, o 6920-6/02.
- **Fica de fora:** os sócios e qualquer dado de pessoa física.
- **Toda afirmação tem fonte:** o conferente devolve o relatório se um número não tiver de onde veio.

## O elenco

| Quem | Tipo | Papel |
|---|---|---|
| Mei | LLM | a recepção: recebe, entrega e atende o que não está no catálogo (A e C) |
| Rafa e Nina | LLM | os atendentes dos guichês (B) |
| Kenji, Lívia, Tiago, Dandara | LLM | os analistas de mercado, de concorrência, de produto e de investimento |
| o coletor | robô | baixa as fontes |
| o conferente | robô | confere as contas e as fontes |
| o diagramador | robô | monta o PDF e a planilha |
| você | humano | o cliente |

Os robôs usam as folhas de robô de hoje (o briefing, o revisor e o publicador), com os papéis novos.

## Os mapas e os blocos novos

Os seis mapas dos dois cartuchos estão em `09e-cartuchos-mapas.js` (`MAPAS_CARTUCHOS`). Nenhum tem o quadro dos pedidos na parede.

**Os blocos novos do editor:**
- `recepcao` { marca, estilo, layout: painel, vitrine, senha ou totem };
- `dados` { alerta }, `investigacao` e `celula` { familia, n };
- `pendura` { f, q, L }: pendura qualquer peça de parede.

**As folhas novas:** 15, em `09d-cartuchos.js`. As desta página:

| Folha | O quê |
|---|---|
| `painel_logo` (160 × 96) | o painel da recepção: 2 marcas × 3 estilos (madeira, grafite, creme) |
| `letreiro` (160 × 64, parede) | as letras de metal ou a caixa acesa (emissiva) |
| `balcao_recepcao` (96 × 64) | o balcão de frente, com o logo: 2 marcas × 2 acabamentos |
| `vitrine` (32 × 64) | as quatro famílias de produto |
| `totem` (32 × 64) | a tela de pé; emissiva |
| `painel_senha` (64 × 64) | o letreiro de LED da senha |
| `parede_dados` (128 × 64, parede) | os oito monitores, normal e em alerta |
| `quadro_cortica` (96 × 64, parede) | o quadro de investigação |
| `placa_celula` (32 × 64) | a bandeira de cada família |

**A conferência da arte:** as 96 folhas de antes continuam iguais, pixel a pixel.

## Os quadros

| Print | O quê |
|---|---|
| `00` a `03` | as três variações, a recepção, a arte nova, o catálogo e o elenco |
| `10` a `13` | A: o mapa, o catálogo, encomendar o Mercado por CNAE, a entrega |
| `20` a `23` | B: o mapa, o atendimento, a ordem de serviço, a reunião de entrega |
| `30` a `33` | C: o mapa, a mesa de operações, a nova encomenda em passos, a operação do dia |
| `40` | o que ficou em aberto |

## Perguntas em aberto (para as ADRs)

1. **O catálogo:** os oito produtos bastam? Quem cria um produto novo?
2. **O schema:** o pedido do escritório ganha os campos opcionais `produto` e `parametros`, sem quebrar a v1?
3. **Fora do catálogo:** recusa, encaixa num produto parecido ou vira um pedido livre com teto baixo?
4. **A prévia antes de cobrar:** vale para todo produto?
5. **As fontes:** quais entram, e como o coletor respeita o robots.txt e os termos de uso.
6. **Os dados de empresa:** telefone e e-mail públicos entram?
7. **Investimento:** o aviso basta, ou o produto fica só com empresas listadas e dados públicos?
8. **A entrega:** o arquivo, a reunião ou os dois? A pasta vai para a vitrine ou para o acervo do FOS 9000?
9. **Os tetos:** por encomenda e do mês, e quem paga quando o conferente devolve.
10. **O cliente:** é o mesmo papel do gerente, ou um papel novo?
11. **A versão:** de onde vem a versão do cartucho?
12. **O gênero:** `office_research` estende o gênero `office`, ou nasce um gênero `studio` para pesquisa e podcast?
