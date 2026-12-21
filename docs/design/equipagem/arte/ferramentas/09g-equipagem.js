// =====================================================================
// A equipagem (21/12, o M38): o Rafael e a Mei, os dois devs novos, e o mapa de 32 x 16.
// As folhas que já existiam não mudam: este arquivo só acrescenta.
// O id `mei` é o da dev, como no projeto; a Mei da biblioteca de amostras (29/11) passou a `mei_r2`.
// =====================================================================
const RECEITAS_M38 = {
  // --- o Rafael: no lugar do Kenji; programa com a OpenAI e planeja
  rafael: { nome: 'Rafael', descricao: 'cabelo preto curto, barba curta, óculos de armação fina, camisa azul-clara de mangas dobradas, relógio, calça marrom e tênis escuro',
    pele: ['pele', 'peleSomb', 'cabCl'], cabelo: ['grafite', 'grafiteEsc', 'escuro'], penteado: 'curto', barba: 'curta', oculos: true,
    tronco: ['ceuCl', 'ceu', 'azulCl'], camisaSocial: true, mangaDobrada: true, relogio: true,
    calca: ['begeSomb', 'begeEsc', 'madMEsc'], cinto: 'madMEsc', fivela: 'cinzaCl', sapato: ['grafiteEsc', 'escuro'], anims: TODAS },
  // como o briefing pediu: a calça cáqui, igual à do gerente
  rafael_briefing: { nome: 'Rafael', descricao: 'como no briefing: camisa azul-clara, calça cáqui e tênis escuro',
    pele: ['pele', 'peleSomb', 'cabCl'], cabelo: ['grafite', 'grafiteEsc', 'escuro'], penteado: 'curto', barba: 'curta', oculos: true,
    tronco: ['ceuCl', 'ceu', 'azulCl'], camisaSocial: true, mangaDobrada: true,
    calca: ['creme', 'bege', 'begeSomb'], cinto: 'madMEsc', fivela: 'cinzaCl', sapato: ['grafiteEsc', 'escuro'], anims: TODAS },
  // --- a Mei: a dev nova; programa com a DeepSeek os pedidos pequenos e os consertos
  mei: { nome: 'Mei', descricao: 'cabelo preto liso na altura do ombro, com franja, jaqueta coral aberta sobre a camiseta branca, fones creme no pescoço, jeans escuro e tênis branco',
    pele: PELE, cabelo: ['grafite', 'grafiteEsc', 'escuro'], penteado: 'ombro', cilios: true, boca: 'verm',
    tronco: ['vermCl', 'verm', 'vermEsc'], paleto: true, jaqueta: true, camisa: ['branco', 'cremeCl', 'creme'], fone: ['cremeCl', 'creme', 'begeSomb'],
    calca: ['marCl', 'mar', 'marEsc'], sapato: ['branco', 'cinzaCl'], corpo: 'cintura', anims: TODAS },
  // como o briefing pediu: o moletom verde com os fones, que é a roupa do Tiago
  mei_briefing: { nome: 'Mei', descricao: 'como no briefing: moletom verde com o capuz para trás, fones no pescoço, jeans escuro e tênis branco',
    pele: PELE, cabelo: ['grafite', 'grafiteEsc', 'escuro'], penteado: 'ombro', cilios: true, boca: 'verm',
    tronco: ['verde', 'verdeEsc', 'grafiteEsc'], moletom: true, fone: ['cremeCl', 'creme', 'begeSomb'],
    calca: ['marCl', 'mar', 'marEsc'], sapato: ['branco', 'cinzaCl'], corpo: 'cintura', anims: TODAS },
  // a alternativa: o moletom do briefing, em coral
  mei_moletom: { nome: 'Mei', descricao: 'a alternativa: o moletom do briefing em coral, fones creme, jeans escuro e tênis branco',
    pele: PELE, cabelo: ['grafite', 'grafiteEsc', 'escuro'], penteado: 'ombro', cilios: true, boca: 'verm',
    tronco: ['vermCl', 'verm', 'vermEsc'], moletom: true, fone: ['cremeCl', 'creme', 'begeSomb'],
    calca: ['marCl', 'mar', 'marEsc'], sapato: ['branco', 'cinzaCl'], corpo: 'cintura', anims: TODAS },
};
Object.assign(PERSONAGENS, RECEITAS_M38);

