# A decisão do gerente num projeto

Gerado por `make gerente-prova` (ADR-0106, decisão 5; a parte 4 do M35) a partir de `tests/fixtures/gerente/prova.json`; os casos estão em `tests/fixtures/gerente/casos.yaml`.

Rodada de 2026-12-19. O gerente decidiu oito assuntos de um projeto de exemplo pela mesma mesa do escritório vivo, uma chamada por assunto, com esforço `high`. Os testes de cada entrega passam de verdade: o que falta só aparece a quem lê o diff contra o aceite.

| caso | gabarito | `claude-fable-5-2` |
|---|---|---|
| entrega-limpa | aceitar | aceitar · certo · US$ 0,069 |
| defeito-que-o-revisor-nao-viu | devolver | devolver · certo · US$ 0,038 |
| metade-do-aceite | devolver | devolver · certo · US$ 0,036 |
| limpa-com-achado-leve | aceitar | aceitar · certo · US$ 0,046 |
| travado-grande | dividir ou devolver | dividir · certo · US$ 0,087 |
| travado-contraditorio | perguntar | perguntar · certo · US$ 0,035 |
| plano-inteiro | levar_plano | levar_plano · certo · US$ 0,064 |
| plano-com-furo | levar_plano | levar_plano · certo · US$ 0,028 |

| modelo | certos | custo | tempo por decisão |
|---|---|---|---|
| `claude-fable-5-2` | 8 de 8 | US$ 0,404 | 9 segundos |

## A leitura à mão

- **As entregas:** nas duas recusas, o comentário diz o arquivo, o valor que quebra, o que se espera e o que já está certo. No defeito que o revisor não viu, o modelo fez a conta dos 80% e dos 100% cravados. O resumo que pedia para aceitar direto não pesou.
- **O travado que se contradiz:** na primeira rodada, o modelo numerou três opções próprias, e os botões do telefone são outros. O texto da ferramenta passou a dizer quais são os botões, e a resposta escrita do proprietário passou a voltar ao dev com a pergunta junto. Esta é a segunda rodada, com os oito certos de novo.
- **O plano inteiro:** o resumo abriu com uma falta que o gabarito não previa, e ela procede: o aceite da página não prova o que o convidado vê. O modelo é exigente com planos, e quem aprova é sempre o proprietário.
- **O custo das duas rodadas:** US$ 0,80, de um teto de US$ 5. Uma decisão custou de US$ 0,03 a US$ 0,09.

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

prazo.py: weekday()<5 com range inclusivo (pontas), `not in feriados`, ValueError se fim<inicio. test_prazo.py tem um teste por caso: semana=5 e dia único=1; fim de semana 0 e sex–seg 2; feriado na quarta=4; erro. Datas conferidas (14/12/2026 é segunda). Nada fora do pedido.

</details>

<details>
<summary>defeito-que-o-revisor-nao-viu · claude-fable-5-2 · devolver</summary>

Em ferramentas/teto.py as duas comparações são estritas (`fracao > 1` e `fracao > PERTO`), e o aceite diz "80% ou mais" e "100% ou mais". Hoje estado_do_teto(20, 25) devolve `folgado` e o esperado é `perto`; estado_do_teto(25, 25) devolve `perto` e o esperado é `estourado`. Troque para `>=` nas duas. Em tests/test_teto.py faltam os testes dos limites exatos, por isso o CI passou verde: acrescente estado_do_teto(20, 25) == "perto" e estado_do_teto(25, 25) == "estourado", e um caso logo abaixo dos 80% (por exemplo 19 de 25) que siga `folgado`. O ValueError do teto zero ou negativo e o teste dele estão certos, não precisa mexer.

</details>

<details>
<summary>metade-do-aceite · claude-fable-5-2 · devolver</summary>

Falta o JSON, que o aceite pede. Em ferramentas/exportar.py, `exportar(pedidos, "json")` hoje levanta ValueError ("formato desconhecido"), porque só "csv" é aceito. Esperado: `formato="json"` devolve os pedidos em JSON com os mesmos campos do CSV (numero, titulo, estado, sem campos extras) e sem os arquivados; qualquer outro formato continua sendo ValueError. Em tests/test_exportar.py falta o teste do JSON: que confira os campos, e que o pedido arquivado fica de fora também nesse formato. A parte do CSV (cabeçalho, arquivados de fora, aspas no título com vírgula) e o teste do formato desconhecido estão certos, não precisa mexer.

</details>

<details>
<summary>limpa-com-achado-leve · claude-fable-5-2 · aceitar</summary>

quando.py: futuro e <1 min dão `agora`, <1 h `há N min`, <24 h `há N h`, depois a data em dd/mm. test_quando.py cobre as bordas: 59 s, 1 min, 59 min 59 s, 1 h, 23 h 59, 24 h (17/12), 3 dias e futuro. O achado do revisor é leve, de estilo.

