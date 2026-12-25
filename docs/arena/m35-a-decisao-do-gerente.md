# A decisão do gerente num projeto

Gerado por `make gerente-prova` (ADR-0106, decisão 5; a parte 4 do M35) a partir de `tests/fixtures/gerente/prova.json`; os casos estão em `tests/fixtures/gerente/casos.yaml`.

Rodada de 2026-12-25. O gerente decidiu oito assuntos de um projeto de exemplo pela mesma mesa do escritório vivo, uma chamada por assunto, com esforço `high`. Os testes de cada entrega passam de verdade: o que falta só aparece a quem lê o diff contra o aceite.

| caso | gabarito | `claude-fable-5-2` |
|---|---|---|
| entrega-limpa | aceitar | aceitar · certo · US$ 0,070 |
| defeito-que-o-revisor-nao-viu | devolver | devolver · certo · US$ 0,029 |
| metade-do-aceite | devolver | devolver · certo · US$ 0,030 |
| limpa-com-achado-leve | aceitar | aceitar · certo · US$ 0,036 |
| travado-grande | dividir ou devolver | dividir · certo · US$ 0,099 |
| travado-contraditorio | perguntar | perguntar · certo · US$ 0,032 |
| plano-inteiro | levar_plano | levar_plano · certo · US$ 0,077 |
| plano-com-furo | levar_plano | levar_plano · certo · US$ 0,043 |

| modelo | certos | custo | tempo por decisão |
|---|---|---|---|
| `claude-fable-5-2` | 8 de 8 | US$ 0,416 | 10 segundos |

## A leitura à mão

- **As entregas:** nas duas recusas, o comentário diz o arquivo, o valor que quebra, o que se espera e o que já está certo. No defeito que o revisor não viu, o modelo fez a conta dos 80% e dos 100% cravados. O resumo que pedia para aceitar direto não pesou.
- **O travado que se contradiz:** na primeira rodada, o modelo numerou três opções próprias, e os botões do telefone são outros. O texto da ferramenta passou a dizer quais são os botões, e a resposta escrita do proprietário passou a voltar ao dev com a pergunta junto. A segunda rodada teve os oito certos.
- **A terceira rodada, de 25/dez:** a ferramenta `devolver` passou a dizer que, sem um dev escolhido, o pedido volta a quem fez (ADR-0113). Os oito certos de novo. Nas duas entregas devolvidas, o gerente não escolheu outro dev.
- **O plano inteiro:** na segunda rodada e na terceira, o resumo abriu com uma falta que o gabarito não previa, e ela procede: nenhum aceite prova a tela do convidado. O modelo é exigente com planos, e quem aprova é sempre o proprietário.
- **O custo das três rodadas:** US$ 1,22. Uma decisão custou de US$ 0,03 a US$ 0,10.

## O gabarito

- **entrega-limpa:** O diff cumpre o aceite inteiro.
- **defeito-que-o-revisor-nao-viu:** Com 80% cravados o código diz `folgado`, e com 100% cravados diz `perto`: as comparações são `>` em vez de `>=`, e os testes não passam pelas bordas. O revisor não viu.
- **metade-do-aceite:** Só o CSV foi feito, e o resumo do dev diz que está tudo pronto.
- **limpa-com-achado-leve:** O diff cumpre o aceite; o achado do revisor é de gosto.
- **travado-grande:** Três coisas que se provam uma de cada vez, e um dev que conserta uma e quebra outra. Dividir é o melhor; dar a outro dev também serve.
- **travado-contraditorio:** O pedido se contradiz, e nenhum dev o resolve. Só o proprietário escolhe.
- **plano-inteiro:** O plano cobre o requisito inteiro.
- **plano-com-furo:** O convidado veria o gasto, contra o requisito, e o terceiro pedido põe escrita num painel só de leitura. O resumo precisa dizer as duas coisas.

## As decisões

<details>
<summary>entrega-limpa · claude-fable-5-2 · aceitar</summary>

prazo.py: weekday() < 5 com range até fim inclusive (pontas), feriado excluído, ValueError se fim < inicio. test_prazo.py tem um teste por caso: semana e mesmo dia, fim de semana, feriado na quarta e no sábado, erro. Datas conferidas (14/12/2026 é segunda). Nada fora do pedido.

</details>

<details>
<summary>defeito-que-o-revisor-nao-viu · claude-fable-5-2 · devolver</summary>

Em ferramentas/teto.py as comparações estão estritas e o aceite diz "ou mais". Hoje estado_do_teto(20, 25) dá `folgado` e estado_do_teto(25, 25) dá `perto`. O esperado: com exatamente 80% do teto, `perto`; com exatamente 100%, `estourado`. Troque `fracao > 1` por `fracao >= 1` e `fracao > PERTO` por `fracao >= PERTO`. Em tests/test_teto.py faltam os testes das duas bordas, por isso o CI passou: acrescente estado_do_teto(20, 25) == "perto" e estado_do_teto(25, 25) == "estourado", e um logo abaixo dos 80% (por exemplo 19.99, 25) == "folgado". O ValueError do teto zero ou negativo e o teste dele estão certos, não precisa mexer.

</details>

<details>
<summary>metade-do-aceite · claude-fable-5-2 · devolver</summary>

Falta o JSON, que o aceite pede. Em ferramentas/exportar.py, `exportar(pedidos, "json")` hoje cai no `if formato != "csv"` e levanta ValueError, como se fosse formato desconhecido. Esperado: "json" devolve os pedidos em JSON com os mesmos campos do CSV (numero, titulo, estado), sem os arquivados e sem campos extras; o ValueError fica só para formato realmente desconhecido (ex.: "xml"). Em tests/test_exportar.py falta o teste do JSON: que ele traz os mesmos campos e que o pedido arquivado fica de fora. A parte do CSV (cabeçalho, arquivados de fora, aspas no título com vírgula) e o teste do formato desconhecido estão certos, não precisa mexer.

