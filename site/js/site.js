import { iniciarSequencia } from './sequencia.js';

const secao = document.querySelector('.desmonte');
const falas = [...document.querySelectorAll('.fala')].map((el) => {
  const [a, b] = el.dataset.fala.split(' ').map(Number);
  return { el, a, b };
});
const barra = document.querySelector('.barra-progresso span');

function mostrarFalas(p) {
  for (const f of falas) f.el.classList.toggle('oculta', !(p >= f.a && p < f.b));
  if (barra) barra.style.transform = `scaleY(${p})`;
}

iniciarSequencia({
  canvas: document.querySelector('.palco-canvas'),
  secao,
  pasta: 'img/desmonte',
  total: 96,
  rotulos: [...document.querySelectorAll('.rotulo')],
  aoProgresso: mostrarFalas,
});
mostrarFalas(0);

// topo fica sólido depois do primeiro movimento
const topo = document.querySelector('.topo');
const solido = () => topo.classList.toggle('solido', scrollY > 40);
addEventListener('scroll', solido, { passive: true });
solido();

// trilhos: arrastar com o mouse (no celular o dedo já rola sozinho)
for (const trilho of document.querySelectorAll('.trilho')) {
  let x0 = 0, s0 = 0, ativo = false, moveu = false;
  trilho.addEventListener('pointerdown', (e) => {
    if (e.pointerType !== 'mouse' || e.target.closest('video, .botao')) return;
    ativo = true; moveu = false; x0 = e.clientX; s0 = trilho.scrollLeft;
  });
  addEventListener('pointermove', (e) => {
    if (!ativo) return;
    const dx = e.clientX - x0;
    if (Math.abs(dx) > 5) { moveu = true; trilho.classList.add('arrastando'); }
    trilho.scrollLeft = s0 - dx;
  });
  addEventListener('pointerup', () => {
    if (!ativo) return;
    ativo = false;
    trilho.classList.remove('arrastando');
    if (moveu) trilho.addEventListener('click', (e) => e.stopPropagation(), { capture: true, once: true });
  });
}
for (const seta of document.querySelectorAll('.seta')) {
  seta.addEventListener('click', () => {
    const trilho = seta.closest('section').querySelector('.trilho');
    const passo = trilho.querySelector('.cartao, .video').getBoundingClientRect().width + 22;
    trilho.scrollBy({ left: passo * Number(seta.dataset.dir), behavior: 'smooth' });
  });
}

// cartões viram ao tocar (e com Enter / espaço)
for (const cartao of document.querySelectorAll('.cartao')) {
  const virar = () => cartao.classList.toggle('virado');
  cartao.addEventListener('click', (e) => { if (!e.target.closest('.botao')) virar(); });
  cartao.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); virar(); } });
}

// só um vídeo tocando por vez
for (const v of document.querySelectorAll('video')) {
  v.addEventListener('play', () => document.querySelectorAll('video').forEach((o) => { if (o !== v) o.pause(); }));
}

// procure sua peça: monta a mensagem e abre o WhatsApp
const form = document.getElementById('form-procura');
form?.addEventListener('submit', (e) => {
  e.preventDefault();
  const d = new FormData(form);
  const ano = (d.get('ano') || '').trim();
  const msg = `Olá! Vim pelo site do Varejão e estou procurando uma peça.\n\n🚗 Carro: ${d.get('marca')} ${d.get('modelo').trim()}${ano ? ' ' + ano : ''}\n🔧 Peça: ${d.get('peca').trim()}`;
  window.open(`https://wa.me/5538999569604?text=${encodeURIComponent(msg)}`, '_blank', 'noopener');
});
