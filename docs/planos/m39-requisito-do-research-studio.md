# O exame da v0.5: o requisito do Camps Research Studio

**Estado:** rascunho de 25/dez/2026, para o proprietário corrigir. Nada foi aberto no quadro. O texto entre as linhas é o que vai na janela "Projeto" (o limite é 6.000 letras).

- **Nome:** `research-studio` · **Título:** O Camps Research Studio · **Teto:** US$ 80, com o ok do proprietário.
- **Quando:** a partir de 11/jan (o adendo de 23/dez da ADR-0109).

---

# O Camps Research Studio

Quero um segundo escritório no Campsverso: um estúdio de pesquisa. O cliente entra pela porta, escolhe um produto num catálogo, preenche o que ele pede e recebe um arquivo. Este é o marco zero: tudo funciona por script, nenhum modelo trabalha, e o arquivo é um exemplo.

O desenho é a variação A de `docs/design/briefing-research-studio.md`: os quadros `10` a `13` e a planta `ra`, de 30 × 20. A arte está em `docs/design/cartuchos-novos/`, e as pessoas, em `docs/design/escritorio-arte/folhas/`. Onde o desenho e este texto discordam, vale este texto.

## O que eu quero

1. **Um cartucho novo,** `office_research`, versão 0.1.0, que estende o `office`. Dois mundos: `office-research-demo`, para eu usar na tela, numa manhã de dia útil; e `office-research-teste`, no modo máximo, com um cliente por script que encomenda os quatro produtos todo dia útil.
2. **A sala** da planta `ra`: a recepção com o painel, o balcão e as quatro vitrines, o salão dos analistas, a biblioteca, os arquivos e a copa. O nome "Camps Research Studio" e a versão do cartucho aparecem na tela.
3. **As pessoas:** a Íris, na recepção; os analistas Caio (mercado), Helena (concorrência), Otto (produto) e Dandara (investimento); e os robôs Coletor, Conferente e Diagramador. Eu sou o cliente (o id é `cliente`): "Assumir o cliente" e "Soltar o cliente".
4. **O painel "Catálogo"** no lugar do quadro dos pedidos, com três abas: "Catálogo", "Encomendas" e "Entregues".
5. **Quatro produtos,** cada um com um botão no catálogo:

| `id` | Nome | O que pede (* obrigatório) |
|---|---|---|
| `mercado_cnae` | Mercado por CNAE | CNAE* (como 6920-6/01), UF* (uma sigla, ou BR), Porte (todos, ME, EPP, demais) |
| `comparacao_concorrentes` | Comparação de concorrentes | Empresas* (de 2 a 6, separadas por vírgula), Critério* (preço, produto, atendimento) |
| `pesquisa_precos` | Pesquisa de preços | Item*, Lojas* (um número de 1 a 30), Região |
| `panorama_setor` | Panorama de setor | Setor*, Período* (12 meses, 3 anos, 5 anos) |

6. **Encomendar.** O botão do produto abre a janela "Encomendar · Mercado por CNAE", com os campos dele, o tempo estimado, quem faz e o botão "Encomendar". O que falta ou está errado é dito ao lado do campo.
7. **O kernel confere de novo.** A encomenda é o pedido que o escritório já tem (`write_ticket`, com `product` e `parameters`; os nomes dos parâmetros são os da tabela, em minúsculas e sem acento). Um produto que não existe e um parâmetro que falta, que sobra ou com valor errado são recusados com o motivo, e não viram encomenda.
8. **O trabalho aparece.** O Coletor busca, o analista da família analisa, o Conferente confere, o Diagramador monta e a Íris entrega. A aba "Encomendas" mostra em que passo cada uma está. Uma encomenda leva até duas horas do mundo e só anda no expediente.
9. **A entrega.** Na aba "Entregues", o botão "Abrir" mostra o arquivo numa janela "Entrega #3 · Mercado por CNAE". O arquivo diz "EXEMPLO" no alto e repete os parâmetros que eu escolhi.
10. **O que não está no catálogo.** Se eu pedir outra coisa à Íris na conversa, ela diz que o estúdio não faz e lista os produtos que faz.
11. **O catálogo é um dado:** `cartridges/office_research/produtos.yaml`, com pelo menos `id` e `nome` em cada produto. Um produto novo aparece na tela, com o formulário dele, e é entregue só com uma entrada a mais ali, sem mexer em código.

## Como deve ser

- Igual às outras janelas da tela: a mesma moldura, o "Fechar", o Esc e o foco de volta. Funciona pelo teclado e num celular de 390 px, sem rolar de lado.
- O que eu escrevo num campo é texto, e nunca vira HTML.
- O expediente, os feriados, o almoço e as luzes são os do escritório.
- A Dandara, a Íris e o cliente usam desenhos que já existem. Ninguém desenha gente nova.
- O mundo de teste roda cinco dias sem problema, entrega toda encomenda, e um dia repetido dá o mesmo resultado.
- As fazendas e o escritório continuam iguais.

## O que fica de fora

- Pesquisa de verdade, internet, PDF, planilha e qualquer modelo dentro do estúdio.
- Os outros quatro produtos do desenho, os filtros por família, o custo, a prévia, "Pedir revisão" e "Repetir todo mês".
- As variações B e C, a reunião de entrega e o FOS 9000.
- Trocar o mundo do escritório vivo. O estúdio abre à parte.

## Como eu vou conferir

- Abro o demo, assumo o cliente, encomendo um produto de cada família, acompanho e abro as entregas.
- Tento encomendar com um campo vazio e com um valor errado.
- Peço à Íris uma coisa que o estúdio não faz.
- Ponho um quinto produto no `produtos.yaml` e o encomendo.
- Abro no celular.
- Rodo os cinco dias do mundo de teste.

---

## O que você decide

1. **Os nomes das pessoas.** No desenho, os analistas são Kenji, Lívia, Tiago e Dandara, e a atendente é a Mei. Quatro deles são nomes dos nossos devs, e um dev leria "o Tiago analisa" num pedido que o Tiago programa. *Recomendo* Íris, Caio, Helena e Otto, e a Dandara fica. O [pedido da tela 6](../design/pedido-tela-6.md) já pede ao Claude Design três ideias para a atendente: se você escolher outro nome, troco aqui e no gabarito.
2. **Os parâmetros de cada produto.** São bem menos que os do desenho: de dois a três campos. *Recomendo:* o exame mede se o catálogo funciona, e não o tamanho do formulário. O contrato só aceita valores simples, sem listas; por isso as empresas vão numa linha, separadas por vírgula.
3. **A entrega numa janela da tela,** e não um arquivo baixado. *Recomendo:* é o que dá para conferir sem abrir outro programa. O arquivo de verdade vem com a pesquisa de verdade.
4. **O teto de US$ 80,** que a ADR-0109 mandou rever depois do ensaio. *Recomendo manter.*

Os nomes entre aspas, os ids e os nomes dos dois mundos são os que o gabarito procura: mudar um deles pede mudar o gabarito junto.