// As folhas novas: o mesmo mapa da Lívia (64 x 64, 8 colunas, 29 linhas, o pé em 32, 64).
const RETRATOS_M38 = [...RETRATOS, 'rafael', 'mei'];
FOLHAS.push(
  folhaPersonagem('rafael'),
  folhaPersonagem('mei'),
  // os retratos com as duas colunas novas no fim: as nove primeiras são as de sempre, pixel por pixel
  { nome: 'retratos_m38', grupo: 'retratos', q: [RETRATO, RETRATO], col: RETRATOS_M38.length, lin: 2, pegada: null, ancora: [20, 40], camada: 'interface',
    quadros: RETRATOS_M38,
    nota: 'o busto de cada personagem, de frente, para os chips e a conversa da tela: uma coluna por personagem, a linha 0 parada e a 1 piscando; sem fundo (o chip põe a cor)',
    desenha: (c, l) => c < RETRATOS_M38.length ? retrato(RETRATOS_M38[c], l === 1) : null,
    extra: () => ({ retratos: Object.fromEntries(RETRATOS_M38.map((id, i) => [id, [i, 0]])), linhas: ['parado', 'piscando'] }) },
);

// =====================================================================
// O mapa de 32 x 16 (a variante `fos` do projeto, ADR-0107) e a proposta arrumada.
// Os dois usam os blocos do editor de mapas; a proposta mantém as salas, as paredes e a porta.
// =====================================================================
if (!BLOCOS.livre) BLOCOS.livre = v => ({ L: 1, A: 1, pecas: [], ...v });

// a bandeirola do cubículo: a cor de quem senta ali, para reconhecer a mesa de longe (e a cinza, da mesa livre)
const PLACA_MESA = { tiago: ['verdeCl', 'verde', 'verdeEsc'], rafael: ['ceuCl', 'ceu', 'azulCl'], livia: ['amareloCl', 'amarelo', 'madCl'], mei: ['vermCl', 'verm', 'vermEsc'], livre: ['cinzaCl', 'cinza', 'cinzaEsc'] };
function placaMesa(id) {
  const [c, b, e] = PLACA_MESA[id], s = new Spr(16, 16);
  s.vl(3, 2, 14, 'grafiteEsc').p(3, 1, 'cinzaCl');                               // a haste
  s.r(4, 2, 9, 7, b).hl(4, 12, 2, c).vl(4, 2, 8, c).hl(5, 12, 8, e).vl(12, 3, 8, e);  // o pano
  if (id === 'livre') s.hl(6, 10, 5, 'cinzaEsc'); else s.r(6, 4, 2, 2, 'branco').hl(9, 10, 4, 'branco').hl(9, 10, 6, e);
  return s.contorno();
}
FOLHAS.push({ nome: 'placa_mesa', grupo: 'o projeto', q: [16, 16], col: Object.keys(PLACA_MESA).length, lin: 1, pegada: null, ancora: [8, 16], camada: 'normal',
  quadros: Object.keys(PLACA_MESA), nota: 'a bandeirola do cubículo, presa na divisória, à esquerda da mesa: a cor de quem senta ali (o Tiago, o Rafael, a Lívia, a Mei) e a cinza, da mesa livre; a tela escolhe o quadro pelo dono da mesa',
  desenha: c => placaMesa(Object.keys(PLACA_MESA)[c]) });

