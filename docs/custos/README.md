# Custos de desenvolvimento

GERADO por `make sessoes` a partir de `sessoes.csv`, `plano.csv` e `creditos.csv`:
não editar à mão.

Tempo e tokens do Claude Code em cada marco (ADR-0051).

- **Minutos ativos** descontam as esperas de mais de 5 minutos entre
  uma chamada e outra (aprovações e pausas).
- **Saída** são os tokens escritos pelo modelo.
- **Cache lido** é o contexto relido a cada chamada: fica em cache e custa bem menos.
- Só números: o texto das conversas nunca entra aqui.

## Por marco

| Marco | Turnos | Min. ativos | Chamadas | Saída (mil) | Cache lido (mi) | Cache escrito (mil) |
|---|---|---|---|---|---|---|
| preparação | 5 | 36 | 56 | 197 | 13,0 | 580 |
| M0 | 2 | 34 | 81 | 183 | 37,5 | 211 |
| M1 | 1 | 35 | 54 | 198 | 38,2 | 222 |
| M2 | 4 | 65 | 159 | 292 | 59,5 | 502 |
| M3 | 2 | 46 | 120 | 198 | 77,9 | 250 |
| M4 | 3 | 67 | 253 | 296 | 90,5 | 526 |
| M5 | 2 | 33 | 115 | 136 | 79,7 | 198 |
| M6 | 6 | 76 | 325 | 334 | 124,6 | 1.327 |
| M7 | 6 | 28 | 98 | 91 | 68,2 | 857 |
| M8 | 16 | 82 | 110 | 365 | 50,3 | 872 |
| M9 | 4 | 34 | 35 | 147 | 28,8 | 891 |
| M10+M11 | 17 | 120 | 165 | 528 | 104,1 | 1.676 |
| M12 | 13 | 54 | 98 | 213 | 26,8 | 628 |
| M13 | 7 | 158 | 246 | 477 | 123,8 | 776 |
| M14 | 18 | 50 | 195 | 230 | 101,1 | 1.705 |
| M15 | 4 | 37 | 121 | 119 | 38,6 | 994 |
| M16 | 7 | 151 | 477 | 428 | 280,5 | 2.662 |
| M17 | 3 | 84 | 333 | 249 | 140,7 | 534 |
| M18 | 2 | 98 | 229 | 277 | 161,6 | 847 |
| M19 | 16 | 254 | 651 | 735 | 300,9 | 1.616 |
| M20 | 32 | 237 | 673 | 608 | 400,8 | 2.300 |
| M21 | 109 | 426 | 2131 | 1.882 | 667,9 | 6.493 |
| M22 | 17 | 44 | 270 | 193 | 91,1 | 639 |
| M23 | 40 | 201 | 926 | 999 | 402,7 | 2.644 |
| M24 | 86 | 464 | 2072 | 1.818 | 879,9 | 4.545 |
| M25 | 53 | 366 | 1706 | 1.536 | 897,9 | 4.930 |
| M26 | 83 | 213 | 1034 | 1.037 | 457,1 | 2.741 |
| telas | 24 | 118 | 607 | 510 | 293,8 | 1.038 |
| M27 | 46 | 332 | 1322 | 1.382 | 572,4 | 3.595 |
| M28 | 66 | 441 | 1576 | 1.239 | 547,9 | 3.344 |
| M29 | 55 | 448 | 2563 | 1.981 | 621,1 | 6.467 |
| M30 | 9 | 29 | 219 | 127 | 51,7 | 347 |
| M31 | 97 | 291 | 1139 | 1.031 | 259,7 | 3.383 |
| M32 | 20 | 186 | 732 | 552 | 188,3 | 1.768 |
| M33 | 23 | 113 | 488 | 337 | 111,1 | 1.399 |
| M34 | 5 | 115 | 487 | 326 | 121,9 | 1.178 |
| M35 | 21 | 259 | 580 | 852 | 146,9 | 5.767 |
| M36 | 10 | 120 | 323 | 560 | 85,3 | 3.556 |
| M37 | 7 | 95 | 180 | 397 | 46,1 | 2.719 |
| M39 | 5 | 50 | 89 | 179 | 24,1 | 1.109 |
| M38 | 47 | 231 | 910 | 554 | 232,5 | 2.821 |

