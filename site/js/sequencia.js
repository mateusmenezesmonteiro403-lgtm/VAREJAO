// Carro realista desmontando: uma sequência de quadros (tirados do vídeo) desenhada num canvas
// conforme a pessoa rola a página. Mesma técnica dos sites de lançamento de produto.
const FUNDO = '#060509', FUNDO_0 = 'rgba(6,5,9,0)';

export function iniciarSequencia({ canvas, secao, pasta, total, rotulos, aoProgresso }) {
  const ctx = canvas.getContext('2d');
  const estreito = () => window.innerWidth < 760;
  const quadros = new Array(total);
  let carregados = 0;
  let alvo = 0, atual = 0, ultimoDesenhado = -1, ultimaLarg = 0;

  const nome = (i) => `${pasta}/${estreito() ? 'p' : 'g'}/${String(i + 1).padStart(3, '0')}.webp`;
  function carregar(i) {
    return new Promise((ok) => {
      const img = new Image();
      img.decoding = 'async';
      img.onload = () => { quadros[i] = img; carregados++; ok(); };
      img.onerror = ok;
      img.src = nome(i);
    });
  }
  // primeiro o quadro 0, depois de 8 em 8 (para a rolagem já funcionar), depois o resto
  (async () => {
    await carregar(0); desenhar(true);
    const ordem = [];
    for (let passo = 8; passo >= 1; passo = passo === 1 ? 0 : Math.floor(passo / 2)) {
      for (let i = 0; i < total; i += passo) if (!ordem.includes(i) && i !== 0) ordem.push(i);
      if (passo === 1) break;
    }
    for (let k = 0; k < ordem.length; k += 6) await Promise.all(ordem.slice(k, k + 6).map(carregar));
  })();

  function maisPerto(i) {
    if (quadros[i]) return quadros[i];
    for (let d = 1; d < total; d++) {
      if (quadros[i - d]) return quadros[i - d];
      if (quadros[i + d]) return quadros[i + d];
    }
    return null;
  }

  function desenhar(forcar) {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) {
      canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr); forcar = true;
    }
    const i = Math.round(atual * (total - 1));
    const img = maisPerto(i);
    if (!img) return;
    ultimoDesenhado = quadros[i] ? i : -1;
    const suave = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
    const k1 = suave(0, 0.35, atual), k2 = suave(0.78, 1, atual);
    const W = canvas.width, H = canvas.height;
    let escala, cx, cy;
    if (W / H > 1.1) { // computador: começa à direita (texto à esquerda), centraliza e no fim encolhe e sobe
      const s0 = Math.min(W / img.width, H / img.height * 1.05);
      escala = s0 * (0.9 + 0.05 * k1 - 0.25 * k2);
      cx = W / 2 + W * 0.17 * (1 - k1);
      cy = H / 2 - H * 0.14 * k2;
    } else { // celular: carro grande embaixo do texto, no fim sobe para o texto ir embaixo
      const s0 = W / img.width;
      escala = s0 * (1.3 - 0.12 * k2);
      cx = W / 2;
      cy = H * (0.68 - 0.3 * k2);
    }
    const dw = img.width * escala, dh = img.height * escala;
    const dx = cx - dw / 2, dy = cy - dh / 2;
    ctx.fillStyle = FUNDO;
    ctx.fillRect(0, 0, W, H);
    ctx.drawImage(img, dx, dy, dw, dh);
    // bordas do quadro se desfazem no fundo da página
    const borda = (x0, y0, x1, y1, rx, ry, rw, rh) => {
      const g = ctx.createLinearGradient(x0, y0, x1, y1);
      g.addColorStop(0, FUNDO); g.addColorStop(1, FUNDO_0);
      ctx.fillStyle = g; ctx.fillRect(rx, ry, rw, rh);
    };
    const bx = dw * 0.12, by = dh * 0.14;
    borda(dx, 0, dx + bx, 0, dx - 1, dy - 1, bx, dh + 2);
    borda(dx + dw, 0, dx + dw - bx, 0, dx + dw - bx + 1, dy - 1, bx, dh + 2);
    borda(0, dy, 0, dy + by, dx - 1, dy - 1, dw + 2, by);
    borda(0, dy + dh, 0, dy + dh - by, dx - 1, dy + dh - by + 1, dw + 2, by);
    posicionarRotulos(dx / dpr, dy / dpr, dw / dpr, dh / dpr);
  }

  function posicionarRotulos(x, y, w, h) {
    const mostra = Math.min(1, Math.max(0, (atual - 0.8) / 0.12));
    for (const el of rotulos) {
      const [px, py] = el.dataset.pos.split(' ').map(Number);
      el.style.transform = `translate(${x + px * w}px, ${y + py * h}px)`;
      el.style.opacity = mostra;
      el.style.visibility = mostra > 0.01 ? 'visible' : 'hidden';
    }
  }

  function lerScroll() {
    const r = secao.getBoundingClientRect();
    const t = r.height - window.innerHeight;
    alvo = t > 0 ? Math.min(1, Math.max(0, -r.top / t)) : 0;
  }
  addEventListener('scroll', lerScroll, { passive: true });
  addEventListener('resize', () => { lerScroll(); if (window.innerWidth !== ultimaLarg) { ultimaLarg = window.innerWidth; desenhar(true); } });

  function quadro() {
    requestAnimationFrame(quadro);
    const antes = atual;
    atual += (alvo - atual) * 0.18;
    if (Math.abs(alvo - atual) < 0.0008) atual = alvo;
    if (antes !== atual || ultimoDesenhado < 0) desenhar(false);
    if (aoProgresso && antes !== atual) aoProgresso(atual);
  }
  ultimaLarg = window.innerWidth;
  lerScroll();
  requestAnimationFrame(quadro);
  return true;
}
