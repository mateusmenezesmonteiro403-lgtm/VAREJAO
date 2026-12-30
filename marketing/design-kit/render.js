#!/usr/bin/env node
// Renderiza uma peça HTML em PNG nas dimensões exatas da plataforma.
// Uso: node marketing/design-kit/render.js <arquivo.html> <saida.png> <largura> <altura> [escala]
//   escala 2 = renderiza em 2x e entrega o PNG em 2x (para revisão de detalhes); o padrão é 1 (tamanho exato).
const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const [html, out, w, h, esc] = process.argv.slice(2);
  if (!html || !out || !w || !h) {
    console.error('uso: render.js <arquivo.html> <saida.png> <largura> <altura> [escala]');
    process.exit(1);
  }
  const browser = await chromium.launch();
  const page = await browser.newPage({
    viewport: { width: +w, height: +h },
    deviceScaleFactor: esc ? +esc : 1,
  });
  await page.goto('file://' + path.resolve(html));
  await page.evaluate(([W, H]) => {
    document.documentElement.style.setProperty('--w', W + 'px');
    document.documentElement.style.setProperty('--h', H + 'px');
  }, [w, h]);
  await page.evaluate(() => document.fonts.ready);
  // aviso: textos que estouram a largura do próprio bloco (erro comum de diagramação)
  const estouros = await page.evaluate(() => [...document.querySelectorAll('.peca *')]
    .filter(e => e.children.length === 0 && e.textContent.trim() && e.scrollWidth > e.clientWidth + 2)
    .map(e => e.textContent.trim().slice(0, 40)));
  if (estouros.length) console.warn('ATENÇÃO, texto estourando o bloco:', estouros);
  await page.screenshot({ path: out, clip: { x: 0, y: 0, width: +w, height: +h } });
  await browser.close();
  console.log(out);
})();