## Uso do plano Max

Anotado ao fechar cada marco, como o app mostra: a janela de 5 horas e a semana.

| data | momento | janela_5h_pct | semana_pct |
|---|---|---|---|
| 2026-10-12 | depois do M4 (revisão do relógio) | 14 | 8 |
| 2026-10-12 | fim do M5 (implementação) | 24 | 9 |
| 2026-10-12 | fim do M6 | 18 | 12 |
| 2026-10-12 | fim do M7 (v0.1.0) | 24 | 12 |
| 2026-10-17 | fim do M8 | 49 | 2 |
| 2026-10-18 | fim do M9 (sem a chamada real) | 36 | 6 |
| 2026-10-19 | fim do M10 e do M11 (janela de 5 h reiniciada antes da leitura) | 15 | 22 |
| 2026-10-19 | fim do M12 (noite |  depois da arena e do plano do M13) | 20 | 29 |
| 2026-10-20 | M13 em curso (fazenda 2: kernel |  gênero |  cenário |  script 2 |  mente |  fita; madrugada) | 83 | 37 |
| 2026-10-20 | M13 em curso (manhã: premissas revistas |  métricas da bíblia 2 §13 |  e2e nos dois mundos |  tela da Boa Vista; semana da Fable a 80%) | 34 | 43 |
| 2026-10-20 | fim do M13 (meio-dia; semana da Fable a 81%) | 36 | 43 |
| 2026-10-20 | fim do M14 (noite; a rodada e a arte numa sessão no Opus; semana da Fable a 88%) | 30 | 48 |
| 2026-10-21 | fim do M15 (noite; o fechamento da v0.2 no Opus; semana da Fable a 88%) | 5 | 51 |
| 2026-10-23 | fim do M16 (noite; a Morada do Sol no Opus; semana da Fable a 88%) | 12 | 57 |
| 2026-10-24 | fim do M17 (madrugada; ver e assistir no Opus; semana da Fable a 88%) | 27 | 59 |
| 2026-10-24 | fim do M18 (tarde; a economia no Opus; semana da Fable a 88%) | 21 | 62 |
| 2026-10-25 | fim do M19 (noite; os controladores e a medição no Opus; semana nova; Fable a 0%) | 10 | 8 |
| 2026-10-26 | fim do M20 (tarde; os ajudantes no Opus; Fable a 0%) | 16 | 17 |
| 2026-11-12 | fim do M21 (noite; a terceira arena no Opus; Fable a 0%) | 15 | 16 |
| 2026-11-14 | fim do M22 (tarde; o fechamento da v0.3 no Opus; Fable a 0%) | 17 | 20 |
| 2026-11-15 | fim do M23 (tarde; o escritório no Opus; semana nova desde 15/nov; Fable a 3%) | 35 | 7 |
| 2026-11-20 | fim do M24 (tarde; o fechamento no Opus; Fable a 14%) | 30 | 40 |
| 2026-11-21 | fim do M25 (noite; a tela retrô |  a luz e o fechamento no Opus; semana nova desde 21/nov; Fable a 0%) | 37 | 0 |
| 2026-11-22 | fim do M26 (noite; o Claude Code e os testes em paralelo; o fechamento no Opus; Fable a 5%) | 46 | 15 |
| 2026-12-04 | fim do M28 (manhã; o fechamento no Opus; a semana renova no sábado às 23:00) | 2 | 22 |

## Créditos de API

As recargas e os saldos das contas que as corridas usam, anotados à mão em
`creditos.csv`: o valor em dólar, o cobrado no cartão em real (com o IOF), o IOF que o
banco devolveu e o saldo depois. O crédito do plano vem com a assinatura e não passa no
cartão. Líquido é o cartão menos o IOF devolvido; R$ por US$ divide o líquido pelos
dólares comprados (na OpenRouter, a taxa da compra entra no real).

