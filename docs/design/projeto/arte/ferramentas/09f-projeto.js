// =====================================================================
// O projeto (19/12): o que o escritório mostra quando toca um projeto, e não só pedidos soltos.
// Na parede: o placar do projeto (quantas tarefas feitas, de quantas, e a luz do estado) e a placa
// das rodadas, na sala de reunião (toda reunião tem rodadas e tem fim). Sobre as pessoas: o balão da
// lista (o que o dev está fazendo, na lista dele) e a vez de falar. E o ícone do projeto, para a tela.
// Peças novas; nada de antes muda. Servem a qualquer cartucho: pesquisa, estúdio.
// =====================================================================

// ---- o placar do projeto (32 × 64, na parede do fundo): dois mostradores de cartões que viram, como
// num placar antigo (as feitas em cima, o total embaixo), o fio do progresso e a luz do estado.
// A folha sai com os cartões em branco: a tela escreve os números com a folha placar_digitos.
const PLACAR_ESTADOS = ['planejando', 'andando', 'esperando', 'travado', 'pausado', 'pronto'];
const PLACAR = { feitas: [8, 14], total: [8, 30], digito: [6, 10], passo: 10, fio: { x: 6, y: 44, largura: 20, altura: 3 }, luz: [13, 7] };
function placarDigito(n, cor = 'escuro') {
  const t = new Spr(3, 5); digito(t, n, 0, 0, cor);
  return ampliado(t, 2);
}
function placarProjeto(e, feitas = null, total = null) {
  const s = new Spr(32, 64), nome = PLACAR_ESTADOS[e];
  s.hl(5, 28, 51, 'begeSomb').vl(29, 8, 51, 'begeSomb');                                   // a sombra na parede
  const p = new Spr(32, 64);
  p.r(3, 4, 26, 46, 'grafiteEsc').hl(3, 28, 4, 'grafite').vl(3, 4, 49, 'grafite').hl(3, 28, 49, 'escuro').vl(28, 4, 49, 'escuro');
  // a luz do estado, no alto
  const luz = { planejando: 'ledCiano', andando: 'telaTexto', esperando: 'ledAmbar', travado: 'ledVerm', pausado: 'ledAmbar', pronto: 'telaBrilho' }[nome];
  p.r(12, 6, 8, 5, 'escuro').r(13, 7, 6, 3, luz);
  if (nome === 'pausado') p.r(15, 7, 2, 3, 'escuro');                                       // as duas barras da pausa
  if (nome === 'pronto') p.r(13, 7, 6, 3, 'telaTexto').hl(14, 17, 8, 'telaBrilho');
  // os dois mostradores: dois cartões brancos em cada um, com a dobradiça no meio
  for (const [x, y] of [PLACAR.feitas, PLACAR.total]) {
    p.r(x - 2, y - 2, 20, 14, 'escuro');
    for (const dx of [0, PLACAR.passo]) p.r(x - 1 + dx, y - 1, 8, 12, y === PLACAR.total[1] ? 'cinzaCl' : 'branco');
  }
  // o fio do progresso
  const F = PLACAR.fio; p.r(F.x, F.y, F.largura, F.altura, 'escuro');
  if (feitas != null && total) {
    const cheio = Math.round(F.largura * feitas / total), cor = nome === 'travado' ? 'ledVerm' : nome === 'pausado' || nome === 'esperando' ? 'ledAmbar' : 'telaTexto';
    if (cheio) p.r(F.x, F.y, cheio, F.altura, cor);
    const dois = n => [Math.floor(n / 10) % 10, n % 10];
    for (const [[x, y], n] of [[PLACAR.feitas, feitas], [PLACAR.total, total]]) dois(n).forEach((d, i) => p.cola(placarDigito(d), x + i * PLACAR.passo, y));
  }
  for (const [x, y] of [PLACAR.feitas, PLACAR.total]) p.hl(x - 1, x + 16, y + 5, feitas != null ? 'cinza' : 'cinzaCl').r(x + 7, y - 1, 2, 12, 'escuro');   // a dobradiça e o vão
  p.contorno();
  return s.cola(p);
}