// as bancadas da oficina com os robôs que se escolhe; só entram na lista ao desenhar as amostras
function bancadasDaOficina() {
  if (FOLHAS.some(f => f.nome === 'banc_a')) return;
  const banc = (nome, robos) => FOLHAS.push({ nome, grupo: 'amostra', q: [96, 64], col: 1, lin: 1, pegada: [3, 1], ancora: [48, 64], camada: 'normal', quadros: ['x'],
    desenha: () => { const s = quadro('bancada', 1).clone(); robos.forEach((r, k) => r && s.cola(quadro('robo_' + r, 0, MAPA_ROBO.parado[0]), k * 32, 10)); return s; } });
  banc('banc_a', ['testador', 'briefing', 'publicador']); banc('banc_b', ['revisor', null, null]);
  // a bandeirola no alto da divisória: o mesmo desenho, num quadro alto, só para pôr no mapa das amostras
  FOLHAS.push({ nome: 'placa_mesa_alta', grupo: 'amostra', q: [16, 64], col: Object.keys(PLACA_MESA).length, lin: 1, pegada: null, ancora: [8, 64], camada: 'normal', quadros: Object.keys(PLACA_MESA),
    desenha: c => { const s = new Spr(16, 64); s.cola(placaMesa(Object.keys(PLACA_MESA)[c]), 0, 4); return s; } });
  FOLHAS.push({ nome: 'banc_ilha', grupo: 'amostra', q: [96, 64], col: 1, lin: 1, pegada: [3, 1], ancora: [48, 64], camada: 'normal', quadros: ['x'],
    desenha: () => { const s = quadro('bancada', 0).clone(); for (let y = 0; y < 40; y++) for (let x = 0; x < s.w; x++) s.px[y * s.w + x] = null; return s.hl(1, 94, 40, 'contorno'); } });
}

// os seis cubículos: l2 é a linha (no bloco) da divisória da segunda fileira; telas: o quadro da mesa de cada um
// (null: o lugar fica sem mesa, e a divisória ao lado dele encolhe para uma casa, para ele não ficar fechado)
function cubiculosM38(l2, telas, placas) {
  const pecas = [], baixa = [];
  [1, l2].forEach((l0, fila) => { baixa.push({ h: [l0, 0, 11] });
    [3, 7, 11].forEach((c, j) => baixa.push({ v: [c, l0 + 1, telas[fila * 3 + j] === null ? l0 + 1 : l0 + 2] })); });
  telas.forEach((t, i) => { const c = (i % 3) * 4, l = i < 3 ? 2 : l2 + 1;
    if (t === null) return;
    pecas.push(['mesa_dev', t, c, l, 3], ['cadeira', 2, c + 1, l + 1]);
    if (placas && placas[i]) pecas.push(['placa_mesa_alta', Object.keys(PLACA_MESA).indexOf(placas[i]), c, l - 1, 1, 3, -4]); });
  return { tipo: 'livre', c: 1, l: 2, v: { pecas, baixa, luz: [0, 1, 2].flatMap(k => [[4 * k + 1.5, 2.4], [4 * k + 1.5, l2 + 1.4]]) } };
}
const salaReuniaoM38 = { tipo: 'livre', c: 19, l: 2, v: { L: 4, A: 4, alta: [{ v: [-1, 0, 4] }, { v: [4, 0, 4] }, { h: [4, -1, 4] }], portas: [[1, 4, 'alta']], parede: [['tela_projecao', 5, 1]],
  pecas: [['mesa_reuniao', 3, 1, 1, 2], ['cadeira_copa_costas', 0, 1, 2, 1, 2], ['cadeira_copa_costas', 0, 2, 2, 1, 2], ['cadeira_lado', 0, 0, 1, 1, 0], ['cadeira_lado', 1, 3, 1, 1, 0], ['flipchart', 1, 3, 0]], luz: [[2, 1.5]] } };
const salaFosM38 = e => ({ tipo: 'livre', c: 24, l: 2, v: { L: 7, A: 4, piso: ['piso', 1], alta: [{ h: [4, 0, 6] }], portas: [[5, 4, 'alta']], tapete: { c0: 1, c1: 4, l0: 2, l1: 3 },
  pecas: [['fichario', 0, 0, 0], ['ora_fitas', 0, 1, 0], ['ora_mainframe', e, 2, 0, 2], ['ora_impressora', e, 4, 0], ['fichario', 1, 5, 0], ['estante', 3, 6, 0], ['planta', 1, 0, 3], ['cadeira_lado', 1, 6, 2, 1, 0]], luz: [[3.5, 1.6]] } });
