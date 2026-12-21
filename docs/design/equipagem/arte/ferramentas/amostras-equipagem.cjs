// uso, numa pasta de trabalho com o playwright: node amostras-equipagem.cjs ../escritorio-arte-equipagem.html <pasta de saída>
// Grava os mapas (o do projeto e a proposta), o elenco, as folhas novas, a conta dos caminhos (confere.json) e o acréscimo dos metadados.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const [, , html, dir] = process.argv;
(async () => {
  const b = await chromium.launch(); const p = await b.newPage();
  const erros = []; p.on('pageerror', e => erros.push(String(e)));
  await p.goto('file://' + path.resolve(html)); await p.waitForTimeout(200);
  const d = await p.evaluate(() => { try { return window.amostrasEquipagem(); } catch (e) { return { erro: String(e.stack) }; } });
  if (d.erro || erros.length) { console.error(d.erro || erros.join('\n')); process.exit(1); }
  fs.mkdirSync(dir, { recursive: true });
  let n = 0;
  for (const grupo of ['mapa', 'corpo', 'retrato', 'folha']) for (const [nome, u] of Object.entries(d[grupo])) { fs.writeFileSync(path.join(dir, `${grupo}-${nome}.png`), Buffer.from(u.split(',')[1], 'base64')); n++; }
  fs.writeFileSync(path.join(dir, 'confere.json'), JSON.stringify(d.confere, null, 1));
  // o acréscimo dos metadados, no formato do metadados.json da pasta de folhas (a Lívia é o modelo)
  const m = await p.evaluate(() => { const f = window.metadados().folhas; return { rafael: f.rafael, mei: f.mei, retratos: { ...f.retratos_m38, arquivo: 'retratos.png' }, placa_mesa: f.placa_mesa }; });
  fs.writeFileSync(path.join(dir, 'metadados-acrescimo.json'), JSON.stringify({ sobre: 'O que entra em docs/design/escritorio-arte/folhas/metadados.json, na chave folhas: as duas folhas novas, os retratos com as duas colunas a mais (a entrada inteira troca a de hoje) e, se a bandeirola for adotada, a placa_mesa.', folhas: m }, null, 1));
  console.log(n + ' imagens'); console.log(JSON.stringify(d.confere));
  await b.close();
})();