// ---- a placa das rodadas (32 × 64, na parede da sala de reunião): três luzes, uma por rodada, e o fio
// do tempo de quem fala. Apagada, não há reunião. A última rodada acende vermelha: a reunião tem fim.
const RODADAS_QUADROS = ['sem reunião', 'rodada 1', 'rodada 2', 'rodada 3, a última', 'encerrada'];
function placaRodadas(f) {
  const s = new Spr(32, 64), p = new Spr(32, 64);
  s.hl(7, 26, 35, 'begeSomb').vl(27, 14, 35, 'begeSomb');
  p.r(5, 12, 22, 22, 'grafiteEsc').hl(5, 26, 12, 'grafite').hl(5, 26, 33, 'escuro');
  for (let k = 0; k < 3; k++) {
    const x = 8 + k * 6, acesa = f >= 1 && f <= 3 && k < f, cor = f === 4 ? 'telaTexto' : !acesa ? 'grafite' : k === 2 ? 'ledVerm' : 'ledAmbar';
    p.r(x, 16, 4, 4, cor).apaga(x, 16).apaga(x + 3, 16).apaga(x, 19).apaga(x + 3, 19);
    p.p(x, 16, 'grafiteEsc').p(x + 3, 16, 'grafiteEsc').p(x, 19, 'grafiteEsc').p(x + 3, 19, 'grafiteEsc');
    if (acesa || f === 4) p.p(x + 1, 17, f === 4 ? 'telaBrilho' : 'amareloCl');
  }
  p.r(8, 25, 16, 3, 'escuro');
  if (f >= 1 && f <= 3) p.r(8, 25, [10, 6, 12][f - 1], 3, 'ledCiano');                      // o tempo de quem fala
  if (f === 4) p.r(8, 25, 16, 3, 'telaTexto');
  p.contorno();
  return s.cola(p);
}

// ---- o balão da lista (24 × 24, âncora (12, 24)): o balão de ação com a lista do dev no miolo.
// Três linhas: as feitas com o visto verde, a de agora em âmbar. O fio de baixo é o progresso da tarefa.
const LISTA_QUADROS = ['fazendo', 'esperando', 'travado', 'pronto', 'planejando'];
function balaoLista(f) {
  const s = balaoAcao(), nome = LISTA_QUADROS[f];
  const linha = (y, caixa, risco, n = 8) => { s.r(5, y, 3, 3, caixa); s.hl(10, 10 + n, y + 1, risco); };
  if (nome === 'fazendo') { linha(3, 'verde', 'cinzaCl'); linha(8, 'verde', 'cinzaCl', 6); linha(13, 'amarelo', 'grafite'); s.r(4, 17, 10, 2, 'verde').r(14, 17, 6, 2, 'cinzaCl'); }
  if (nome === 'esperando') { linha(3, 'verde', 'cinzaCl'); linha(8, 'cinzaCl', 'cinzaCl', 6); linha(13, 'cinzaCl', 'cinzaCl'); for (const x of [13, 16, 19]) s.r(x, 8, 2, 2, 'amarelo'); s.r(4, 17, 5, 2, 'verde').r(9, 17, 11, 2, 'cinzaCl'); }
  if (nome === 'travado') { linha(3, 'verde', 'cinzaCl'); linha(8, 'verm', 'grafite', 4); linha(13, 'cinzaCl', 'cinzaCl'); s.r(17, 3, 3, 9, 'verm').r(17, 13, 3, 3, 'verm').hl(17, 19, 3, 'vermCl'); s.r(4, 17, 8, 2, 'verm').r(12, 17, 8, 2, 'cinzaCl'); }
  if (nome === 'pronto') { linha(3, 'verde', 'cinzaCl'); linha(8, 'verde', 'cinzaCl', 6); linha(13, 'verde', 'cinzaCl'); s.r(4, 17, 16, 2, 'verde'); }
  if (nome === 'planejando') { linha(3, 'azulCl', 'azul'); linha(8, 'azulCl', 'azul', 6); s.r(5, 13, 3, 3, 'cinzaCl'); s.linha(12, 15, 18, 9, 'amarelo', 2).p(11, 16, 'escuro').r(18, 8, 2, 2, 'vermCl'); s.r(4, 17, 16, 2, 'cinzaCl'); }
  return s;
}

