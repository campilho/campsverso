// uso: node tools/cartuchos_amostras.js out/escritorio-arte.html ui/assets/cartuchos — as imagens das pranchas dos cartuchos novos
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const [, , html, dir] = process.argv;
(async () => {
  const b = await chromium.launch(); const p = await b.newPage();
  const erros = []; p.on('pageerror', e => erros.push(String(e)));
  await p.goto('file://' + path.resolve(html)); await p.waitForTimeout(200);
  const d = await p.evaluate(() => { try { return window.amostrasCartuchos(); } catch (e) { return { erro: String(e.stack) }; } });
  if (d.erro || erros.length) { console.error(d.erro || erros.join('\n')); process.exit(1); }
  fs.mkdirSync(dir, { recursive: true });
  const salva = (nome, u) => fs.writeFileSync(path.join(dir, nome + '.png'), Buffer.from(u.split(',')[1], 'base64'));
  let n = 0;
  for (const [g, o] of Object.entries(d)) if (g !== 'info') for (const [k, u] of Object.entries(o)) { salva(g + '-' + k, u); n++; }
  fs.writeFileSync(path.join(dir, 'info.json'), JSON.stringify(d.info));
  console.log(n, 'imagens');
  await b.close();
})();