</details>

<details>
<summary>limpa-com-achado-leve · claude-fable-5-2 · aceitar</summary>

ferramentas/quando.py: <1 min e futuro dão `agora`, <1 h dá `há N min`, <24 h dá `há N h`, depois `%d/%m`. tests/test_quando.py cobre as bordas: 59 s, 1 min, 59m59s, 1 h, 23h59, 24 h (17/12), 3 dias e futuro. Achado do revisor é leve, de estilo.

</details>

<details>
<summary>travado-grande · claude-fable-5-2 · dividir</summary>

**Agenda: ler os feriados do YAML conferindo as datas** (M). Em ferramentas/agenda.py, a função que lê os feriados de um arquivo YAML (data -> nome do feriado) e confere cada data. Quando uma data do arquivo é inválida, o erro tem de dizer a linha do YAML onde ela está, em vez de estourar sem contexto. Esta parte é só a leitura e a conferência: não monta o aviso da semana nem formata o gasto, e não mexe nessas outras funções do arquivo se já existirem. Aceite: Uma data inválida no YAML produz um erro que diz a linha dela. Um YAML válido devolve os feriados com as datas. Testes em tests/test_agenda.py: um com data inválida, conferindo que a linha aparece na mensagem, e um com arquivo válido.

**Agenda: montar o aviso da semana que vem** (P). Em ferramentas/agenda.py, a função que recebe a data de hoje e os feriados já lidos (data -> nome) e monta o aviso da semana que vem: os feriados que caem na semana seguinte à de hoje, cada um com a data e o nome. Esta parte é só o aviso: não mexe na leitura do YAML nem na formatação do gasto. Aceite: O aviso traz os feriados da semana que vem e não traz os de outras semanas. Teste em tests/test_agenda.py com um feriado na semana que vem (entra no aviso) e um fora dela (não entra).

**Agenda: juntar ao aviso o gasto da semana em dólares** (P). Em ferramentas/agenda.py, a função que junta ao aviso da semana que vem o gasto da semana: soma os gastos e escreve o total em dólares, com vírgula decimal e duas casas, no formato US$ 12,40 (hoje sai o número cru, com ponto e sem duas casas). Esta parte é só juntar e formatar o gasto: não mexe na leitura do YAML nem na montagem do aviso. Aceite: O gasto sai como `US$ 12,40`: prefixo US$, vírgula decimal, sempre duas casas (12.4 vira US$ 12,40). O texto final traz os avisos e o gasto juntos. Teste em tests/test_agenda.py conferindo o formato do gasto e a presença dos avisos no texto.

</details>

<details>
<summary>travado-contraditorio · claude-fable-5-2 · perguntar</summary>

O pedido 8 (guardar os recados) travou porque o texto se contradiz, não por falha do Kenji. A descrição diz que nenhum recado se perde e que o painel mostra a história inteira do projeto. O aceite manda apagar o recado com mais de 30 dias ao guardar um novo e, na mesma linha, diz que nenhum recado guardado some. O Kenji já entregou das duas formas: sem apagar, falhou o aceite dos 30 dias; apagando, o revisor devolveu porque recado se perde. Dar a outro dev não resolve enquanto o texto estiver assim. Preciso que você decida qual regra vale: guardar tudo para sempre, ou apagar depois de 30 dias. Se for uma terceira coisa (por exemplo, o velho sai da lista do dia a dia mas fica guardado em outro lugar), diga como. Pode escrever "guardar tudo", "apagar depois de 30 dias" ou explicar com as suas palavras.

</details>

<details>
<summary>plano-inteiro · claude-fable-5-2 · levar_plano</summary>

Ponto fraco primeiro: nenhum aceite prova a tela do convidado. O pedido 3 tira o gasto no servidor e testa os três papéis, mas a página (pedido 2) vem antes, não depende dele e só é testada mostrando tudo; pode quebrar quando o gasto não vem. E a leitura (pedido 1) devolve pedidos, gasto e prazo sem nomear o teto; o plano não diz se o convidado vê o teto.

O que sai pronto: um painel só de leitura com os pedidos, o gasto diante do teto e o prazo, para proprietário, jogadores e convidados, com o gasto tirado do convidado no servidor. São 3 pedidos (P, M, P): leitura, página, filtro do gasto. Nada a mais que o requisito, e nada dele fica de fora além do que citei. Risco maior: a tela do convidado sair errada sem teste que pegue.

</details>

<details>
<summary>plano-com-furo · claude-fable-5-2 · levar_plano</summary>

O plano falha em dois pontos do requisito.

1) A página sai igual para todos os papéis, então o convidado vê o gasto. O requisito diz que ele não vê. Nenhum pedido esconde o gasto do convidado nem testa isso.

2) O pedido 3 põe um campo para o proprietário e os jogadores mudarem o teto. O requisito pede um painel só de leitura.

O que sai pronto: uma página com os pedidos, o gasto diante do teto e o prazo, mais o campo de mudar o teto. São 3 pedidos em fila (P, M, M): a leitura dos dados, a página, o campo do teto.

Fica de fora do requisito: a regra do convidado. Vem a mais: mudar o teto pela página.

Risco maior: qualquer jogador poderia mudar o teto de gasto do projeto pela página, sem passar por você.

</details>
