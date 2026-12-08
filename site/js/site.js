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

// procure sua peça: o botão é um link comum (o visualizador bloqueia window.open);
// o endereço é atualizado a cada letra digitada com a mensagem pronta
const form = document.getElementById('form-procura');
const enviar = document.getElementById('procura-enviar');
if (form && enviar) {
  const montar = () => {
    const d = new FormData(form);
    const v = (k) => String(d.get(k) || '').trim();
    const carro = [v('marca'), v('modelo'), v('ano')].filter(Boolean).join(' ');
    let msg = 'Olá! Vim pelo site do Varejão e estou procurando uma peça.';
    if (carro) msg += `\n\n🚗 Carro: ${carro}`;
    if (v('peca')) msg += `\n🔧 Peça: ${v('peca')}`;
    enviar.href = `https://wa.me/5538999569604?text=${encodeURIComponent(msg)}`;
  };
  form.addEventListener('input', montar);
  form.addEventListener('change', montar);
  montar();
  // se faltar a peça ou o modelo, mostra o aviso do campo em vez de abrir o WhatsApp vazio
  enviar.addEventListener('click', (e) => {
    montar();
    if (!form.checkValidity()) { e.preventDefault(); form.reportValidity(); }
  });
  // Enter dentro de um campo também envia
  form.addEventListener('submit', (e) => { e.preventDefault(); enviar.click(); });
}