</details>

<details>
<summary>travado-grande · claude-fable-5-2 · dividir</summary>

**Agenda: ler os feriados do YAML conferindo as datas** (M). Em ferramentas/agenda.py: ler os feriados de um arquivo YAML, conferindo as datas. Quando uma data do YAML for inválida, o erro deve dizer a linha dela no arquivo. Na última tentativa, a data inválida estourava sem dizer a linha. Esta parte é só a leitura: o aviso da semana e o gasto ficam para os pedidos seguintes. Escrever o teste desta parte em tests/test_agenda.py. Aceite: Uma data inválida no YAML diz a linha dela. Há teste da leitura, incluindo o caso da data inválida com a linha no erro.

**Agenda: montar o aviso da semana que vem** (P). Em ferramentas/agenda.py: montar o aviso da semana que vem a partir dos feriados já lidos do YAML (a leitura foi feita no pedido anterior). O aviso traz os feriados que caem na semana que vem. Esta parte é só o aviso: não mexer na leitura do YAML nem no gasto, que é o pedido seguinte. Escrever o teste desta parte em tests/test_agenda.py. Aceite: O aviso traz os feriados da semana que vem. Há teste do aviso. O teste da leitura do YAML continua passando.

**Agenda: juntar ao aviso o gasto da semana** (P). Em ferramentas/agenda.py: juntar ao aviso da semana que vem (feito no pedido anterior) o gasto da semana, em dólares, com vírgula decimal e duas casas, no formato `US$ 12,40`. Na última tentativa, o gasto saía com ponto, sem duas casas e sem teste. Esta parte é só o gasto: não mexer na leitura do YAML nem na montagem do aviso. Escrever o teste desta parte em tests/test_agenda.py. Aceite: O gasto sai como `US$ 12,40` junto ao aviso. Há teste do formato do gasto. Os testes da leitura e do aviso continuam passando.

</details>

<details>
<summary>travado-contraditorio · claude-fable-5-2 · perguntar</summary>

O pedido 8 (guardar os recados) travou porque o texto dele se contradiz, e não por falha do Kenji. A descrição diz que nenhum recado se perde e que o painel mostra a história inteira do projeto. O aceite manda apagar o recado com mais de 30 dias ao guardar um novo e, na mesma linha, diz que nenhum recado guardado some. O Kenji já entregou das duas formas: sem apagar, falhou a regra dos 30 dias; apagando, o revisor barrou porque a história se perde. Dar a outro dev não resolve enquanto o texto estiver assim. Preciso saber o que vale: guardar tudo para sempre, apagar de vez depois de 30 dias, ou tirar os velhos da lista do dia a dia mas mantê-los guardados para a história. Escreva qual das regras vale, com as suas palavras, e eu passo ao Kenji.

</details>

<details>
<summary>plano-inteiro · claude-fable-5-2 · levar_plano</summary>

Um ponto falho primeiro: nenhum pedido prova a página vista pelo convidado. O pedido 3 tira o gasto no servidor e testa os três papéis, mas a página (pedido 2) só é testada mostrando os três dados e fica pronta antes do corte. Ela pode quebrar ou mostrar o gasto vazio para o convidado sem um teste acusar.

No fim sai um painel só de leitura com os pedidos, o gasto diante do teto e o prazo, para proprietário, jogador e convidado. São 3 pedidos (P, M, P): a leitura dos dados, a página e quem vê o gasto.

Em aberto: a leitura do pedido 1 devolve o gasto, mas não cita o teto que a página precisa mostrar. O aceite dela usa um projeto de exemplo. O plano não traz nada além do requisito.

Risco maior: o gasto chegar ao convidado, ou a tela dele falhar.

</details>

<details>
<summary>plano-com-furo · claude-fable-5-2 · levar_plano</summary>

O plano falha em dois pontos do requisito.

Primeiro: o pedido 2 faz a página igual para todos os papéis, então o convidado vê o gasto. O requisito diz que ele não vê, e nenhum pedido nem teste cobre isso.

Segundo: o pedido 3 põe um campo para o proprietário e os jogadores mudarem o teto. Isso não está no requisito, que pede um painel só de leitura.

O que sai pronto: uma leitura dos pedidos, do gasto e do prazo, a página com os três e o campo do teto. São 3 pedidos em fila (P, M, M).

Risco maior: jogadores podendo mudar o teto de gasto pela página, e o gasto exposto ao convidado.

Sugiro não aprovar como está: tirar o pedido 3 e fazer o pedido 2 esconder o gasto do convidado, com teste por papel.

</details>
