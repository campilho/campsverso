// uso: node tools/setup_amostras.js out/escritorio-arte.html saida.json — as amostras do editor do setup
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const [, , html, saida] = process.argv;
(async () => {
  const b = await chromium.launch(); const p = await b.newPage();
  const erros = []; p.on('pageerror', e => erros.push(String(e)));
  await p.goto('file://' + path.resolve(html)); await p.waitForTimeout(200);
  const d = await p.evaluate(() => window.amostrasSetup());
  if (erros.length) { console.error(erros.join('\n')); process.exit(1); }
  fs.writeFileSync(saida, JSON.stringify(d));
  await b.close();
})();