// ---- a vez (16 × 16, âncora (8, 16)): o triângulo sobre quem está com a palavra na reunião; dois quadros
function vez(f) {
  const s = new Spr(16, 16), y0 = 5 + (f ? 1 : 0);
  for (let k = 0; k < 5; k++) s.hl(3 + k, 12 - k, y0 + k, k === 0 ? 'amareloCl' : 'amarelo');
  return s.contorno();
}

// ---- o ícone do projeto (16 × 16): a prancheta com os vistos, para a tela e o telefone
function iconeProjeto() {
  const s = new Spr(16, 16);
  s.r(2, 2, 12, 13, 'mad').vl(13, 3, 14, 'madEsc').hl(2, 13, 14, 'madEsc');
  s.r(3, 3, 10, 11, 'branco');
  s.r(5, 1, 6, 3, 'cinza').hl(6, 9, 1, 'cinzaCl');
  for (const [y, ok] of [[5, 1], [8, 1], [11, 0]]) { s.r(4, y, 2, 2, ok ? 'verde' : 'amarelo'); s.hl(7, 11, y, 'cinza'); }
  return s.contorno();
}

FOLHAS.push(
  { nome: 'placar_projeto', grupo: 'o projeto', q: [32, 64], col: PLACAR_ESTADOS.length, lin: 1, pegada: null, ancora: [16, 64], camada: 'parede',
    quadros: PLACAR_ESTADOS, nota: 'o placar do projeto (19/12), na parede do fundo: as tarefas feitas em cima, o total embaixo, o fio do progresso e a luz do estado (emissiva). A folha sai em branco: a tela escreve os números com a placar_digitos e pinta o fio',
    desenha: c => placarProjeto(c), extra: () => ({ placar: PLACAR }) },
  { nome: 'placar_digitos', grupo: 'o projeto', q: [6, 10], col: 10, lin: 1, pegada: null, ancora: [0, 0], camada: 'interface',
    quadros: ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9'], nota: 'os algarismos do placar, de 6 × 10', desenha: c => placarDigito(c) },
  { nome: 'placa_rodadas', grupo: 'o projeto', q: [32, 64], col: RODADAS_QUADROS.length, lin: 1, pegada: null, ancora: [16, 64], camada: 'parede',
    quadros: RODADAS_QUADROS, nota: 'a placa das rodadas, na parede da sala de reunião: uma luz por rodada e o fio do tempo de quem fala; emissiva. A última rodada é vermelha', desenha: c => placaRodadas(c) },
  { nome: 'balao_lista', grupo: 'o projeto', q: [24, 24], col: LISTA_QUADROS.length, lin: 1, pegada: null, ancora: [12, 24], camada: 'interface',
    quadros: LISTA_QUADROS, nota: 'o balão de ação com a lista do dev: as feitas, a de agora e o que falta; o fio de baixo é o progresso da tarefa', desenha: c => balaoLista(c) },
  { nome: 'vez', grupo: 'o projeto', q: [16, 16], col: 2, lin: 1, pegada: null, ancora: [8, 16], camada: 'interface',
    quadros: ['alto', 'baixo'], nota: 'a vez de falar na reunião: o triângulo sobre quem está com a palavra', desenha: c => vez(c) },
  { nome: 'icone_projeto', grupo: 'o projeto', q: [16, 16], col: 1, lin: 1, pegada: null, ancora: [8, 16], camada: 'interface',
    quadros: ['a prancheta'], desenha: () => iconeProjeto() },
);

// ---- as cenas do projeto na planta de hoje (20 × 16). É a quadroPlanta com o que o projeto põe por cima:
// op: { atores, mesas: { tiago: quadro }, tela: quadro da projeção, placar: [estado, feitas, total], rodadas: quadro,
//       baloes: [[c, l, quadro, sentado]], falas: [[c, l, texto]], vez: [c, l], etiquetas: [[x, y, texto]], hora }
function falaCom(txt, max = 110) {
  const linhas = quebra(txt, max), w = Math.max(24, Math.max(...linhas.map(larguraTexto)) + 11), h = linhas.length * 11 + 6;
  const s = noveFatias('fala', w, h);
  linhas.forEach((l, i) => escreve(s, l, 5, i * 11, 'contorno'));
  return s;
}
function etiquetaCom(txt) {
  const w = larguraTexto(txt) + 10, s = noveFatias('etiqueta', Math.max(24, w), 16);
  escreve(s, txt, 5, 1, 'cremeCl');
  return s;
}
function cenaProjeto(op = {}) {
  const P = PLANTA, cv = document.createElement('canvas'); cv.width = SALA.L * T; cv.height = SALA.A * T;
  const ctx = cv.getContext('2d');
  ELENCO = { gerente: 'gerente_blazer', camps: 'tiago' };
  ctx.drawImage(fundo({ luz: 'dia', hora: op.hora ?? 10, relogio: P.relogio, quadroX: P.quadroX, janelaX: P.janelaX }), 0, 0);
  const tp = P.sala.tapete;
  for (let l = tp.l0; l <= tp.l1; l++) for (let c = tp.c0; c <= tp.c1; c++) ctx.drawImage(quadro('tapete', c === tp.c0 ? 0 : c === tp.c1 ? 2 : 1, l === tp.l0 ? 0 : l === tp.l1 ? 2 : 1).canvas(), c * T, l * T);
  // a planta de hoje, sem as pessoas: o desenho da quadroPlanta por baixo
  const o = [];
  const poe = (spr, col, lin, larg = 1, ordem = 1) => o.push({ spr, x: col * T + larg * T / 2 - spr.w / 2, y: (lin + 1) * T - spr.h, base: (lin + 1) * T, ordem });
  const naParede = (spr, x, y) => o.push({ spr, x, y, base: -1, ordem: 0 });
  naParede(placaLargaComTexto(op.placa || '7f17508 19/12'), PLACA_LARGA.x, PLACA_LARGA.y);
  const [tc, tl, tf] = P.sala.tela; naParede(quadro('tela_projecao', op.tela ?? 0), tc * T, (tl + 1) * T - 64);
  if (op.placar) naParede(placarProjeto(PLACAR_ESTADOS.indexOf(op.placar[0]), op.placar[1], op.placar[2]), 5 * T, 0);
  if (op.rodadas != null) naParede(quadro('placa_rodadas', op.rodadas), 15 * T, 0);
  poe(quadro('porta_entrada', 0), PORTA[0], PORTA[1], 1, 0);
  poe(quadro('placa_entrada'), PORTA[0] - 1, PORTA[1], 1, 0);
  poe(quadro('interruptor_alto', 0), PORTA[0] + 1, PORTA[1], 1, 0);
  const ALTURA_DO_TOPO = 36, PAREDE_DE_BAIXO = 12 * T;
  const recorta = (spr, topoAbs, de, ate) => {
    const r = spr.clone();
    for (let y = 0; y < r.h; y++) { const a = topoAbs + y; if (a < de || a >= ate) for (let x = 0; x < r.w; x++) r.px[y * r.w + x] = null; }
    return r;
  };
  const divisorias = (defs, folha, portas = []) => {
    const cel = celulasDe(defs), chaves = new Set(cel.map(p => p.join(','))), tem = (c, l) => chaves.has(c + ',' + l);
    for (const [c, l] of cel) {
      if (portas.some(p => p[0] === c && p[1] === l)) continue;
      let m = l === 12 ? 1 : mascaraCom(tem, c, l);
      const naParedeDoFundo = l === 2 && (m & 4) && !(m & 10);
      if (naParedeDoFundo && folha === 'divisoria') m |= 1;
      let spr = quadro(folha, m % 4, m >> 2);
      const topoAbs = (l + 1) * T - spr.h;
      if (naParedeDoFundo) { spr = recorta(spr, topoAbs, ALTURA_DO_TOPO, 1e9); const y = ALTURA_DO_TOPO - topoAbs; spr.hl(13, 18, y - 1, 'contorno').hl(14, 17, y, 'cremeCl'); }
      if (l === 12 || (l === 11 && (m & 4))) spr = recorta(spr, topoAbs, -1e9, PAREDE_DE_BAIXO);
      poe(spr, c, l);
    }
  };
  const C = P.cubiculos, cub = [];
  for (const l0 of C.linhas) { cub.push({ h: [l0, C.c0, C.c1] }); for (const c of C.verticais) cub.push({ v: [c, l0 + 1, l0 + 2] }); }
  divisorias(cub, 'divisoria');
  divisorias(P.sala.alta, 'divisoria_alta', [P.sala.porta]);
  poe(quadro('porta_divisoria', 0), ...P.sala.porta);
  for (const [x0, x1] of P.sala.vidros) o.push({ spr: { pinta: c => vidroDoTrecho(c, x0, x1, 6) }, x: 0, y: 0, base: 7 * T, ordem: 3 });
  if (P.sala.mesinha) poe(quadro('mesinha_abajur', 0), ...P.sala.mesinha);
  divisorias(P.copa.baixa, 'divisoria', [P.copa.porta]);
  poe(quadro('porta_vaivem', 0), ...P.copa.porta);
  const atores = op.atores || {};
  const sentados = Object.values(atores).filter(a => a[2] === 'digitando' || a[2] === 'sentado').map(a => a[0] + ',' + a[1]);
  for (const [c, l, id] of P.mesas) poe(quadro('mesa_dev', (op.mesas || {})[id] ?? 0), c, l, 3);
  poe(quadro('bancada', 1), P.bancada[0], P.bancada[1], 3);
  BANCADA_ROBOS.forEach((rid, k) => { const [ax, ay] = BANCADA_APOIOS[k]; o.push({ spr: quadro('robo_' + rid, (op.robos || {})[rid] ? 1 : 0, MAPA_ROBO[(op.robos || {})[rid] || 'parado'][0]), x: P.bancada[0] * T + ax - 16, y: (P.bancada[1] + 1) * T - 64 + ay - 32, base: (P.bancada[1] + 1) * T, ordem: 1 }); });
  for (const [c, l] of P.cadeiras) {
    if (sentados.includes(c + ',' + l)) { poe(quadro('cadeira', 0), c, l, 1, 0); poe(quadro('cadeira', 1), c, l, 1, 2); } else poe(quadro('cadeira', 2), c, l);
  }
  poe(quadro('lixeira'), ...P.lixeiraCubiculo);
  for (const [c, l] of P.arquivos) { poe(quadro('arquivo', 0), c, l); o[o.length - 1].x += P.arquivoDx; }
  for (const [c, l, f] of P.vasos) poe(quadro('planta', f), c, l);
  poe(quadro('banheiro', 0), 1, 13, 4);
  const S = P.sala;
  poe(quadro('flipchart', op.flip ?? S.flip[2]), S.flip[0], S.flip[1]);
  poe(quadro('mesa_reuniao', op.mesaReuniao ?? S.mesa[2]), S.mesa[0], S.mesa[1], 2);
  for (const [c, l] of S.cadeirasCostas) poe(quadro('cadeira_copa_costas'), c, l, 1, 2);
  for (const [c, l, f] of S.cadeirasLado) poe(quadro('cadeira_lado', f), c, l, 1, 0);
  poe(quadro('movel_tv_pequeno', 0), S.tv[0], S.tv[1], 2); o[o.length - 1].x += S.tvDx || 0;
  poe(quadro('sofa_dois'), S.sofa[0], S.sofa[1], 2, 2);
  for (const [nome, f, c, l, larg = 1, ordem = 1] of P.copa.pecas) poe(quadro(nome, f), c, l, larg, ordem);
  for (const [id, a] of Object.entries(atores)) {
    const [c, l, anim, dir, f = 0] = a, nome = ELENCO[id] || id;
    const spr = FOLHAS.some(fl => fl.nome === nome) ? quadro(nome, f, LIN_ANIM(anim, dir)) : humano(id, anim, dir, f);
    o.push({ spr, x: c * T + T / 2 - 32, y: l * T + T - 64, base: l * T + T, ordem: 1 });
  }
  if (op.vigia !== false) poe(quadro('vigia', 0, LIN_ANIM('parado', 2)), PORTA[0] + 2, 14);
  o.sort((a, b) => a.base - b.base || a.ordem - b.ordem);
  for (const ob of o) ob.spr.pinta(ctx, Math.round(ob.x), Math.round(ob.y));
  // por cima de tudo: os balões, a vez, as falas e as etiquetas (a camada da interface)
  const cabeca = (c, l) => [c * T + T / 2, l * T + T - 64 + 9];
  for (const [c, l, f, sentado] of op.baloes || []) {
    const [x, y] = cabeca(c, l), [dx, dy] = sentado ? BALAO.naMesa : [0, 0];
    balaoLista(f).pinta(ctx, Math.round(x - 12 + dx), Math.round(y - 24 + dy + (sentado ? 12 : 0)));
  }
  for (const [c, l, f = 0] of op.vez ? [op.vez] : []) { const [x, y] = cabeca(c, l); vez(f).pinta(ctx, x - 8, y - 15); }
  for (const [c, l, txt, lado = 0] of op.falas || []) {
    const [x, y] = cabeca(c, l), s = falaCom(txt), x0 = Math.max(2, Math.min(SALA.L * T - s.w - 2, Math.round(x - s.w / 2 + lado))), y0 = y - s.h - 16;
    s.pinta(ctx, x0, y0);
  }
  for (const [x, y, txt] of op.etiquetas || []) etiquetaCom(txt).pinta(ctx, x, y);
  return cv;
}

function amostrasProjeto() {
  const url = cv => cv.toDataURL('image/png');
  const r = { cena: {}, folha: {}, retrato: {}, peca: {} };
  const MESA = { tiago: [2, 5], kenji: [2, 9], livia: [6, 9] };
  const naMesa = (id, f = 0) => [...MESA[id], 'digitando', 0, f];
  // 1. o dia de trabalho: cada um na sua lista; a Lívia travou
  r.cena.trabalho = url(cenaProjeto({ hora: 9, placar: ['andando', 5, 12], tela: 0,
    atores: { tiago: naMesa('tiago', 1), kenji: naMesa('kenji', 2), livia: naMesa('livia', 3), gerente: [10, 6, 'andar', 2, 2] },
    mesas: { tiago: 2, kenji: 5, livia: 6 }, robos: { testador: 'trabalhando' },
    baloes: [[2, 5, 0, true], [2, 9, 0, true], [6, 9, 2, true]] }));
  // 2. a convocação: os três a caminho da sala; o gerente já está lá
  r.cena.convocando = url(cenaProjeto({ hora: 9, placar: ['andando', 4, 12], tela: 2, rodadas: 0,
    atores: { tiago: [13, 7, 'andar', 1, 1], kenji: [10, 7, 'andar', 1, 4], livia: [9, 9, 'andar', 0, 2], gerente: [15, 2, 'parado', 2] },
    etiquetas: [[15 * T - 2, 6 * T - 40, 'o repasse, 09:00']] }));
  // 3. a reunião do dia: a lista na projeção; o Kenji com a palavra
  const mesa = { tiago: [16, 4, 'sentado', 0], kenji: [17, 4, 'sentado', 0], livia: [18, 3, 'sentado', 1] };
  r.cena.diaria = url(cenaProjeto({ hora: 9, placar: ['andando', 4, 12], tela: 11, rodadas: 1, flip: 1,
    atores: { ...mesa, gerente: [15, 2, 'parado', 3] }, vez: [18, 3], falas: [[18, 3, '...']] }));
  // 4. a reunião de rota: o gráfico na projeção; a Lívia explica a trava
  r.cena.rota = url(cenaProjeto({ hora: 10, placar: ['travado', 5, 12], tela: 5, rodadas: 2, flip: 1,
    atores: { ...mesa, gerente: [15, 2, 'parado', 3] }, vez: [18, 3], falas: [[18, 3, '...']] }));
  // 5. a reunião de entrega: a tela nova na projeção
  r.cena.entrega = url(cenaProjeto({ hora: 10, placar: ['pronto', 12, 12], tela: 10, rodadas: 1, flip: 1,
    atores: { ...mesa, gerente: [15, 2, 'parado', 3] }, vez: [16, 4], falas: [[16, 4, '...']] }));
  // 6. a abertura: o pedido na projeção; só quem foi escolhido senta, e a Lívia segue na mesa dela
  r.cena.abertura = url(cenaProjeto({ hora: 5, placar: ['planejando', 0, 0], tela: 7, rodadas: 1, flip: 0,
    atores: { tiago: [16, 4, 'sentado', 0], kenji: [17, 4, 'sentado', 0], livia: naMesa('livia', 2), gerente: [15, 2, 'parado', 3] }, mesas: { livia: 2 },
    vez: [16, 4], falas: [[16, 4, '...']] }));
  // 0. antes do projeto: o escritório com pedidos soltos, sem o placar
  r.cena.antes = url(cenaProjeto({ hora: 5, tela: 0,
    atores: { tiago: [14, 10, 'parado', 2], kenji: naMesa('kenji', 1), livia: naMesa('livia', 2), gerente: [10, 5, 'parado', 3] }, mesas: { kenji: 1, livia: 2 } }));
  // 7. o projeto pausado: o teto bateu; ninguém nas mesas do projeto
  r.cena.pausado = url(cenaProjeto({ hora: 10, placar: ['pausado', 7, 12], tela: 0,
    atores: { tiago: [14, 10, 'parado', 2], kenji: naMesa('kenji'), livia: [12, 4, 'sofa_tv', 0], gerente: [10, 5, 'parado', 3] }, mesas: { kenji: 1 },
    baloes: [[2, 9, 1, true]] }));
  for (const nome of ['placar_projeto', 'placar_digitos', 'placa_rodadas', 'balao_lista', 'vez', 'icone_projeto', 'icones', 'baloes'])
    r.folha[nome] = montaFolha(FOLHAS.find(f => f.nome === nome)).toDataURL('image/png');
  // o placar com os números, um por estado
  const cvp = document.createElement('canvas'); cvp.width = 32 * 6; cvp.height = 64; const cx = cvp.getContext('2d');
  [['planejando', 0, 12], ['andando', 5, 12], ['esperando', 7, 12], ['travado', 5, 12], ['pausado', 7, 12], ['pronto', 12, 12]].forEach(([e, a, b], i) => placarProjeto(PLACAR_ESTADOS.indexOf(e), a, b).pinta(cx, i * 32, 0));
  r.peca.placares = url(cvp);
  for (const id of ['gerente_blazer', 'kenji', 'livia', 'tiago', 'dandara', 'vigia', 'camps', 'mei', 'julia', 'davi', 'bia', 'nina', 'rafa', 'antonio']) {
    const cv = document.createElement('canvas'); cv.width = cv.height = 40; retrato(id, false).pinta(cv.getContext('2d'), 0, 0); r.retrato[id] = url(cv);
  }
  for (const rid of Object.keys(ROBOS)) { const cv = document.createElement('canvas'); cv.width = cv.height = 32; quadro('robo_' + rid, 0, MAPA_ROBO.parado[0]).pinta(cv.getContext('2d'), 0, 0); r.retrato['robo_' + rid] = url(cv); }
  return r;
}
window.amostrasProjeto = amostrasProjeto;