| data | provedor | movimento | usd | brl | iof_brl | saldo_usd | nota |
|---|---|---|---|---|---|---|---|
| 2026-10-07 | Anthropic | assinatura |  | 588.42 | 19.93 |  | o plano Max, mensal, renova no dia 7; paga o Claude Code e traz US$ 100 de crédito de API (o de 18/out) |
| 2026-10-18 | Anthropic | plano | 100.00 |  |  | 100.00 | crédito do plano Max, resgatado na Console; vence em 10/11/2026 |
| 2026-10-22 | Anthropic | saldo |  |  |  | 56.39 |  |
| 2026-10-22 | OpenRouter | compra | 50.00 | 284.70 | 9.62 | 50.00 | a primeira carga, para as outras famílias; a data é a do cartão |
| 2026-11-02 | Anthropic | saldo |  |  |  | 28.76 | só o que restava do crédito do plano |
| 2026-11-02 | Anthropic | compra | 30.00 | 174.22 | 5.89 | 58.73 | para o ano do Opus |
| 2026-11-02 | Anthropic | saldo |  |  |  | 23.48 |  |
| 2026-11-02 | OpenRouter | saldo |  |  |  | 39.39 |  |
| 2026-11-02 | OpenRouter | compra | 50.00 | 319.60 | 10.80 | 85.31 | para o ano do Astra; o limite semanal da chave subiu de 50 para 100 |
| 2026-11-03 | OpenRouter | saldo |  |  |  | 57.77 | depois do ano do Astra |
| 2026-11-03 | Anthropic | compra | 100.00 | 588.48 | 19.90 | 118.00 | para o ano do Fable |
| 2026-11-06 | Anthropic | compra | 50.00 | 292.55 | 9.89 |  | a data é a do cartão (a fatura diz 5/nov, em UTC) |
| 2026-11-07 | Anthropic | assinatura |  | 589.17 | 19.92 |  | a renovação do plano Max |
| 2026-11-07 | Anthropic | plano | 100.00 |  |  |  | crédito do plano Max, da renovação de 7/nov; vence em 10/12/2026 |
| 2026-11-08 | Anthropic | saldo |  |  |  | 195.07 | 97,44 comprados e 97,62 do crédito do plano, com a rodada do procedimento rodando |
| 2026-11-22 | OpenRouter | saldo |  |  |  | 69.67 | informado pelo usuário em 22/nov, à noite, antes do M27 |
| 2026-11-22 | Anthropic | saldo |  |  |  | 72.97 | na Claude Platform, informado pelo usuário em 22/nov, à noite, depois do M26 e do bloco das telas |
| 2026-11-28 | OpenRouter | saldo |  |  |  | -0.04 | informado pelo usuário: zerou no laço de 24/nov (US$ 30,4 do GPT-6.2 Astra no painel); o 69,67 de 22/nov era, ao que tudo indica, o que restava do limite semanal da chave (100), e não o saldo |
| 2026-11-28 | OpenRouter | compra | 50.00 | 326.67 | 11.05 | 49.96 | a recarga da tarde, depois do laço; a data é a do histórico da OpenRouter; o valor no cartão informado pelo usuário em 5/dez |
| 2026-12-04 | Anthropic | saldo |  |  |  | 18.07 | na Claude Platform, informado pelo usuário em 4/dez, no fechamento do M28; o saldo é dividido com outro projeto do usuário, com outra chave, desde 14/nov: nos últimos 30 dias, o Console marca US$ 80,98 na chave do Campsverso e US$ 98,40 na do outro projeto |
| 2026-12-04 | OpenRouter | saldo |  |  |  | 48.88 | informado pelo usuário em 4/dez, no fechamento do M28 |

| Provedor | Entrou (US$) | No cartão (R$) | IOF devolvido (R$) | Líquido (R$) | R$ por US$ | Último saldo (US$) | Gasto (US$) |
|---|---|---|---|---|---|---|---|
| Anthropic | 380,00 | 1.055,25 | 35,68 | 1.019,57 | 5,66 | 18,07 | 361,93 |
| OpenRouter | 150,00 | 930,97 | 31,47 | 899,50 | 6,00 | 48,88 | 101,12 |
| Total | 530,00 | 1.986,22 | 67,15 | 1.919,07 | 5,82 | 66,95 | 463,05 |

A assinatura do plano, que paga o Claude Code e fica fora da conta da API: 2 pagamentos,
R$ 1.177,59 no cartão, R$ 39,85 de IOF devolvido, R$ 1.137,74 líquidos.
