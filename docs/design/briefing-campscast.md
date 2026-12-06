# Pedido de tela: o CampsCast (rascunho de um cartucho futuro)

Pedido do usuário em 06/12. É o rascunho de um cartucho futuro: nada daqui vale para a v0.4.

O desenho está na página 18 do canvas, com 17 quadros. Os prints estão em [campscast/](campscast/). A arte nova, dividida com o Research Studio, está em [cartuchos-novos/](cartuchos-novos/). A recepção e os blocos comuns estão descritos em [briefing-research-studio.md](briefing-research-studio.md).

## O pedido do usuário

- **O que é:** o estúdio do podcast diário de inteligência artificial. Ele:
  - recebe o briefing do assunto;
  - faz as pesquisas e gera o material;
  - cria o roteiro;
  - grava o áudio com um modelo de fora (text-to-speech);
  - publica no Spotify.
- **O nome:** CampsCast, como o pipeline (campilho/campscast) e o site.
- **O mapa:** feito com o editor de mapas, com os componentes que já existem: o estúdio, a sala técnica e as mesas. A arte nova entra na biblioteca.
- **A recepção:** mostra o logo, o nome e a versão do cartucho e do Campsverso.
- **O pedido:** especializado, menos aberto que o quadro do escritório de desenvolvimento.
- **As variações:** três, e cada uma muda o conceito inteiro.

## As três variações

| | A · A rádio | B · A redação | C · A produtora em linha |
|---|---|---|---|
| **Mapa** | 28 × 18 | 38 × 22 | 46 × 26 |
| **Pedir** | a grade da semana e o briefing do programa | aprovar a pauta (e o roteiro) na mesa de pauta | a conversa com o diretor de produção vira um plano |
| **Recepção** | o painel grafite e as poltronas | o painel de madeira | o painel grafite e os totens |
| **Salas** | a redação, a cabine, a edição, a publicação, a grade na parede, a copa | a mesa da pauta no meio, os repórteres, o aquário do editor-chefe, o estúdio, a cabine, a edição, a publicação | as salas na ordem do trabalho, ligadas pela faixa amarela: pesquisa, roteiro, duas cabines, edição, publicação e o diretor |
| **A favor** | a rotina não pede nada; o mais barato; cabe na tela | você escolhe o que entra; o editor-chefe aprova quando você não aprova | pede qualquer coisa; a linha mostra onde o episódio está; cabe mais de um programa |
| **Contra** | pouco controle sobre a pauta do dia | duas aprovações por dia; aprovar de madrugada | o pedido aberto é o oposto de "especializado"; o mais caro |

**A recomendação é a A**, com duas chaves.
- Do B, a chave "quero aprovar a pauta antes", desligada por padrão.
- Do C, o diretor de produção, só para os episódios especiais.

## O programa

- **As cinco estações:** cada uma deixa um arquivo; a seguinte começa dele.

  | Estação | Quem | O que deixa |
  |---|---|---|
  | Pesquisa | a Júlia e o coletor | `pauta.md` |
  | Roteiro | o Davi | `roteiro.md` |
  | Voz | o modelo de fora, na cabine | `voz.mp3` |
  | Edição | o Rafa e o mixador | `episodio.mp3` |
  | Publicação | o publicador | `feed.xml` |

- **O briefing padrão do Diário de IA:**
  - dias úteis, publicado às 05:00; a segunda cobre sexta, sábado e domingo;
  - de 5 a 10 minutos;
  - até 3 tópicos; o que sobra vai para os itens guardados;
  - prioridade: os lançamentos de modelos dos grandes laboratórios;
  - fontes: os blogs dos laboratórios;
  - sem repetir o que saiu nos últimos dias;
  - uma voz de catálogo;
  - publicado no Spotify (pelo feed RSS) e no site.
- **A voz:** é um modelo de fora, pela porta, como o modelo de linguagem. No mapa, ela "fala" na cabine, e a máquina de voz mostra a onda.
  - O clone da sua voz e a entrevista a duas vozes entram depois.
- **Publicar:** o robô publicador sobe o MP3 e atualiza o feed RSS. O Spotify lê o feed.
- **Os exemplos:** os laboratórios, os modelos e as notícias dos quadros são inventados.

## O elenco

| Quem | Tipo | Papel |
|---|---|---|
| Júlia | LLM | a pauteira: pesquisa e propõe a pauta |
| Davi | LLM | o roteirista (A e B); o diretor de produção (C) |
| Kenji | LLM | o roteirista no C |
| Rafa | LLM | o produtor de áudio: a trilha e a conferência pela transcrição |
| Seu Antônio | LLM | o editor-chefe (B): aprova quando você não aprova |
| Nina e Bia | LLM | a recepção |
| o coletor | robô | lê os feeds e baixa as páginas |
| o mixador | robô | monta o MP3 |
| o publicador | robô | sobe o arquivo e atualiza o feed |
| a voz | modelo de fora | lê o roteiro |
| você | humano | o produtor: o briefing, as aprovações, os especiais |

## Os blocos e as folhas novas

**Os blocos novos do editor:**
- `cabine` { gravando }, `edicao` { editando } e `publicacao` { publicando };
- `mesa_pauta`, a mesa da redação, sem paredes;
- `faixa` { L, cada }, a faixa amarela com as setas;
- `estudio` (de 05/12) continua, para a entrevista com convidado.

**As folhas novas desta página:**

| Folha | O quê |
|---|---|
| `cabine_voz` (64 × 96) | a cabine, parada e gravando (o REC é emissivo) |
| `maquina_voz` (32 × 64) | o modelo de voz num gabinete, parado e falando |
| `mesa_edicao` (96 × 64) | a ilha de edição com a linha do tempo |
| `transmissor` (32 × 96) | a torre da publicação, parada e publicando |
| `lousa_pauta` (96 × 64, parede) | a pauta do dia e a grade da semana |
| `seta_chao` (32 × 32, chão) | a faixa e a seta |

## Os quadros

| Print | O quê |
|---|---|
| `00` a `03` | as três variações, a recepção, a arte nova, o programa e o elenco |
| `10` a `13` | A: o mapa, a grade, o briefing do programa, o episódio de hoje (de madrugada) |
| `20` a `23` | B: o mapa, a mesa de pauta, fechar a pauta, aprovar o roteiro |
| `30` a `33` | C: o mapa, o diretor de produção, o plano, a linha de produção |
| `40` | o que ficou em aberto |

## Perguntas em aberto (para as ADRs)

1. **O pipeline:** o cartucho roda o pipeline de verdade, ou reproduz os registros dele, como o site faz?
2. **A voz:** qual modelo entra pela porta, o custo por minuto e o teto do mês.
3. **A sua voz:** quando entram o clone e a entrevista a duas vozes, e o consentimento gravado.
4. **As fontes:** resumir com a fonte citada, nunca ler o texto de outra pessoa; o que fazer com paywall.
5. **A publicação:** onde ficam o MP3 e o feed, e o que acontece se o envio falhar às 05:00.
6. **O tempo:** o estúdio trabalha de madrugada; a luz acende onde há gente?
7. **As aprovações:** quem aprova quando você está dormindo, e até que horas.
8. **O especial:** o briefing de um dia só (A) ou a conversa com o diretor (C)?
9. **Os itens guardados:** quanto tempo uma notícia guardada vale.
10. **A audiência:** os ouvintes entram no estado do programa? De onde vêm?
11. **O gênero:** `office_campscast` estende `office`, ou nasce um gênero `studio` junto com o Research Studio?
