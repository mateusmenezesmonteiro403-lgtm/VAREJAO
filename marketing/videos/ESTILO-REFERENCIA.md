# Estilo de edição de referência (aprovado pelo dono)

Fonte: `marketing/videos/referencias/ref-onetoeditor.mp4` (abertura 0–8 s, talking head). Ferramenta: HyperFrames
(skills `hyperframes`, `hyperframes-registry`, `media-use`). Analisado quadro a quadro em 01/12.

## O que faz o vídeo parecer "fluido" (e não PowerPoint)
1. **Palavra gigante ATRÁS da pessoa** (0,2–1,4 s; 4,3–5,0 s): palavra em caixa alta, enorme, empilhada/repetida
   (uma linha preenchida + linhas só com contorno), entrando deslizando na diagonal. A pessoa fica NA FRENTE
   (recorte). Sai deslizando/esvaindo.
   → registry: `caption-parallax-layers` (texto atrás do sujeito), `caption-kinetic-slam`.
2. **Legenda pequena ao lado do rosto** (1,7–7,2 s): minúscula, fonte fina e elegante, branca, 1–2 palavras por vez,
   com um **pontinho branco** que "aponta" para a fala; cada palavra surge do desfoque (blur → nítido).
   → `soft-blur-in`, `caption-weight-shift` / `caption-editorial-emphasis`.
3. **Puxada de foco** (2,6–4,1 s): a imagem inteira desfoca e escurece enquanto um **objeto 3D realista** entra
   girando no eixo Y (com halo de luz colorida), com um rótulo + seta desenhada. Depois volta o foco.
   → `rack-focus`, `transitions-blur`; objeto: foto/render realista (IA de imagem: Canva/Gemini) com recorte,
   girado em 3D por CSS (perspective + rotateY) — NÃO desenho wireframe feito por código.
4. **Palavras de destaque mistas**: "NESSE" preenchida + "VÍDEO" só contorno, deslizando por trás.
5. **Cortes com punch-in** (mudança de enquadramento a cada frase) + leve **câmera na mão** (`camera-shake` sutil,
   `cinematic-zoom`).
6. **Cartão de título** (7,3–8,4 s): fundo desfocado, título grande da série com fonte de marca + linha de apoio.
7. **Transição para outra cena**: flash/whip (`flash-through-white`, `whip-pan`), **light leak** (`light-leak`,
   `organic-light-leak-overlay`), **granulação de filme** (`grain-overlay`).
8. **Sons**: cada entrada de texto/objeto tem um som (whoosh na palavra gigante, pop no objeto, riser antes do título).

## Regras do dono (01/12)
- **TODO texto em CAIXA ALTA (maiúsculas)**, inclusive a legenda pequena ao lado do rosto (a referência usa
  minúsculas; no Varejão é sempre maiúscula).
- O editor decide, momento a momento, o melhor recurso: palavra gigante ATRÁS da pessoa, desfoque total com a
  palavra NA FRENTE, ou só a legenda — alternando para o vídeo não ficar repetitivo. Usar os efeitos
  equivalentes do HyperFrames.

## Aplicação no Varejão
- Palavras gigantes atrás do Claudenir: "DESMANCHE", "5 ANOS", "DETRAN", "30%", "VAREJÃO".
- Legenda fina ao lado do rosto, EM MAIÚSCULAS, com pontinho amarelo (#FCD106) em vez de branco.
- Objetos 3D realistas na puxada de foco: motor, caixa de marcha, porta/lataria, nota fiscal, escudo Detran
  (imagens geradas por IA realista, recortadas, girando com halo amarelo).
- Cartão de título: logo do Varejão SOBRE FUNDO AMARELO (forma livre, não círculo) + "O maior desmanche do
  noroeste mineiro".
- Tudo em português, palavras de impacto em MAIÚSCULAS; nada na frente do rosto.