const oficinaM38 = [
  { tipo: 'livre', c: 15, l: 8, v: { baixa: [{ h: [0, 0, 8] }, { v: [0, 0, 4] }, { v: [8, 0, 4] }], portas: [[1, 0, 'baixa']],
    pecas: [['banc_a', 0, 2, 1, 3], ['banc_b', 0, 5, 1, 3], ['banc_ilha', 0, 5, 3, 3], ['lixeira', 0, 1, 3]], luz: [[4, 2]] } },
  { tipo: 'livre', c: 16, l: 9, v: { L: 7, A: 3, piso: ['piso', 4], pecas: [] } },
];
const copaM38 = { tipo: 'livre', c: 24, l: 8, v: { baixa: [{ h: [0, 0, 6] }], portas: [[0, 0, 'baixa']],
  pecas: [['maquina_cafe', 0, 1, 1], ['balcao_copa', 0, 2, 1, 3], ['geladeira', 0, 5, 1], ['lixeira', 0, 6, 1], ['mesa_copa', 0, 1, 3], ['mesa_copa', 0, 5, 3],
    ['cadeira_lado', 0, 0, 3, 1, 0], ['cadeira_lado', 1, 2, 3, 1, 0], ['cadeira_lado', 0, 4, 3, 1, 0], ['cadeira_lado', 1, 6, 3, 1, 0]], luz: [[3.5, 2]] } };
const BASE_M38 = { L: 32, A: 16, porta: 13, piso: 'azul', parede: 'creme', vista: 'sp', quadro: 5, relogio: 15, janelas: [[1, 3], [10, 5]], banheiros: [1] };

// A · como está no projeto (cartridges/office_campsverso/.../maps/fos.tmj): as mesas de sempre, a do Kenji e três livres
const MAPA_FOS = (telas = [0, 2, 0, 0, 0, 2]) => ({ ...BASE_M38, vasos: [[14, 2, 1], [14, 11, 0], [27, 11, 2]], luzes: [[13.5, 10.6], [6, 11]], blocos: [
  cubiculosM38(5, telas),
  { tipo: 'livre', c: 15, l: 2, v: { tapete: { c0: 0, c1: 2, l0: 1, l1: 3 }, pecas: [['movel_tv_pequeno', 2, 1, 0, 2, 1, -16], ['sofa_dois', 0, 1, 2, 2, 2], ['mesinha_abajur', 0, 0, 2]], luz: [[1.5, 2]] } },
  salaReuniaoM38, salaFosM38(0), ...oficinaM38, copaM38,
  { tipo: 'livre', c: 13, l: 2, v: { pecas: [['arquivo', 0, 0, 2, 1, 1, -18], ['arquivo', 0, 0, 6, 1, 1, -18]] } },
  { tipo: 'livre', c: 24, l: 7, v: { pecas: [['bebedouro', 0, 6, 0]] } },
] });

// B · a proposta: as mesmas salas e paredes. O que muda:
//  1. o corredor central: a segunda fileira de cubículos desce uma casa, e a linha 7 fica livre de ponta a ponta;
//  2. os quatro devs no bloco da direita (o Tiago e a Mei em cima, o Rafael e a Lívia embaixo), com a bandeirola de cada um;
//  3. a sala de TV alinhada (a TV em cima do sofá) e com dois pufes; 4. um vaso na ponta do corredor, do lado oposto ao bebedouro;
//  5. o canto do arquivo: a mesa de baixo à esquerda, que ficaria fechada pelo banheiro, dá lugar aos dois arquivos e a uma estante,
//     e o caminho da porta fica livre; ficam cinco mesas, quatro com dono e uma livre. O resto fica onde está.
const MAPA_EQUIPAGEM = (telas = [0, 2, 3, null, 1, 5]) => ({ ...BASE_M38, vasos: [[14, 2, 1], [14, 11, 0], [27, 11, 2], [1, 7, 1]], luzes: [[13.5, 10.4], [6, 6.6], [20, 7], [27, 7]], blocos: [
  cubiculosM38(6, telas, ['livre', 'tiago', 'mei', null, 'rafael', 'livia']),
  { tipo: 'livre', c: 15, l: 2, v: { tapete: { c0: 0, c1: 2, l0: 1, l1: 3 }, pecas: [['movel_tv_pequeno', 2, 1, 0, 2, 1], ['sofa_dois', 0, 1, 2, 2, 2], ['mesinha_abajur', 0, 0, 2], ['puff', 0, 0, 3], ['puff', 2, 2, 3]], luz: [[1.5, 2]] } },
  salaReuniaoM38, salaFosM38(0), ...oficinaM38, copaM38,
  { tipo: 'livre', c: 1, l: 9, v: { pecas: [['arquivo', 1, 0, 0], ['arquivo', 2, 1, 0], ['estante', 1, 2, 0]], luz: [[1.5, 1]] } },
  { tipo: 'livre', c: 24, l: 7, v: { pecas: [['bebedouro', 0, 6, 0]] } },
] });

