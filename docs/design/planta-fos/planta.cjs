// A planta do M36 (19/dez), com o motor da arte. Uso, numa pasta vazia: node <este arquivo>
// Desenha as alternativas A e B e a escolhida, a C, de dia e com as luzes, e confere os caminhos desde a porta.
const RAIZ = require('path').resolve(__dirname, '../../..');
const { chromium } = require(require('path').join(RAIZ, 'apps/ui/node_modules/@playwright/test'));
const fs = require('fs');
(async () => {
  const b = await chromium.launch({ channel: 'chrome' }); const p = await b.newPage();
  const erros = []; p.on('pageerror', e => erros.push(String(e)));
  await p.goto('file://' + require('path').join(RAIZ, 'docs/design/projeto/arte/escritorio-arte-projeto.html'));
  await p.waitForTimeout(300);
  const r = await p.evaluate(() => {
    BLOCOS.livre = v => ({ L: 1, A: 1, pecas: [], ...v });
    // a bancada com os robôs que se escolhe (o motor só sabe pôr os mesmos três)
    const bancada = (nome, robos) => FOLHAS.push({ nome, grupo: 'x', q: [96, 64], col: 1, lin: 1, pegada: [3, 1], ancora: [48, 64], camada: 'normal', quadros: ['x'],
      desenha: () => { const s = quadro('bancada', 1).clone(); robos.forEach((r, k) => r && s.cola(quadro('robo_' + r, 0, MAPA_ROBO.parado[0]), k * 32, 10)); return s; } });
    bancada('banc_cheia', ['testador', 'briefing', 'publicador']); bancada('banc_dois', ['revisor', 'testador', 'briefing']); FOLHAS.push({ nome: 'banc_vazia', grupo: 'x', q: [96, 64], col: 1, lin: 1, pegada: [3, 1], ancora: [48, 64], camada: 'normal', quadros: ['x'],
      desenha: () => { const s = quadro('bancada', 0).clone(); for (let y = 0; y < 40; y++) for (let x = 0; x < s.w; x++) s.px[y * s.w + x] = null; return s.hl(1, 94, 40, 'contorno'); } });
    const D = 4;                                                     // tudo o que existe anda 4 casas
    const miolo = (extraBaixa = []) => [
      { tipo: 'livre', c: 15, l: 2, v: { tapete: { c0: 0, c1: 2, l0: 1, l1: 3 }, pecas: [['movel_tv_pequeno', 2, 1, 0, 2, 1, -16], ['sofa_dois', 0, 1, 2, 2, 2], ['mesinha_abajur', 0, 0, 2]], luz: [[1.5, 2]] } },
      { tipo: 'livre', c: 19, l: 2, v: { L: 4, A: 4, alta: [{ v: [-1, 0, 4] }, { v: [4, 0, 4] }, { h: [4, -1, 4] }], portas: [[1, 4, 'alta']], parede: [['tela_projecao', 5, 1]],
        pecas: [['mesa_reuniao', 3, 1, 1, 2], ['cadeira_copa_costas', 0, 1, 2, 1, 2], ['cadeira_copa_costas', 0, 2, 2, 1, 2], ['cadeira_lado', 0, 0, 1, 1, 0], ['cadeira_lado', 1, 3, 1, 1, 0], ['flipchart', 1, 3, 0]], luz: [[2, 1.5]] } },
      { tipo: 'livre', c: 15, l: 8, v: { baixa: [{ h: [0, 0, 8] }, { v: [0, 0, 4] }, { v: [8, 0, 4] }, ...extraBaixa], portas: [[1, 0, 'baixa']],
        pecas: [['maquina_cafe', 0, 2, 1], ['balcao_copa', 0, 3, 1, 3], ['geladeira', 0, 6, 1], ['lixeira', 0, 7, 1], ['mesa_copa', 0, 2, 3], ['mesa_copa', 0, 6, 3],
          ['cadeira_lado', 0, 1, 3, 1, 0], ['cadeira_lado', 1, 3, 3, 1, 0], ['cadeira_lado', 0, 5, 3, 1, 0], ['cadeira_lado', 1, 7, 3, 1, 0]], luz: [[4, 2]] } },
      { tipo: 'livre', c: 13, l: 2, v: { pecas: [['arquivo', 0, 0, 2, 1, 1, -18], ['arquivo', 0, 0, 6, 1, 1, -18]] } },
    ];
    // os seis cubículos: cada um é 'mesa' ou o nome de uma bancada
    const cubiculos = (lista) => { const pecas = [], baixa = [];
      for (const l0 of [1, 5]) { baixa.push({ h: [l0, 0, 11] }); for (const c of [3, 7, 11]) baixa.push({ v: [c, l0 + 1, l0 + 2] }); }
      lista.forEach((t, i) => { const c = (i % 3) * 4, l = i < 3 ? 2 : 6;
        if (t.startsWith('banc')) pecas.push([t, 0, c, l, 3]); else pecas.push(['mesa_dev', t === 'ligada' ? 2 : 0, c, l, 3], ['cadeira', 2, c + 1, l + 1]); });
      return { tipo: 'livre', c: 1, l: 2, v: { pecas, baixa, luz: [0, 1, 2].flatMap(k => [[4 * k + 1.5, 2.4], [4 * k + 1.5, 6.4]]) } }; };
    const fos = (c, L, e) => ({ tipo: 'livre', c, l: 2, v: { L, A: 4, piso: ['piso', 1], alta: [{ h: [4, 0, L - 1] }], portas: [[L > 4 ? 5 : 3, 4, 'alta']], tapete: L > 4 ? { c0: 1, c1: 4, l0: 2, l1: 3 } : { c0: 1, c1: 2, l0: 2, l1: 3 },
      pecas: L > 4 ? [['fichario', 0, 0, 0], ['ora_fitas', 0, 1, 0], ['ora_mainframe', e, 2, 0, 2], ['ora_impressora', e, 4, 0], ['fichario', 1, 5, 0], ['estante', 3, 6, 0], ['planta', 1, 0, 3], ['cadeira_lado', 1, 6, 2, 1, 0]]
        : [['fichario', 0, 0, 0], ['ora_mainframe', e, 1, 0, 2], ['ora_impressora', e, 3, 0], ['planta', 1, 0, 3]], luz: [[L / 2, 1.6]] } });
    const base = { A: 16, porta: 13, piso: 'azul', parede: 'creme', vista: 'sp', quadro: 5, relogio: 15, janelas: [[1, 3], [10, 5]], banheiros: [5], vasos: [[14, 2, 1], [14, 11, 0], [19, 11, 2]], luzes: [[13.5, 10.6], [6, 11]] };
    const gente = liv => [['tiago', 6, 5, 'digitando', 0, 1], ['kenji', 6, 9, 'digitando', 0, 2], ['livia', ...liv, 'digitando', 0, 3], ['gerente_blazer', 14, 6, 'parado', 2], ['vigia', 15, 14, 'parado', 2]];
    const A = { ...base, L: 29, blocos: [cubiculos(['mesa', 'ligada', 'banc_cheia', 'ligada', 'ligada', 'banc_dois']), ...miolo(), fos(24, 4, 0),
      { tipo: 'livre', c: 24, l: 8, v: { pecas: [['bebedouro', 0, 0, 0], ['planta', 2, 3, 3]], luz: [[2, 2]] } }], pessoas: gente([2, 9]) };
    const B = { ...base, L: 32, blocos: [cubiculos(['mesa', 'ligada', 'mesa', 'mesa', 'ligada', 'ligada']), ...miolo(), fos(24, 7, 0),
      { tipo: 'livre', c: 24, l: 8, v: { baixa: [{ h: [0, 0, 6] }], portas: [[0, 0, 'baixa']], piso: ['piso', 4], L: 7, A: 4,
        pecas: [['banc_cheia', 0, 1, 1, 3], ['banc_dois', 0, 4, 1, 3], ['banc_vazia', 0, 4, 3, 3], ['lixeira', 0, 0, 3]], luz: [[3, 2]] } },
      { tipo: 'livre', c: 24, l: 7, v: { pecas: [['bebedouro', 0, 6, 0]] } }], pessoas: gente([10, 9]) };
    const daCopa = M => M.blocos.find(b => b.c === 15 && b.l === 8);
    const C = { ...B, banheiros: [1], vasos: [[14, 2, 1], [14, 11, 0], [26, 11, 2]], blocos: [
      ...B.blocos.filter(b => b !== daCopa(B) && !(b.c === 24 && b.l === 8)),
      { tipo: 'livre', c: 15, l: 8, v: { baixa: [{ h: [0, 0, 8] }, { v: [0, 0, 4] }, { v: [8, 0, 4] }], portas: [[1, 0, 'baixa']],
        pecas: [['banc_cheia', 0, 2, 1, 3], ['banc_dois', 0, 5, 1, 3], ['banc_vazia', 0, 5, 3, 3], ['lixeira', 0, 1, 3]], luz: [[4, 2]] } },
      { tipo: 'livre', c: 16, l: 9, v: { L: 7, A: 3, piso: ['piso', 4], pecas: [] } },
      { tipo: 'livre', c: 24, l: 8, v: { baixa: [{ h: [0, 0, 6] }], portas: [[0, 0, 'baixa']],
        pecas: [['maquina_cafe', 0, 1, 1], ['balcao_copa', 0, 2, 1, 3], ['geladeira', 0, 5, 1], ['lixeira', 0, 6, 1], ['mesa_copa', 0, 1, 3], ['mesa_copa', 0, 5, 3],
          ['cadeira_lado', 0, 0, 3, 1, 0], ['cadeira_lado', 1, 2, 3, 1, 0], ['cadeira_lado', 0, 4, 3, 1, 0], ['cadeira_lado', 1, 6, 3, 1, 0]], luz: [[3.5, 2]] } },
    ] };
    // os caminhos: da porta até cada lugar que se usa, sem atravessar móvel nem divisória
    const confere = (M, alvos) => {
      const ocup = new Set(), k = (c, l) => c + ',' + l, AW = M.A - 4;
      for (let c = 0; c < M.L; c++) { for (const l of [0, 1]) ocup.add(k(c, l)); for (const l of [AW, AW + 1]) if (c !== M.porta) ocup.add(k(c, l)); }
      for (let l = 0; l < AW; l++) { ocup.add(k(0, l)); ocup.add(k(M.L - 1, l)); }
      const portas = new Set();
      for (const b of M.blocos) { const d = BLOCOS[b.tipo](b.v || {});
        for (const [c, l] of celulasDe([...(d.baixa || []), ...(d.alta || [])])) ocup.add(k(b.c + c, b.l + l));
        for (const [c, l] of d.portas || []) portas.add(k(b.c + c, b.l + l));
        for (const [f, , c, l, larg = 1] of d.pecas) if (!f.startsWith('cadeira')) for (let i = 0; i < larg; i++) ocup.add(k(b.c + c + i, b.l + l)); }
      for (const [c, l] of M.vasos) ocup.add(k(c, l));
      portas.forEach(x => ocup.delete(x));
      const dist = new Map([[k(M.porta, AW + 2), 0]]), fila = [[M.porta, AW + 2]];
      while (fila.length) { const [c, l] = fila.shift(); for (const [dc, dl] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const x = c + dc, y = l + dl, q = k(x, y); if (x < 0 || y < 0 || x >= M.L || y >= M.A || ocup.has(q) || dist.has(q)) continue; dist.set(q, dist.get(k(c, l)) + 1); fila.push([x, y]); } }
      const dentro = []; for (let l = 2; l < AW; l++) for (let c = 1; c < M.L - 1; c++) if (!ocup.has(k(c, l)) && !dist.has(k(c, l))) dentro.push([c, l]);
      return { alvos: Object.fromEntries(Object.entries(alvos).map(([n, [c, l]]) => [n, dist.get(k(c, l)) ?? 'SEM CAMINHO'])), presos: dentro };
    };
    const comuns = { mesa_nova1: [2, 5], tiago: [6, 5], mesa_nova2: [2, 9], kenji: [6, 9], reuniao: [20, 4], copa: [18, 10], quadro: [6, 2], fos: [26, 3] };
    const etiq = (cv, lista) => { const ctx = cv.getContext('2d'); for (const [c, l, t] of lista) { const s = etiquetaCom(t); s.pinta(ctx, Math.round(c * 32 - s.w / 2), Math.round(l * 32)); } return cv.toDataURL('image/png'); };
    return {
      hoje: quadroPlanta({ atores: { tiago: [2, 5, 'digitando', 0], kenji: [2, 9, 'digitando', 0], livia: [6, 9, 'digitando', 0], gerente: [10, 6, 'parado', 2] } }),
      A: etiq(quadroMapa(A), [[2.5, 5.9, 'mesa livre'], [2.5, 9.95, 'Lívia'], [6.5, 5.9, 'Tiago'], [6.5, 9.95, 'Kenji'], [10.5, 5.1, 'bancada 1'], [10.5, 9.1, 'bancada 2'], [26, 5.1, 'FOS 9000'], [26, 9.3, 'espaço livre']]),
      B: etiq(quadroMapa(B), [[2.5, 5.9, 'mesa livre'], [2.5, 9.95, 'mesa livre'], [6.5, 5.9, 'Tiago'], [6.5, 9.95, 'Kenji'], [10.5, 5.9, 'mesa livre'], [10.5, 9.95, 'Lívia'], [27.5, 5.1, 'FOS 9000'], [26, 10.9, 'oficina']]),
      C: etiq(quadroMapa(C), [[2.5, 5.9, 'mesa livre'], [2.5, 9.95, 'mesa livre'], [6.5, 5.9, 'Tiago'], [6.5, 9.95, 'Kenji'], [10.5, 5.9, 'mesa livre'], [10.5, 9.95, 'Lívia'], [27.5, 5.1, 'FOS 9000'], [18.3, 10.9, 'oficina']]),
      C_noite: quadroMapa(C, { noite: true, luz: 'luzes' }).toDataURL(),
      A_noite: quadroMapa(A, { noite: true, luz: 'luzes' }).toDataURL(), B_noite: quadroMapa(B, { noite: true, luz: 'luzes' }).toDataURL(),
      cA: confere(A, { ...comuns, bancada1: [10, 5], bancada2: [10, 9] }), cC: confere(C, { ...comuns, copa: [27, 10], banheiro: [2, 11], mesa_nova3: [10, 5], livia: [10, 9], oficina_esq: [18, 10], oficina_dir: [21, 10] }), cB: confere(B, { ...comuns, mesa_nova3: [10, 5], livia: [10, 9], oficina_cima: [26, 10], oficina_direita: [30, 10] }),
    };
  });
  if (erros.length) console.error(erros.join('\n'));
  // cada desenho a 2x, sem borrar
  for (const n of ['hoje', 'A', 'B', 'A_noite', 'B_noite', 'C', 'C_noite']) {
    const u = await p.evaluate(async src => { const i = new Image(); i.src = src; await i.decode(); const c = document.createElement('canvas'); c.width = i.width * 2; c.height = i.height * 2; const x = c.getContext('2d'); x.imageSmoothingEnabled = false; x.drawImage(i, 0, 0, c.width, c.height); return c.toDataURL('image/png'); }, r[n]);
    fs.writeFileSync(n + '.png', Buffer.from(u.split(',')[1], 'base64'));
  }
  console.log(JSON.stringify({ A: r.cA, B: r.cB, C: r.cC }, null, 1));
  await b.close();
})().catch(e => { console.error(e); process.exit(1); });
