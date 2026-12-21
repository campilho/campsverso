# Briefing de arte — o elenco novo: o Rafael e a Mei (o M38)

**Para a sessão de desenho do Claude Design.** O escritório passa a ter quatro devs, um por laboratório (`docs/planos/m38-a-equipagem.md`, ADR-0110). Entram dois personagens. A folha de cada um segue a da Lívia, que veio da mesma sessão no M28.

## 1. Quem são

**O Rafael** entra no lugar do Kenji, que sai do escritório com a história dele.
- **No trabalho:** programa com a OpenAI e planeja os projetos. É quem lê os desenhos dos colegas e divide o trabalho.
- **O jeito:** calmo, organizado, de caderno na mão. Fala pouco e pergunta bem.
- **A aparência (proposta):** uns 35 anos, pele morena, cabelo preto curto, barba curta e bem aparada, óculos de armação fina. Camisa de botão azul-clara, manga dobrada, calça cáqui e tênis escuro.

**A Mei** é a dev nova, chinesa, que mora em São Paulo.
- **No trabalho:** programa com a DeepSeek e pega os pedidos pequenos e os consertos. É rápida e não larga um defeito até achar a causa.
- **O jeito:** prática e direta, de bom humor. Uma dev como os outros, descrita pelo trabalho: **sem caricatura nenhuma** (nada de roupa típica, coque com palitos, leque ou sotaque escrito).
- **A aparência (proposta):** uns 28 anos, cabelo preto liso na altura do ombro, franja. Moletom verde-oliva com o capuz para trás, calça jeans escura e tênis branco. Fones de ouvido grandes no pescoço.

**Os dois ao lado dos outros:** o Tiago e a Lívia não mudam. As cores das roupas dos quatro devem ser diferentes entre si, para a pessoa reconhecer cada um de longe na sala: o Tiago e a Lívia já usam as delas, então o azul-claro e o verde-oliva são uma proposta, e o desenho pode trocar.

## 2. O que entregar

**Duas folhas, `rafael.png` e `mei.png`,** no formato da `livia.png`:
- quadros de 64 × 64, 8 colunas e 29 linhas (512 × 1856 px), com a âncora nos pés (32, 64);
- as mesmas animações e nas mesmas linhas: andar, parado, usar, sentado, digitando, beber, comer, carregar e as que a Lívia tem depois delas;
- a paleta do escritório (`docs/design/escritorio-arte/folhas/metadados.json`), sem cores novas, se der.

**Os retratos:** duas colunas novas na `retratos.png` (o busto de frente, 40 × 40, a linha 0 parada e a 1 piscando, sem fundo), com os ids `rafael` e `mei`.

**A entrada nos metadados:** as duas folhas e as duas colunas dos retratos no `metadados.json`, no mesmo formato da Lívia.

## 3. O que não muda

- **O Kenji continua na pasta,** na folha e nos retratos: os mundos 03 a 05 ainda o mostram.
- **Os móveis e o mapa não mudam.** O mapa `fos` já tem seis mesas; o Rafael e a Mei usam duas das três livres.

## 4. Enquanto a arte não chega

O mundo 06 sobe com folhas que já estão guardadas na pasta, só para segurar o lugar: o Rafael com a do senhor de terno (`gerente.png`), e a Mei com a da Dandara (`dandara.png`). Quando as folhas novas chegarem, elas entram pelo `make` da arte do escritório, como a da Lívia entrou.