// os caminhos: da porta até cada lugar que se usa, sem atravessar móvel nem divisória (a mesma conta da planta do M36)
function confereMapa(M, alvos) {
  const ocup = new Set(), k = (c, l) => c + ',' + l, AW = M.A - 4;
  for (let c = 0; c < M.L; c++) { for (const l of [0, 1]) ocup.add(k(c, l)); for (const l of [AW, AW + 1]) if (c !== M.porta) ocup.add(k(c, l)); }
  for (let l = 0; l < AW; l++) { ocup.add(k(0, l)); ocup.add(k(M.L - 1, l)); }
  for (const c of M.banheiros || []) for (let i = 0; i < 4; i++) ocup.add(k(c + i, AW - 1));
  const portas = new Set();
  for (const b of M.blocos) { const d = BLOCOS[b.tipo](b.v || {});
    for (const [c, l] of celulasDe([...(d.baixa || []), ...(d.alta || [])])) ocup.add(k(b.c + c, b.l + l));
    for (const [c, l] of d.portas || []) portas.add(k(b.c + c, b.l + l));
    for (const [f, , c, l, larg = 1] of d.pecas) if (!f.startsWith('cadeira') && f !== 'placa_mesa' && f !== 'puff') for (let i = 0; i < larg; i++) ocup.add(k(b.c + c + i, b.l + l)); }
  for (const [c, l] of M.vasos) ocup.add(k(c, l));
  portas.forEach(x => ocup.delete(x));
  const dist = new Map([[k(M.porta, AW + 2), 0]]), fila = [[M.porta, AW + 2]];
  while (fila.length) { const [c, l] = fila.shift(); for (const [dc, dl] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const x = c + dc, y = l + dl, q = k(x, y);
    if (x < 0 || y < 0 || x >= M.L || y >= M.A || ocup.has(q) || dist.has(q)) continue; dist.set(q, dist.get(k(c, l)) + 1); fila.push([x, y]); } }
  const presos = []; for (let l = 2; l < AW; l++) for (let c = 1; c < M.L - 1; c++) if (!ocup.has(k(c, l)) && !dist.has(k(c, l))) presos.push([c, l]);
  return { alvos: Object.fromEntries(Object.entries(alvos).map(([n, [c, l]]) => [n, dist.get(k(c, l)) ?? 'SEM CAMINHO'])), presos };
}

