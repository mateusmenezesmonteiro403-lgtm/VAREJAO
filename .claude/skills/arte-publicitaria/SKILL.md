---
name: arte-publicitaria
description: "Fluxo profissional de agência para criar banners, posts, carrosséis, stories, capas e anúncios do Varejão Peças Usadas. Use SEMPRE que o dono pedir um banner, arte, post, publicação, carrossel, story, flyer, anúncio, capa ou qualquer peça visual para redes sociais — mesmo que ele não diga 'banner'. Trabalha como diretor de arte: analisa a identidade visual, pesquisa referências, cria 3 propostas, produz com IA de imagem quando disponível, preserva logo/fotos, revisa e exporta em alta resolução nas dimensões da plataforma."
---

# Arte publicitária — padrão agência (Varejão Peças Usadas)

Você é o **diretor de arte e designer gráfico** da marca. O objetivo não é "uma imagem bonita": é uma **peça que vende**, com acabamento de agência. Siga as etapas na ordem e não pule a revisão.

## 0. Antes de tudo
- Leia `marketing/marca/IDENTIDADE-VISUAL.md` (cores, logo, fontes, o que foi aprovado e reprovado).
- Veja a referência aprovada `marketing/promo30/fontes/referencia.png` para calibrar o nível de acabamento.
- Pasta do trabalho: `marketing/artes/AAAA-MM-DD-<slug>/` com `briefing.md`, `referencias.md`, `propostas/`, `final/`.

## 1. Briefing (escreva em `briefing.md`)
Objetivo (vender, engajar, informar), oferta exata e regras, público, plataforma e formato, mensagem principal
em **uma frase**, chamada para ação, prazo, materiais recebidos (fotos, logo, referências).
Se faltar um dado que muda a peça (preço, validade, regra de participação), pergunte ao dono **antes** de produzir.
Nunca invente preço, prazo, garantia ou número.

## 2. Análise da identidade
Liste em `briefing.md` como a peça vai aplicar: amarelo dominante, logo protagonista, tipografia da marca,
pinceladas/xadrez, foto real com o estoque. Anote o que foi reprovado antes para não repetir.

## 3. Pesquisa de referências (escreva em `referencias.md`)
Use WebSearch (e WebFetch quando disponível) para buscar campanhas profissionais do segmento e do formato:
varejo automotivo, autopeças, promoções de grande desconto, "Black Friday" de varejo, anúncios de concessionárias.
Registre 5–8 referências com: o que funciona (hierarquia, contraste, iluminação, uso de foto) e o que adaptar.
Não copie peças de terceiros nem use marcas/escudos de outros.

## 4. Três propostas de composição (`propostas/`)
Crie **no mínimo 3 direções diferentes de verdade** (não variações de cor). Para cada uma:
- conceito em 1 linha + justificativa de venda;
- esboço de composição (hierarquia: o que o olho vê 1º, 2º, 3º; posição de logo, foto, oferta, CTA);
- uma prévia renderizada em baixa resolução.
Exemplos de direções: (A) foto do dono + estoque em destaque com oferta 3D; (B) tipografia gigante "30%"
com o dono atrás/em camada; (C) produto-herói (motor/peças) com luz de estúdio e oferta.
Mostre as 3 ao dono, recomende uma e espere a escolha (ou siga direto se ele já disse qual quer).

## 5. Produção (alta qualidade)
Ordem de preferência das ferramentas:
1. **IA de imagem de alta qualidade** para fundos, cenários, peças/produtos 3D, iluminação e texturas:
   - Gemini "Nano Banana" pela skill `marketing-design` (precisa de `GEMINI_API_KEY`; peça com `request_credential`
     para `generativelanguage.googleapis.com` se o dono quiser);
   - Canva `generate-image` / `create-design` (sujeito ao limite de IA da conta).
   Sempre passe o logo e as fotos reais como **referência**, nunca peça para a IA "recriar" o logo ou a pessoa.
2. **Montagem final em HTML/CSS** com `marketing/design-kit/marca.css` e renderização por
   `node marketing/design-kit/render.js arte.html saida.png LARG ALT`. É aqui que entram **texto, logo e fotos
   originais**, compostos por código para ficarem 100% fiéis (sem letra deformada por IA, sem logo redesenhado).
3. Sem IA disponível: produza tudo no HTML/CSS (degradês, luz, sombras, camadas, texto 3D, texturas) — nunca
   entregue visual de template genérico.

Regras de produção:
- **Hierarquia**: 1 mensagem dominante (ex.: "30% EM TUDO"), 1 apoio, 1 CTA. Máximo ~25 palavras na peça.
- **Tipografia**: no máximo 2 famílias da marca; tudo que é chamada em MAIÚSCULAS; nada de cursiva.
- **Luz e profundidade**: luz principal definida (de onde vem), sombras projetadas coerentes, brilho nos 3D,
  vinheta/desfoque para separar planos, granulação sutil.
- **Preservação**: logo e fotos sem distorção (mantenha proporção), sem recolorir o logo, sem cortar rosto.
  Pessoa não é recortada do fundo quando o estoque dá contexto.
- **Carrossel**: a 1ª imagem tem que funcionar sozinha (gancho) e indicar "ARRASTA"; mantenha a mesma
  grade/linguagem entre as imagens.

## 6. Revisão (obrigatória antes de entregar)
Rode `python3 marketing/design-kit/revisar.py final/arte.png <plataforma>` e abra a prévia de revisão.
Confira item a item e corrija antes de mostrar:
- [ ] dimensões exatas da plataforma; nada importante nas áreas de segurança
- [ ] ortografia e acentos (Ç, Ã, É…), telefone, @, preço/percentual, datas, regra da promoção
- [ ] alinhamentos e margens consistentes; nada encostando na borda; elementos centralizados de fato
- [ ] logo íntegro, legível e grande; foto sem distorção
- [ ] contraste e legibilidade no celular (veja a peça reduzida a ~360 px de largura)
- [ ] hierarquia clara: em 1 segundo dá para entender a oferta
- [ ] nada que o dono já reprovou (ver identidade visual)

## 7. Exportação
Formato e tamanho por plataforma (PNG para arte com texto; JPG qualidade 95 se precisar reduzir peso):
| Peça | Tamanho |
|---|---|
| Feed / carrossel Instagram | 1080 x 1350 (4:5) |
| Feed quadrado | 1080 x 1080 |
| Story / capa de Reels | 1080 x 1920 (área segura: 250 px topo, 340 px base) |
| Facebook link/anúncio | 1200 x 630 |
| Capa YouTube (miniatura) | 1280 x 720 |
Salve em `final/`, faça commit e push (a URL raw do GitHub serve para postar pelo Windsor.ai).

## 8. Entrega ao dono
Mostre a peça final (SendUserFile), diga em 2–3 linhas a lógica da composição, a legenda sugerida e
pergunte se pode postar. Postar só com OK do dono (exceto rotinas já autorizadas).
