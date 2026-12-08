// Carro 3D que desmonta conforme a pessoa rola a página.
// Modelo feito do zero com formas do Three.js (sem arquivo de terceiros): cada peça é um grupo
// com um deslocamento de "explosão" próprio e um intervalo de tempo, para as peças saírem em sequência.
import * as THREE from 'three';
import { RoomEnvironment } from './vendor/RoomEnvironment.js';

const AMARELO = 0xFCD106;

export function iniciarCarro({ canvas, secao, rotulos, aoProgresso }) {
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  } catch (e) {
    return null;
  }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.toneMappingExposure = 1.0;
  renderer.outputColorSpace = THREE.SRGBColorSpace;

  const cena = new THREE.Scene();
  const pmrem = new THREE.PMREMGenerator(renderer);
  cena.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  cena.environmentIntensity = 0.55;

  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 100);

  const luz = new THREE.DirectionalLight(0xffffff, 2.2);
  luz.position.set(4, 8, 5);
  cena.add(luz);
  const luzAmb = new THREE.HemisphereLight(0xfff6d6, 0x222222, 0.6);
  cena.add(luzAmb);
  const contraLuz = new THREE.DirectionalLight(0xffe08a, 1.2);
  contraLuz.position.set(-6, 3, -4);
  cena.add(contraLuz);

  // ---------- materiais ----------
  const M = {
    pintura: new THREE.MeshPhysicalMaterial({ color: AMARELO, metalness: 0.1, roughness: 0.38, clearcoat: 0.8, clearcoatRoughness: 0.12 }),
    preto: new THREE.MeshStandardMaterial({ color: 0x151515, metalness: 0.3, roughness: 0.55 }),
    pretoBrilho: new THREE.MeshPhysicalMaterial({ color: 0x0c0c0c, metalness: 0.5, roughness: 0.25, clearcoat: 1 }),
    vidro: new THREE.MeshPhysicalMaterial({ color: 0x14202b, metalness: 0.4, roughness: 0.04, clearcoat: 1 }),
    borracha: new THREE.MeshStandardMaterial({ color: 0x1b1b1b, metalness: 0, roughness: 0.92 }),
    roda: new THREE.MeshStandardMaterial({ color: 0xd9dde2, metalness: 1, roughness: 0.22 }),
    aco: new THREE.MeshStandardMaterial({ color: 0x8c9096, metalness: 1, roughness: 0.38 }),
    aluminio: new THREE.MeshStandardMaterial({ color: 0xbfc4ca, metalness: 0.9, roughness: 0.45 }),
    ferro: new THREE.MeshStandardMaterial({ color: 0x3d4045, metalness: 0.8, roughness: 0.55 }),
    mola: new THREE.MeshStandardMaterial({ color: 0xc62828, metalness: 0.5, roughness: 0.35 }),
    farol: new THREE.MeshPhysicalMaterial({ color: 0xffffff, emissive: 0xfff3c4, emissiveIntensity: 0.9, metalness: 0.2, roughness: 0.05, clearcoat: 1 }),
    lanterna: new THREE.MeshPhysicalMaterial({ color: 0xb3121b, emissive: 0x8a0008, emissiveIntensity: 0.8, roughness: 0.15, clearcoat: 1 }),
    banco: new THREE.MeshStandardMaterial({ color: 0x1e1e1e, roughness: 0.8 }),
    faixa: new THREE.MeshStandardMaterial({ color: AMARELO, roughness: 0.6 }),
  };

  // ---------- utilitários de forma ----------
  function extrudar(pontos, profundidade, bevel = 0.012) {
    const forma = new THREE.Shape(pontos.map(([x, y]) => new THREE.Vector2(x, y)));
    const g = new THREE.ExtrudeGeometry(forma, {
      depth: profundidade, bevelEnabled: bevel > 0, bevelThickness: bevel, bevelSize: bevel, bevelSegments: 3, curveSegments: 24,
    });
    g.translate(0, 0, -profundidade / 2);
    g.computeVertexNormals();
    return g;
  }
  // faixa fina que acompanha uma linha (capô, teto, tampa do porta-malas)
  function chapa(linha, espessura, largura) {
    const cima = linha.map(([x, y]) => [x, y]);
    const baixo = linha.slice().reverse().map(([x, y]) => [x, y - espessura]);
    return extrudar(cima.concat(baixo), largura, 0.01);
  }
  function retArredondado(w, h, r) {
    const s = new THREE.Shape();
    s.moveTo(-w / 2 + r, -h / 2);
    s.lineTo(w / 2 - r, -h / 2); s.quadraticCurveTo(w / 2, -h / 2, w / 2, -h / 2 + r);
    s.lineTo(w / 2, h / 2 - r); s.quadraticCurveTo(w / 2, h / 2, w / 2 - r, h / 2);
    s.lineTo(-w / 2 + r, h / 2); s.quadraticCurveTo(-w / 2, h / 2, -w / 2, h / 2 - r);
    s.lineTo(-w / 2, -h / 2 + r); s.quadraticCurveTo(-w / 2, -h / 2, -w / 2 + r, -h / 2);
    return s;
  }
  function caixaArredondada(w, h, d, r, mat) {
    const g = new THREE.ExtrudeGeometry(retArredondado(w, h, r), { depth: d - 2 * r * 0.6, bevelEnabled: true, bevelThickness: r * 0.6, bevelSize: r * 0.6, bevelSegments: 3, curveSegments: 8 });
    g.translate(0, 0, -(d - 2 * r * 0.6) / 2);
    return new THREE.Mesh(g, mat);
  }
  function caixa(w, h, d, mat) { return new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat); }
  function cilindro(rt, rb, h, mat, seg = 32) { return new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, seg), mat); }

  // recorta um polígono para ficar entre x = a e x = b (Sutherland–Hodgman)
  function recortar(poli, a, b) {
    const corta = (pts, dentro, inter) => {
      const out = [];
      for (let i = 0; i < pts.length; i++) {
        const p = pts[i], q = pts[(i + 1) % pts.length];
        const pi = dentro(p), qi = dentro(q);
        if (pi) out.push(p);
        if (pi !== qi) out.push(inter(p, q));
      }
      return out;
    };
    const interX = (x) => (p, q) => [x, p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0])];
    let r = corta(poli, (p) => p[0] >= a, interX(a));
    r = corta(r, (p) => p[0] <= b, interX(b));
    return r;
  }

  // ---------- montagem do carro ----------
  const carro = new THREE.Group();
  cena.add(carro);
  const pecas = []; // { obj, base: Vector3, rotBase, desloc, giro, ini, fim }

  function peca(obj, desloc, giro = [0, 0, 0], ini = 0.1, fim = 0.8) {
    carro.add(obj);
    pecas.push({
      obj,
      base: obj.position.clone(),
      rotBase: obj.rotation.clone(),
      desloc: new THREE.Vector3(...desloc),
      giro: new THREE.Vector3(...giro),
      ini, fim,
    });
    return obj;
  }

  // silhueta lateral (parte de baixo da carroceria) com os arcos das rodas
  const RODA_X = 1.32, RODA_Y = 0.34, RAIO_ARCO = 0.41;
  function arco(cx, de, ate, n = 14) {
    const pts = [];
    for (let i = 0; i <= n; i++) {
      const t = Math.PI - (Math.PI * i) / n;
      pts.push([cx + RAIO_ARCO * Math.cos(t), 0.30 + (RAIO_ARCO + 0.02) * Math.sin(t)]);
    }
    return pts;
  }
  const silhueta = [
    [-2.02, 0.30],
    ...arco(-RODA_X),
    ...arco(RODA_X),
    [2.03, 0.30], [2.07, 0.50], [2.06, 0.64], [2.0, 0.78], [1.9, 0.845], [1.0, 0.925],
    [-1.45, 0.975], [-1.9, 0.94], [-2.04, 0.86], [-2.08, 0.62], [-2.07, 0.40],
  ];
  const LARG = 0.86; // meia largura
  const ESP = 0.05;
  const trechos = [
    { nome: 'paralama', a: 0.99, b: 2.12, d: [0.5, 0.15, 1.5], ini: 0.18, fim: 0.62 },
    { nome: 'porta', a: -0.31, b: 0.975, d: [0.05, 0.25, 1.85], ini: 0.12, fim: 0.58 },
    { nome: 'portaTras', a: -1.24, b: -0.33, d: [-0.1, 0.2, 1.7], ini: 0.14, fim: 0.6 },
    { nome: 'lateralTras', a: -2.12, b: -1.26, d: [-0.55, 0.15, 1.5], ini: 0.18, fim: 0.62 },
  ];
  const ref = {};
  for (const lado of [1, -1]) {
    for (const t of trechos) {
      const poli = recortar(silhueta, t.a, t.b);
      const m = new THREE.Mesh(extrudar(poli, ESP, 0.008), M.pintura);
      m.position.z = lado * (LARG - ESP / 2);
      peca(m, [t.d[0], t.d[1], lado * t.d[2]], [0, lado * (t.nome.startsWith('porta') ? 0.25 : 0.12), 0], t.ini, t.fim);
      if (lado === 1) ref[t.nome] = m;
    }
    // maçaneta
    const mac = caixa(0.14, 0.025, 0.02, M.preto);
    mac.position.set(0.55, 0.82, lado * (LARG + 0.01));
    peca(mac, [0.05, 0.25, lado * 1.86], [0, 0, 0], 0.12, 0.58);
    // retrovisor
    const ret = new THREE.Group();
    const haste = caixa(0.06, 0.04, 0.1, M.preto); haste.position.z = lado * 0.05; ret.add(haste);
    const capa = caixaArredondada(0.08, 0.12, 0.17, 0.03, M.pintura); capa.position.set(-0.01, 0.03, lado * 0.15); ret.add(capa);
    ret.position.set(0.93, 0.98, lado * LARG);
    peca(ret, [0.2, 0.45, lado * 2.3], [0, lado * 0.8, 0], 0.08, 0.5);
    if (lado === 1) ref.retrovisor = ret;
  }

  // capô
  const capo = new THREE.Mesh(chapa([[0.99, 0.94], [1.5, 0.905], [1.9, 0.86], [2.01, 0.8]], 0.035, LARG * 2 - 0.08), M.pintura);
  peca(capo, [0.7, 2.0, 0], [0, 0, 0.55], 0.25, 0.72);
  // tampa do porta-malas
  const tampa = new THREE.Mesh(chapa([[-1.46, 0.99], [-1.75, 0.975], [-1.95, 0.95], [-2.06, 0.86]], 0.035, LARG * 2 - 0.08), M.pintura);
  peca(tampa, [-0.7, 1.8, 0], [0, 0, -0.55], 0.25, 0.72);

  // cabine (vidros) + teto
  const cabine = new THREE.Group();
  const vidros = new THREE.Mesh(extrudar([[0.99, 0.92], [0.32, 1.32], [0.16, 1.36], [-1.0, 1.38], [-1.16, 1.35], [-1.47, 0.97]], 1.44, 0.03), M.vidro);
  cabine.add(vidros);
  const teto = new THREE.Mesh(chapa([[0.36, 1.33], [0.16, 1.385], [-1.0, 1.405], [-1.2, 1.36]], 0.04, 1.5), M.pintura);
  cabine.add(teto);
  for (const lado of [1, -1]) {
    const colunaB = caixa(0.07, 0.42, 0.03, M.pretoBrilho);
    colunaB.position.set(-0.32, 1.17, lado * 0.745); colunaB.rotation.z = -0.05;
    cabine.add(colunaB);
    for (const [x0, y0, x1, y1] of [[0.99, 0.94, 0.32, 1.34], [-1.47, 0.98, -1.16, 1.37]]) {
      const len = Math.hypot(x1 - x0, y1 - y0);
      const col = caixa(len, 0.05, 0.05, M.pintura);
      col.position.set((x0 + x1) / 2, (y0 + y1) / 2, lado * 0.74);
      col.rotation.z = Math.atan2(y1 - y0, x1 - x0);
      cabine.add(col);
    }
  }
  peca(cabine, [0, 2.45, 0], [0, 0, 0.12], 0.3, 0.78);
  ref.cabine = cabine;

  // frente: painel, grade, faróis, para-choque
  const painelFrente = caixa(0.06, 0.42, 1.5, M.preto);
  painelFrente.position.set(2.04, 0.58, 0);
  peca(painelFrente, [1.3, 0.3, 0], [0, 0, 0], 0.05, 0.5);
  const grade = new THREE.Group();
  for (let i = 0; i < 4; i++) {
    const f = caixa(0.03, 0.025, 0.72, M.pretoBrilho);
    f.position.set(0, i * 0.055, 0); grade.add(f);
  }
  const frisoGrade = caixa(0.035, 0.03, 0.78, M.pintura); frisoGrade.position.set(0.005, 0.2, 0); grade.add(frisoGrade);
  grade.position.set(2.08, 0.5, 0);
  peca(grade, [1.9, 0.5, 0], [0, 0, 0], 0.05, 0.5);
  const parachoqueF = new THREE.Mesh(new THREE.ExtrudeGeometry(retArredondado(0.2, 0.2, 0.07), { depth: 1.72, bevelEnabled: true, bevelThickness: 0.02, bevelSize: 0.02, bevelSegments: 2 }), M.pretoBrilho);
  parachoqueF.geometry.translate(0, 0, -0.86);
  parachoqueF.position.set(2.1, 0.36, 0);
  peca(parachoqueF, [1.9, -0.15, 0], [0, 0, 0], 0.02, 0.42);
  for (const lado of [1, -1]) {
    const f = caixaArredondada(0.07, 0.12, 0.38, 0.03, M.farol);
    f.position.set(2.05, 0.69, lado * 0.6);
    peca(f, [2.2, 0.55, lado * 0.35], [0, 0, 0], 0.03, 0.45);
    if (lado === 1) ref.farol = f;
    const l = caixaArredondada(0.06, 0.13, 0.34, 0.03, M.lanterna);
    l.position.set(-2.08, 0.74, lado * 0.62);
    peca(l, [-2.1, 0.55, lado * 0.35], [0, 0, 0], 0.03, 0.45);
  }
  // traseira
  const painelTras = caixa(0.05, 0.4, 1.56, M.pintura);
  painelTras.position.set(-2.06, 0.6, 0);
  peca(painelTras, [-1.3, 0.3, 0], [0, 0, 0], 0.05, 0.5);
  const parachoqueT = parachoqueF.clone();
  parachoqueT.position.set(-2.12, 0.37, 0);
  peca(parachoqueT, [-1.9, -0.15, 0], [0, 0, 0], 0.02, 0.42);

  // chassi (fica no lugar)
  for (const z of [0.5, -0.5]) {
    const longarina = caixa(3.9, 0.09, 0.09, M.ferro);
    longarina.position.set(0, 0.28, z);
    carro.add(longarina);
  }
  for (const x of [1.75, 0.6, -0.6, -1.75]) {
    const travessa = caixa(0.08, 0.07, 1.0, M.ferro);
    travessa.position.set(x, 0.28, 0);
    carro.add(travessa);
  }
  const assoalho = caixa(2.5, 0.03, 1.5, M.preto);
  assoalho.position.set(-0.3, 0.33, 0);
  carro.add(assoalho);
  for (const x of [RODA_X, -RODA_X]) {
    const eixo = cilindro(0.028, 0.028, 1.5, M.aco, 12);
    eixo.rotation.x = Math.PI / 2; eixo.position.set(x, RODA_Y, 0);
    carro.add(eixo);
  }

  // rodas
  function criarRoda(lado) {
    const g = new THREE.Group();
    const perfil = [[0.215, -0.11], [0.29, -0.118], [0.325, -0.105], [0.342, -0.07], [0.345, 0], [0.342, 0.07], [0.325, 0.105], [0.29, 0.118], [0.215, 0.11]]
      .map(([r, y]) => new THREE.Vector2(r, y));
    const pneu = new THREE.Mesh(new THREE.LatheGeometry(perfil, 56), M.borracha);
    pneu.rotation.x = Math.PI / 2; g.add(pneu);
    const aro = cilindro(0.218, 0.218, 0.2, M.roda, 40); aro.rotation.x = Math.PI / 2; g.add(aro);
    const fundo = cilindro(0.19, 0.19, 0.205, M.ferro, 32); fundo.rotation.x = Math.PI / 2; g.add(fundo);
    for (let i = 0; i < 5; i++) {
      const raio = caixa(0.17, 0.045, 0.03, M.roda);
      const a = (i / 5) * Math.PI * 2;
      raio.position.set(Math.cos(a) * 0.1, Math.sin(a) * 0.1, 0.105);
      raio.rotation.z = a; g.add(raio);
    }
    const cubo = cilindro(0.055, 0.055, 0.04, M.aco, 20); cubo.rotation.x = Math.PI / 2; cubo.position.z = 0.115; g.add(cubo);
    const disco = cilindro(0.17, 0.17, 0.02, M.aco, 32); disco.rotation.x = Math.PI / 2; disco.position.z = -0.06; g.add(disco);
    const pinca = caixaArredondada(0.12, 0.08, 0.06, 0.02, M.mola); pinca.position.set(0, 0.15, -0.03); g.add(pinca);
    if (lado < 0) g.scale.z = -1;
    return g;
  }
  const rodas = [];
  for (const x of [RODA_X, -RODA_X]) {
    for (const lado of [1, -1]) {
      const r = criarRoda(lado);
      r.position.set(x, RODA_Y, lado * 0.75);
      peca(r, [x > 0 ? 0.35 : -0.35, -0.1, lado * 1.75], [0, 0, x > 0 ? -2.4 : 2.4], 0.2, 0.7);
      rodas.push(r);
      if (x > 0 && lado === 1) ref.roda = r;
    }
  }

  // suspensão (mola + amortecedor)
  class Helice extends THREE.Curve {
    getPoint(t, alvo = new THREE.Vector3()) {
      const a = t * Math.PI * 2 * 6;
      return alvo.set(Math.cos(a) * 0.065, t * 0.32 - 0.16, Math.sin(a) * 0.065);
    }
  }
  const geoMola = new THREE.TubeGeometry(new Helice(), 220, 0.013, 6, false);
  for (const x of [RODA_X, -RODA_X]) {
    for (const lado of [1, -1]) {
      const s = new THREE.Group();
      s.add(new THREE.Mesh(geoMola, M.mola));
      s.add(cilindro(0.026, 0.026, 0.46, M.aco, 14));
      const prato = cilindro(0.085, 0.085, 0.015, M.ferro, 20); prato.position.y = 0.17; s.add(prato);
      s.position.set(x - (x > 0 ? 0.04 : -0.04), 0.6, lado * 0.52);
      peca(s, [0, 0.9, lado * 1.15], [lado * 0.25, 0, 0], 0.32, 0.8);
      if (x < 0 && lado === 1) ref.suspensao = s;
    }
  }

  // motor
  const motor = new THREE.Group();
  const bloco = caixaArredondada(0.48, 0.3, 0.58, 0.03, M.ferro); motor.add(bloco);
  const cabecote = caixaArredondada(0.44, 0.1, 0.56, 0.02, M.aluminio); cabecote.position.y = 0.2; motor.add(cabecote);
  const tampaValv = caixaArredondada(0.36, 0.08, 0.5, 0.035, M.pretoBrilho); tampaValv.position.y = 0.29; motor.add(tampaValv);
  const faixaTampa = caixa(0.08, 0.012, 0.44, M.faixa); faixaTampa.position.y = 0.335; motor.add(faixaTampa);
  for (let i = 0; i < 4; i++) {
    const tubo = new THREE.Mesh(new THREE.TorusGeometry(0.12, 0.022, 10, 20, Math.PI / 2), M.aluminio);
    tubo.position.set(-0.2, 0.12, -0.21 + i * 0.14); tubo.rotation.set(0, 0, Math.PI / 2);
    motor.add(tubo);
    const esc = new THREE.Mesh(new THREE.TorusGeometry(0.1, 0.02, 10, 20, Math.PI / 2), M.aco);
    esc.position.set(0.22, 0.06, -0.21 + i * 0.14); esc.rotation.set(0, 0, -Math.PI);
    motor.add(esc);
  }
  const coletor = cilindro(0.04, 0.04, 0.56, M.aluminio, 16); coletor.rotation.x = Math.PI / 2; coletor.position.set(-0.32, 0.24, 0); motor.add(coletor);
  const alternador = cilindro(0.07, 0.07, 0.12, M.aluminio, 24); alternador.rotation.x = Math.PI / 2; alternador.position.set(0.18, -0.05, 0.3); motor.add(alternador);
  const polia = cilindro(0.09, 0.09, 0.03, M.aco, 28); polia.rotation.x = Math.PI / 2; polia.position.set(0, -0.08, 0.31); motor.add(polia);
  const filtro = cilindro(0.045, 0.045, 0.1, M.mola, 16); filtro.position.set(0.25, -0.12, -0.1); filtro.rotation.z = Math.PI / 2; motor.add(filtro);
  motor.position.set(1.52, 0.55, 0);
  peca(motor, [0.35, 1.75, 0], [0, 0.6, 0], 0.4, 0.88);
  ref.motor = motor;

  // câmbio
  const cambio = new THREE.Group();
  const sino = cilindro(0.2, 0.13, 0.32, M.aluminio, 32); sino.rotation.z = Math.PI / 2; cambio.add(sino);
  const caixaC = caixaArredondada(0.3, 0.18, 0.22, 0.04, M.aluminio); caixaC.position.x = -0.28; cambio.add(caixaC);
  const saida = cilindro(0.04, 0.04, 0.2, M.aco, 16); saida.rotation.z = Math.PI / 2; saida.position.x = -0.52; cambio.add(saida);
  const alavanca = cilindro(0.012, 0.012, 0.3, M.aco, 8); alavanca.position.set(-0.3, 0.22, 0); cambio.add(alavanca);
  const bola = new THREE.Mesh(new THREE.SphereGeometry(0.035, 16, 12), M.pretoBrilho); bola.position.set(-0.3, 0.38, 0); cambio.add(bola);
  cambio.position.set(1.0, 0.5, 0);
  peca(cambio, [-0.1, 1.0, 0.9], [0, -0.5, 0], 0.45, 0.9);
  ref.cambio = cambio;

  // radiador e bateria
  const radiador = new THREE.Group();
  const nucleo = caixa(0.05, 0.36, 1.1, M.ferro); radiador.add(nucleo);
  for (let i = 0; i < 9; i++) { const a = caixa(0.055, 0.008, 1.1, M.aluminio); a.position.y = -0.16 + i * 0.04; radiador.add(a); }
  radiador.position.set(1.92, 0.58, 0);
  peca(radiador, [1.0, 1.25, 0], [0, 0, 0], 0.38, 0.84);
  const bateria = new THREE.Group();
  bateria.add(caixaArredondada(0.2, 0.17, 0.26, 0.02, M.preto));
  const pos = cilindro(0.018, 0.018, 0.03, M.mola, 10); pos.position.set(0.05, 0.1, 0.08); bateria.add(pos);
  const neg = cilindro(0.018, 0.018, 0.03, M.pretoBrilho, 10); neg.position.set(0.05, 0.1, -0.08); bateria.add(neg);
  bateria.position.set(1.72, 0.74, 0.52);
  peca(bateria, [0.8, 1.6, 1.0], [0, 0.6, 0], 0.4, 0.86);

  // interior
  function banco(largura) {
    const g = new THREE.Group();
    const assento = caixaArredondada(0.46, 0.11, largura, 0.04, M.banco); g.add(assento);
    const encosto = caixaArredondada(0.11, 0.55, largura, 0.04, M.banco); encosto.position.set(-0.24, 0.3, 0); encosto.rotation.z = 0.18; g.add(encosto);
    const listra = caixa(0.02, 0.4, 0.06, M.faixa); listra.position.set(-0.18, 0.3, 0); listra.rotation.z = 0.18; g.add(listra);
    return g;
  }
  for (const lado of [1, -1]) {
    const b = banco(0.44);
    const apoio = caixaArredondada(0.08, 0.13, 0.26, 0.03, M.banco); apoio.position.set(-0.36, 0.66, 0); apoio.rotation.z = 0.18; b.add(apoio);
    b.position.set(0.2, 0.46, lado * 0.36);
    peca(b, [0.1, 1.35, lado * 0.55], [0, 0, 0.2], 0.48, 0.92);
    if (lado === 1) ref.banco = b;
  }
  const traseiro = banco(1.28); traseiro.position.set(-0.85, 0.46, 0); ref.bancoTras = traseiro;
  peca(traseiro, [-0.4, 1.3, 0], [0, 0, 0.2], 0.5, 0.94);
  const painel = new THREE.Group();
  const corpoPainel = caixaArredondada(0.3, 0.2, 1.42, 0.05, M.preto); painel.add(corpoPainel);
  const volante = new THREE.Mesh(new THREE.TorusGeometry(0.15, 0.022, 12, 36), M.pretoBrilho);
  volante.position.set(-0.24, 0.0, 0.36); volante.rotation.y = Math.PI / 2; volante.rotation.x = 0.0; volante.rotation.z = 0;
  const volanteGrupo = new THREE.Group(); volanteGrupo.add(volante); volanteGrupo.rotation.z = -0.45; painel.add(volanteGrupo);
  const centro = cilindro(0.045, 0.045, 0.04, M.faixa, 18); centro.rotation.z = Math.PI / 2; centro.position.set(-0.24, 0, 0.36); volanteGrupo.add(centro);
  painel.position.set(0.82, 0.86, 0);
  peca(painel, [0.6, 1.9, -0.4], [0, 0, 0.3], 0.46, 0.9);

  // escapamento
  const escap = new THREE.Group();
  const cano = cilindro(0.03, 0.03, 2.9, M.aco, 12); cano.rotation.z = Math.PI / 2; escap.add(cano);
  const abafador = cilindro(0.1, 0.1, 0.5, M.aco, 20); abafador.rotation.z = Math.PI / 2; abafador.position.x = -0.95; escap.add(abafador);
  escap.position.set(-0.6, 0.2, 0.42);
  peca(escap, [-0.3, -0.55, 0.6], [0, 0, 0], 0.3, 0.8);

  // sombra de contato no chão
  const tex = (() => {
    const c = document.createElement('canvas'); c.width = c.height = 256;
    const g = c.getContext('2d');
    const gr = g.createRadialGradient(128, 128, 10, 128, 128, 128);
    gr.addColorStop(0, 'rgba(0,0,0,0.55)'); gr.addColorStop(0.55, 'rgba(0,0,0,0.25)'); gr.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = gr; g.fillRect(0, 0, 256, 256);
    return new THREE.CanvasTexture(c);
  })();
  const sombra = new THREE.Mesh(new THREE.PlaneGeometry(5.6, 2.8), new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false }));
  sombra.rotation.x = -Math.PI / 2; sombra.position.y = 0.002;
  cena.add(sombra);
  carro.position.y = 0;

  // ---------- rótulos (HTML) ----------
  const ancoras = {
    motor: ref.motor, cambio: ref.cambio, roda: ref.roda, suspensao: ref.suspensao,
    lataria: ref.porta, farol: ref.farol, banco: ref.bancoTras,
  };
  const v = new THREE.Vector3();

  // ---------- interação ----------
  let alvoP = 0, p = 0;
  let giroUsuario = 0, velGiro = 0, arrastando = false, ultimoX = 0, inicioX = 0, inicioY = 0, decidiu = false, horizontal = false;
  let tempo = 0;
  const reduzido = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  canvas.addEventListener('pointerdown', (e) => {
    arrastando = true; decidiu = false; horizontal = e.pointerType === 'mouse';
    ultimoX = inicioX = e.clientX; inicioY = e.clientY; velGiro = 0;
  });
  window.addEventListener('pointermove', (e) => {
    if (!arrastando) return;
    if (!decidiu && e.pointerType !== 'mouse') {
      const dx = Math.abs(e.clientX - inicioX), dy = Math.abs(e.clientY - inicioY);
      if (dx + dy > 8) { decidiu = true; horizontal = dx > dy; }
    }
    if (!horizontal) return;
    const dx = e.clientX - ultimoX; ultimoX = e.clientX;
    velGiro = dx * 0.008;
    giroUsuario += velGiro;
    sujo = true;
  });
  window.addEventListener('pointerup', () => { arrastando = false; });
  window.addEventListener('pointercancel', () => { arrastando = false; });

  function lerScroll() {
    const r = secao.getBoundingClientRect();
    const total = r.height - window.innerHeight;
    alvoP = total > 0 ? Math.min(1, Math.max(0, -r.top / total)) : 0;
    sujo = true;
  }
  window.addEventListener('scroll', lerScroll, { passive: true });

  function redimensionar() {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    sujo = true;
  }
  new ResizeObserver(redimensionar).observe(canvas);

  const suave = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

  let sujo = true;
  let visivel = true;
  new IntersectionObserver(([en]) => { visivel = en.isIntersecting; }).observe(canvas);

  function quadro(ms) {
    requestAnimationFrame(quadro);
    if (!visivel) return;
    const dt = Math.min(0.05, (ms - (tempo || ms)) / 1000); tempo = ms;
    const antes = p;
    p += (alvoP - p) * Math.min(1, dt * 7);
    if (Math.abs(alvoP - p) < 0.0005) p = alvoP;
    if (!arrastando && Math.abs(velGiro) > 0.0001) { giroUsuario += velGiro; velGiro *= 0.92; sujo = true; }
    const parado = p < 0.02 && !reduzido;
    if (!sujo && antes === p && !parado) return;
    sujo = false;

    const exp = suave(0.06, 0.82, p); // quanto já desmontou
    for (const pc of pecas) {
      const k = suave(pc.ini, pc.fim, exp);
      pc.obj.position.copy(pc.base).addScaledVector(pc.desloc, k);
      pc.obj.rotation.set(pc.rotBase.x + pc.giro.x * k, pc.rotBase.y + pc.giro.y * k, pc.rotBase.z + pc.giro.z * k);
    }
    sombra.material.opacity = 1 - exp * 0.6;
    sombra.scale.setScalar(1 + exp * 0.8);

    // câmera: começa em 3/4 de frente, sobe e gira enquanto desmonta
    const retrato = camera.aspect < 0.9;
    const giroAuto = parado ? Math.sin(ms / 2600) * 0.12 : 0;
    const yaw = 0.62 - exp * 1.05 + giroUsuario + giroAuto;
    const elev = 0.16 + exp * 0.42;
    const dist = (retrato ? 17 : 9.2) + exp * (retrato ? 11 : 7.4);
    const alvoY = 0.62 + exp * 1.05;
    camera.position.set(Math.sin(yaw) * Math.cos(elev) * dist, alvoY + Math.sin(elev) * dist, Math.cos(yaw) * Math.cos(elev) * dist);
    camera.lookAt(0, alvoY, 0);
    // desloca o carro na tela: no computador começa à direita (texto à esquerda);
    // no celular começa embaixo (texto em cima); no fim sobe para dar lugar ao texto de baixo
    const w0 = canvas.clientWidth, h0 = canvas.clientHeight;
    const largo = camera.aspect > 1.15;
    const inicio = 1 - suave(0.0, 0.35, exp);
    const fimK = suave(0.75, 1, exp);
    const offX = largo ? -0.16 * w0 * inicio : 0;
    const offY = (retrato ? -0.22 * h0 * inicio : 0) + (retrato ? 0.17 : 0.11) * h0 * fimK;
    camera.setViewOffset(w0, h0, offX, offY, w0, h0);
    renderer.render(cena, camera);

    // rótulos
    const mostra = suave(0.72, 0.86, exp);
    const w = canvas.clientWidth, h = canvas.clientHeight;
    for (const el of rotulos) {
      const alvo = ancoras[el.dataset.peca];
      if (!alvo) continue;
      alvo.getWorldPosition(v); v.project(camera);
      const meia = el.offsetWidth / 2 + 8;
      const px = Math.min(w - meia, Math.max(meia, (v.x * 0.5 + 0.5) * w));
      el.style.transform = `translate(${px}px, ${(-v.y * 0.5 + 0.5) * h}px)`;
      el.style.opacity = mostra;
      el.style.visibility = mostra > 0.01 ? 'visible' : 'hidden';
    }
    if (aoProgresso) aoProgresso(p, exp);
  }
  lerScroll();
  redimensionar();
  requestAnimationFrame(quadro);
  return { cena, renderer };
}