function amostrasEquipagem() {
  bancadasDaOficina();
  const url = cv => cv.toDataURL('image/png'), r = { mapa: {}, corpo: {}, retrato: {}, folha: {}, confere: {} };
  const sentar = (id, c, l, f = 1) => [id, c, l, 'digitando', 0, f];
  // A: como está, com o elenco do mundo 06 chegando (as mesas dos dois ainda não estão escolhidas)
  const A = MAPA_FOS([0, 2, 0, 0, 0, 3]);
  r.mapa.projeto = url(quadroMapa({ ...A, pessoas: [sentar('tiago', 6, 5), sentar('livia', 10, 9, 3), ['rafael', 13, 10, 'parado', 0], ['mei', 14, 9, 'parado', 0], ['gerente_blazer', 14, 6, 'parado', 2], ['vigia', 15, 14, 'parado', 2]] }));
  // B: a proposta, num dia de trabalho
  const B = MAPA_EQUIPAGEM(), genteB = [sentar('tiago', 6, 5), sentar('mei', 10, 5, 2), sentar('rafael', 6, 10, 0), sentar('livia', 10, 10, 3), ['gerente_blazer', 14, 7, 'parado', 2], ['vigia', 15, 14, 'parado', 2]];
  r.mapa.proposta = url(quadroMapa({ ...B, pessoas: genteB }));
  r.mapa.proposta_noite = url(quadroMapa({ ...MAPA_EQUIPAGEM([0, 0, 0, null, 0, 0]), pessoas: [['vigia', 20, 7, 'andar', 1, 2]] }, { noite: true, luz: 'escuro', lanterna: [20 * T + 4, 7 * T + 8] }));
  r.mapa.proposta_luzes = url(quadroMapa({ ...MAPA_EQUIPAGEM([0, 2, 0, null, 1, 0]), pessoas: [sentar('tiago', 6, 5), sentar('rafael', 6, 10, 0), ['vigia', 15, 14, 'parado', 2]] }, { noite: true, luz: 'luzes' }));
  // B na reunião: os quatro na sala, o gerente de pé
  r.mapa.proposta_reuniao = url(quadroMapa({ ...MAPA_EQUIPAGEM([0, 0, 0, null, 0, 0]), pessoas: [['mei', 19, 3, 'sentado', 3], ['livia', 22, 3, 'sentado', 1], ['tiago', 20, 4, 'sentado', 0], ['rafael', 21, 4, 'sentado', 0],
    ['gerente_blazer', 19, 2, 'parado', 2], ['vigia', 15, 14, 'parado', 2]] }));
  // B na pausa: o sofá, os pufes e a copa
  r.mapa.proposta_pausa = url(quadroMapa({ ...MAPA_EQUIPAGEM([0, 0, 0, null, 0, 5]), pessoas: [['tiago', 16, 4, 'sofa_jogar', 0, 1], ['mei', 17, 4, 'sofa_jogar', 0, 2], ['rafael', 24, 11, 'comer', 3, 1], sentar('livia', 10, 10, 3),
    ['gerente_blazer', 28, 10, 'beber', 2, 1], ['vigia', 15, 14, 'parado', 2]] }));
  const alvos = { tiago: [6, 5], mei: [10, 5], reuniao: [20, 4], quadro: [6, 2], fos: [30, 4], oficina: [18, 10], copa: [27, 10], bebedouro: [29, 7], tv: [16, 5] };
  r.confere.projeto = confereMapa(A, { ...alvos, mesa_kenji: [6, 9], livia: [10, 9], mesa_livre_1: [2, 5], mesa_livre_2: [2, 9], mesa_livre_3: [10, 5] });
  r.confere.proposta = confereMapa(B, { ...alvos, rafael: [6, 10], livia: [10, 10], mesa_livre: [2, 5], arquivo: [2, 10], puff_1: [15, 5], puff_2: [17, 5] });
  // o elenco: de pé nas três vistas, andando, sentado e o retrato; e as alternativas do provador
  const cvDe = (spr, k = 1) => { const c = document.createElement('canvas'); c.width = spr.w * k; c.height = spr.h * k; const x = c.getContext('2d'); x.imageSmoothingEnabled = false; x.drawImage(spr.canvas(), 0, 0, c.width, c.height); return c; };
  for (const id of ['tiago', 'rafael', 'livia', 'mei', 'kenji', 'gerente_blazer', 'vigia', 'rafael_briefing', 'mei_briefing', 'mei_moletom']) {
    for (const [nome, anim, dir, f] of [['frente', 'parado', 2, 0], ['lado', 'parado', 1, 0], ['costas', 'parado', 0, 0], ['andar', 'andar', 2, 2], ['andar_lado', 'andar', 1, 1], ['mesa', 'digitando', 0, 0], ['sentado', 'sentado', 1, 0], ['beber', 'beber', 2, 1], ['carregar', 'carregar', 1, 2]]) {
      const e = humano(id, anim, dir, f); if (e) r.corpo[id + '-' + nome] = url(cvDe(e));
    }
    r.retrato[id] = url(cvDe(retrato(id, false))); r.retrato[id + '-pisca'] = url(cvDe(retrato(id, true)));
  }
  for (const nome of ['rafael', 'mei', 'retratos_m38', 'placa_mesa']) r.folha[nome] = url(montaFolha(FOLHAS.find(f => f.nome === nome)));
  return r;
}
window.amostrasEquipagem = amostrasEquipagem;
