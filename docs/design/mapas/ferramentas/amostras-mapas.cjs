// uso: node amostras-mapas.cjs ../escritorio-arte-mapas.html saida/
// Abre o motor da arte (com 09a-salas.js e 09b-mapas.js) num navegador sem tela e grava as amostras do editor de mapas:
// cada bloco sozinho, os pisos, as paredes, as janelas e a sede de exemplo (dia, luzes e escuro).
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const [html, saida] = process.argv.slice(2);
  const b = await chromium.launch(), p = await b.newPage(), erros = [];
  p.on('pageerror', e => erros.push(String(e)));
  await p.goto('file://' + path.resolve(html)); await p.waitForTimeout(200);
  if (erros.length) { console.error(erros.join('\n')); process.exit(1); }
  const a = await p.evaluate(() => amostrasMapas());
  const grava = (nome, d) => { fs.mkdirSync(path.dirname(path.join(saida, nome)), { recursive: true }); fs.writeFileSync(path.join(saida, nome), Buffer.from(d.split(',')[1], 'base64')); };
  for (const g of ['blocos', 'pisos', 'paredes', 'janelas']) for (const [k, d] of Object.entries(a[g])) grava(`${g}/${k}.png`, d);
  for (const k of ['mapa', 'mapaLuzes', 'mapaEscuro', 'mapaStartup', 'mapaVazio']) grava(k + '.png', a[k]);
  fs.writeFileSync(path.join(saida, 'lugares.json'), JSON.stringify(a.lugares, null, 1));
  console.log('amostras gravadas em', saida); await b.close();
})();
