## O que eu faria

Começaria pelo caminho do retrato até “A ficha” (h1, h2 e h5). Em `RetroFrame.face`, manteria os robôs sem botão e faria dos demais retratos botões, inclusive os do gerente e do vigia. Usaria `ofName` em “Ver a ficha da Lívia” e “Ficha da Lívia”. Abriria um `dialog` com `retroWindow` e “A ficha” selecionada. O botão da tela do dev continuaria independente.

Usaria `welcome.person.role` para montar uma lista única de abas e consultas permitidas. O convidado vê “A ficha”. O jogador vê também “As instruções”, o cartão e a alçada, quando presentes. Proprietário e operador veem ainda “As memórias”.

Mostraria só os campos recebidos de nome, papel, funções, modelo da mente, plantão, permissões e limites, preservando zero e falso. Nas mãos, separaria sistema, modelo e esforço de execução do perfil de planejamento (`hands.plan`). Se a ficha falhar, explicaria a falha e ofereceria nova tentativa.

Com essa base, dá para fazer h3 e h4 em separado. Cada aba consulta sua rota em `/fichas/{id}` ao ser ativada. As setas só movem o foco entre abas ARIA ligadas aos painéis. Enter ou Espaço ativa a aba em foco.

- Em `/instrucoes`, cada item de `parts` vira uma seção com nome e texto. O 404 ali significa “A mente ainda não publicou as instruções.”
- Em `/memorias`, omitiria `dia` para o servidor escolher o dia do mundo. Mostraria Crenças (confiança em % e “retirada” quando couber), Anotações, Episódios e Última reflexão, com “Nada por aqui.” em cada seção vazia.
- Nas duas abas, para 503 ou falha de rede, mostraria “A mente não respondeu.” e “Tentar de novo” para a mesma pessoa e aba.

## Arquivos que tocaria

Em `apps/ui/src`, ligaria `retro/frame.ts` a `main.ts` e ajustaria `retro/retro.css`. Criaria `ficha/api.ts` com os tipos de `@campsverso/contracts` e fetch substituível como em `fos/api.ts`, `ficha/model.ts`, `retro/fichadialog.ts` e `ficha.test.ts`. Em `apps/ui/e2e/pessoas.spec.ts`, usaria os logins existentes e contaria as requisições. Cobriria os quatro papéis no teste unitário.

## Riscos

- `renderChips` recria a lista. Ao fechar por Esc ou Fechar, buscaria o botão atual pelo id para devolver o foco. Conteria o `keydown` na janela para as setas não moverem o gerente.
- Uma resposta do Tiago pode chegar na ficha da Lívia. Invalidaria consultas ao trocar de aba, pessoa ou sessão e ao fechar. Testaria que atualizar o mundo não repete GETs e que abas proibidas não geram nenhum.
- Testaria HTML literal e linhas longas a 390 px com `el`, `pre-wrap` e `overflow-wrap: anywhere`.

## O que deixaria de fora

Edição, persistência, outros dias, memória das mãos e mudanças no servidor, nos contratos ou nas permissões.
