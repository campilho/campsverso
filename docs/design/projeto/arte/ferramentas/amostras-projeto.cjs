// uso: node tools/projeto_amostras.js out/escritorio-arte.html ui/assets/projeto — as imagens das pranchas do projeto
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const [, , html, dir] = process.argv;
(async () => {
  const b = await chromium.launch(); const p = await b.newPage();
  const erros = []; p.on('pageerror', e => erros.push(String(e)));
  await p.goto('file://' + path.resolve(html)); await p.waitForTimeout(200);
  const d = await p.evaluate(() => { try { return window.amostrasProjeto(); } catch (e) { return { erro: String(e.stack) }; } });
  if (d.erro || erros.length) { console.error(d.erro || erros.join('\n')); process.exit(1); }
  fs.mkdirSync(dir, { recursive: true });
  let n = 0;
  for (const [g, o] of Object.entries(d)) for (const [k, u] of Object.entries(o)) { fs.writeFileSync(path.join(dir, g + '-' + k + '.png'), Buffer.from(u.split(',')[1], 'base64')); n++; }
  console.log(n, 'imagens');
  await b.close();
})();
