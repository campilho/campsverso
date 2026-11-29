# ADR-0097 — A reforma do escritório: a planta nova como uma variante do mapa, e o mundo vivo na planta de sempre

**Status:** aceita · **Data:** 2026-11-29 · **Marco:** entre o M27 e o M28 (a arte)
**Complementa:** `docs/design/briefing-arte-reforma.md` (o §7 é a planta aprovada); ADR-0070 (as variantes do mapa); ADR-0078 (o escritório); ADR-0082 (a arte nova); ADR-0088 (a luz da sala); ADR-0092 (as telas do Claude Design)

## Contexto

Em 28/nov, o usuário pediu uma reforma a partir do print da tela rodando, e a sessão de arte a fechou em 29/nov com a planta aprovada (`docs/design/escritorio-arte/previa/reforma/planta.png`). A reforma muda:
- **os cubículos:** encostam na parede da esquerda;
- **o corredor central:** fica com dois tiles e recebe os vasos e os arquivos;
- **a parede do fundo:** o quadro, a janela com São Paulo, o relógio e a tela de projeção mudam de lugar;
- **a sala de reuniões:** nova, com a divisória alta de vidro e a porta;
- **a sala de TV:** aberta;
- **a copa:** fechada;
- **a parede de baixo:** sobe à altura do banheiro, com a porta de entrada de verdade.

A planta difere da bíblia (§3) e do `map.tmj` do cenário.

**A restrição que decide como ela entra:**
- **O kernel relê o terreno do cartucho a cada retomada** (a definição não vai no snapshot), mas as coisas e as posições delas vêm do estado do mundo. Por isso o escritório vivo guarda o que nasceu com ele (ADR-0092, adendo).
- **Se o mapa padrão mudasse,** o mundo 03, que o supervisor retoma a cada troca de versão, ficaria com a mesa do Tiago em cima de uma divisória e os pufes onde agora é a TV.
- **O snapshot guarda a variante do mapa** e recusa retomar com outra (ADR-0070). O mundo 03 nasceu sem variante e não pode ganhar uma.

## Decisão

1. **A reforma é uma variante do mapa** (`map: reforma`, em `data/maps/reforma.tmj` do cartucho), com o id `office_campsverso-reforma`.
   - O mapa padrão continua o de sempre enquanto o mundo 03 viver.
   - Os mundos novos nascem na reforma: o demo, desde já; o 04 do M28, quando nascer.
   - O mundo 03 não muda nada, nem na tela.
2. **O mapa lógico da reforma segue o §7 do briefing:**
   - **o tipo novo `partition_high`,** a divisória alta, por onde não se anda;
   - **as portas de dentro, `(16, 6)` da reunião e `(12, 8)` da copa:** são chão, com a entidade `inner_door` e o atributo `modelo`;
   - **a linha 12 vira parede,** menos o vão da porta na coluna 9;
   - **as coisas novas** são tipos de entidade do gênero que só enfeitam, sem regra nem ação: `meeting_table`, `meeting_chair` (com a `virada`), `projection_screen`, `flipchart` e `lamp_table`;
   - **saem** os pufes, o sofá grande e o móvel grande da TV.
3. **O que o briefing deixava em aberto:**
   - **a TV:** bloqueia as colunas 11 a 13 da linha 2, que a folha cobre em parte;
   - **as cadeiras de lado da reunião** são só enfeite, até existir a pose "sentado de lado". Não são assento e não bloqueiam, para quem apresenta chegar à frente da tela;
   - **as cadeiras de costas** são assentos, viradas para a mesa, com a folha por cima de quem senta.
4. **Os robôs vão em cada mapa como objetos,** sobre a bancada daquele mapa. A bancada anda de `(8, 4)` para `(6, 4)` na reforma, e o mundo escolhe o mapa depois que o cartucho contribui.
   - Os spawns saem ordenados por id, então o mundo do mapa de sempre nasce igual.
   - O sistema da bancada conta o apoio a partir da bancada do mundo.
5. **A arte que muda com a variante fica no manifesto,** em `map_art` (por cima do resto, pelo id do mapa do `session.started`):
   - **a placa larga,** na face da parede de baixo;
   - **as luminárias,** com a penumbra da face da parede alta por cima delas (`dim_over_lamps`);
   - **o quadro** uma casa à esquerda;
   - **a porta de entrada que abre;**
   - **o interruptor** na altura da mão;
   - **a TV e o sofá** da sala de TV;
   - **os arquivos** encostados nos cubículos;
   - **o vidro** da sala de reuniões.

   O mapa visual da variante sai do mapa lógico dela e da decoração dela (`decor-reforma.json`):
   - a parede alta vai no chão;
   - a janela de São Paulo e a placa do Campsverso ficam penduradas;
   - o capacho fica no corredor.
6. **As regras novas da tela, todas de desenho e nenhuma do mundo:**
   - **as portas:** abrem com quem chega (fechada, abrindo, aberta);
   - **à noite:**
     - o abajur acende;
     - o retroprojetor desliga e a tela recolhe;
     - de dia, os dez slides trocam a cada 25 s da tela;
   - **as divisórias:**
     - ligam na parede do lado e nas portas do meio delas;
     - na parede do fundo, começam em y 36 com um friso;
     - na de baixo, ganham uma célula que a parede cobre.
   - **o vidro:** se divide por trecho em painéis iguais, com os montantes e os brilhos, como o `vidroDoTrecho` da prévia.
7. **A ronda do vigia** passa por `(11, 3)` no lugar de `(11, 2)`: na reforma, o `(11, 2)` é a TV. Os cinco pontos são chão nas duas plantas.
8. **O teste no navegador do escritório** passa à planta da reforma, pelo mundo demo. A planta de sempre segue nos testes do kernel e no soak (`office-campsverso-teste`).

## Consequências

- **O escritório vivo só ganha a reforma quando trocar de mundo,** o 04 do M28. O push da reforma não muda o que o mundo 03 mostra.
- **O kernel e os contratos não mudam.** O gênero ganha seis tipos de entidade, e o cenário, uma variante do mapa.
- **A tela ganha a arte por variante do mapa (`map_art`),** que serve a qualquer cartucho com variantes, e as regras das portas, da noite das coisas e das divisórias.
- **O mapa visual de sempre não muda de número:** os tiles novos entram no fim do tileset.
- **Quando o mundo 03 sair, a reforma pode virar o mapa padrão,** com uma ADR curta, e o `map: reforma` dos mundos fica como está.
- **Fica para depois:**
  - a pose "sentado de lado", nas cadeiras de lado da reunião e da copa;
  - uma ação de reunião, que ligue o retroprojetor só com gente na sala.
