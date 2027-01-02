# Regras de postagem do @varejao_pecas_usadas (definidas pelo dono)

1. **Tudo que for postado no feed/Reels também vai para o Story**, logo depois da postagem.
   - Vídeo: `create_story` com o mesmo `video_url` (Story aceita vídeo de 3 a 60 s, até 100 MB).
     Se o vídeo passar de 60 s, poste no Story só os primeiros 59 s (corte com ffmpeg, commit, URL nova).
   - Imagem: `create_story` com a imagem em 9:16 (gere uma versão 1080x1920 se a original não for vertical).
   - Story não leva legenda: a chamada e o WhatsApp já estão no próprio vídeo/arte.
2. Story de bom dia: todo dia de segunda a sábado às ~7h30 (ROTINA-STORY.md). Domingo a loja fecha.
3. Reel do Zé Pistão: 18h, com autorização do dono para postar sozinho.
4. Nunca apagar posts, comentários ou mensagens sem autorização do dono.
5. Toda legenda de post termina com: WhatsApp (38) 99956-9604, endereço (Av. Castelo Branco - De Lourdes, em frente
   ao viaduto), **"📦 ENVIAMOS PARA TODO O BRASIL"** e **"✅ GARANTIA DE 90 DIAS"** (pedido do dono, 07/12).
6. **Todo roteiro de vídeo (Claudenir e Zé Pistão) fala em voz alta, perto do fim: "entregamos para todo o Brasil" e
   "com garantia"** (ex.: "…com garantia de 90 dias, e a gente entrega pra todo o Brasil!"). O cartão final também mostra.
   Respostas de comentário e mensagens de direct também citam a entrega para todo o Brasil e a garantia.

- Exceção (02/12): o vídeo institucional do Claudenir vai **só no Reel**, sem Story automático. O dono reposta no
  Story à noite por conta própria (quem vê no Story nem sempre assiste o vídeo inteiro quando aparece no feed).

- **Facebook (02/12, reforçado pelo filho do dono em 10/12): TUDO que subir num, sobe no outro.** Página
  "Varejão Peças Usadas" conectada em 10/12 (Windsor `facebook_organic`, account `1385141564691869`).
  - Reel/vídeo → `create_reel` (3 a 90 s, 9:16; acima de 90 s use `create_video_post`), com a mesma legenda.
  - Foto/arte → `create_photo_post`; carrossel → `create_multi_photo_post`.
  - Story de imagem → `create_photo_story`; Story de vídeo → `create_video_story` (até 60 s).
  - Na legenda do Facebook, troque "SIGA O @varejao_pecas_usadas" por "SEGUE A PÁGINA DO VAREJÃO" e escreva os
    parceiros pelo nome (o @ do Instagram não vira link no Facebook). O resto fica igual.
  - Postar no Facebook logo depois do Instagram (mesmo horário ou até 30 min depois). Reels do Facebook não podem ser
    agendados pela API: use um lembrete (send_later) para postar na hora.
  - Horários bons no Facebook (pesquisa 10/12): ter–qui, 12h–14h e 17h–20h; fim de semana rende menos.
- Carrossel da corda (03/12): só no feed, sem Story (pedido do usuário). Carrosséis: confirmar com o usuário se vão pro Story.
- Sábado: vídeo do Zé Pistão desejando feliz fim de semana, sempre com uma pergunta simples pra comentar (pedido do dono, 05/12). Plano: videos/planos/fdsNN.json.
- Toda legenda leva uma pergunta pra comentar (os primeiros comentários vieram assim, 03/12).
- Zé Pistão nos vídeos do Canva: reforçar SEMPRE no pedido 'desenho 3D (cartoon), olhos grandes, NÃO realista' e 'boné PRETO com aba AMARELA e logo'. Sem isso ele sai realista e com boné amarelo (o dono reparou em 05/12).

## Horários (definido pelo dono em 06/12)
- **Grade diária (filho do dono, 12/12; em teste a partir de 15/12): 3 posts por dia = 2 Reels + 1 post de feed.**
  - 9h: Reel do Zé Pistão (horário de menos movimento fica com o Zé).
  - 12h: carrossel do assunto do dia. **18h: Reel principal** (carro ou peças), que é o pico de seguidores ativos
    (atualizado pelo filho do dono em 13/12, com base nos "Horários mais ativos"). Carrossel e Reel sempre no mesmo dia.
  - Dias alternados: ter e qui = CARRO novo no pátio (vídeo + carrossel das peças dele);
    qua e sex = PEÇAS específicas (ex.: motores, caixas, portas, faróis), vídeo + carrossel.
  - Comparar o alcance da semana: se posts no mesmo dia estiverem roubando alcance um do outro, espaçar mais.
- **Vídeos do Claudenir: meio-dia (12h)**. Só Reels; o dono reposta no Story.
- **Zé Pistão: vídeo TODO DIA às 9h** (seg–sáb; antes era 18h, mudou com a grade de 13/12), no Reels e no Story. Sábado é o "feliz fim de semana".
- **Essência do Zé Pistão (filho do dono, 10/12):** o Zé é DICA do dia a dia com o carro. O vídeo inteiro é gancho + dica útil (sinal de defeito, cuidado, cilada); a promoção ou a loja entram SÓ no final, em uma frase. Vídeo do Zé que é só propaganda foge da proposta.
- Semana de campanha da promoção 30% (07–14/12, estendida por causa do feriado de 08/12): ver `campanhas/2026-12-promo30.md`.

## Mensagens de preço pro cliente (direct/WhatsApp, pedido do dono 07/12)
- Valor **nunca no meio do texto**: em linhas separadas, sempre com centavos (R$ 380,00), assim:
  ❌ De: R$ 380,00 / ✅ Por: R$ 266,00 (30% OFF) / 💰 Você economiza: R$ 114,00
- Sempre destacar a economia. Terminar com entrega pra todo o Brasil, garantia, "só até segunda (14/12)" e uma pergunta.

### Horários mais ativos dos seguidores (Instagram, print do Mateus em 13/12, 1.339 seguidores)
| Dia | 6h | 9h | 12h | 15h | 18h | 21h |
|---|---|---|---|---|---|---|
| Seg | 148 | 175 | 181 | 179 | **198** | 153 |
| Ter | 146 | 172 | 182 | 177 | **198** | 155 |
| Qua | 155 | 177 | 187 | 182 | **203** | 160 |
| Qui | 233 | 260 | 273 | 262 | **283** | 244 |
| Sex | 232 | 271 | 294 | 273 | **298** | 259 |
| Sáb | 127 | 161 | 175 | 167 | **177** | 154 |
| Dom | 106 | 165 | **176** | 169 | 174 | 153 |
- 18h é o pico em todos os dias úteis; 12h vem logo atrás (~92%); 9h ainda é bom (~88%); 21h cai (~78%).
- Quinta e sexta têm ~45% mais seguidores ativos que os outros dias: conteúdo mais forte vai nesses dias.
- Domingo: 12h e 18h empatados.

## Não repetir material (pedido do Mateus, 14/12)
- Não reaproveitar foto, vídeo, corte ou frame que já foi postado. Material antigo só quando o Mateus AVISAR que não deu para produzir.
- Quando o dono disser que vai mandar a foto, ESPERAR a foto.

## Peças de urgência (acabando, último dia, últimas horas)
- Tem que ser DIFERENTE do Story padrão de bom dia/promoção: ninguém lê peça cheia.
- Enxugar: 1 frase gigante (ex.: "ACABA HOJE ÀS 18H") + no máximo 1 apoio. Sem rodapé cheio, sem lista de informações.
- Ênfase visual forte (contraste, tamanho, cor de alerta) para quem passa o dedo rápido entender em 1 segundo.

## Chamada para o WhatsApp (pedido do Mateus, 14/12)
- Em vídeo do Claudenir, a chamada principal é: "CHAMA NO WHATSAPP: O LINK TÁ AQUI NA BIO!" (falada devagar, apontando para cima).

## Endereço oficial para cliente (definido pelo Mateus, 15/12)
- Sempre: AV. CASTELO BRANCO - DE LOURDES, UNAÍ-MG (EM FRENTE AO VIADUTO) + link "Como chegar" (Google Maps).
- O endereço da nota fiscal (Frei Jorge, 50) é só fiscal: o Google não acha. Não usar em post.
- Pendente: trocar o endereço da Página do Facebook para Castelo Branco (o dono faz pelo app).

## Postagem automática no horário (decidido pelo Mateus em 15/12)
- Peça já aprovada (vídeo, carrossel, story) + horário já combinado no cronograma = **postar sozinho no horário exato**,
  sem pedir de novo. Avisar depois, com os IDs.
- Ao receber a aprovação de uma peça, agendar um lembrete para o horário combinado (send_later) para não perder a hora.
- Continua precisando de aprovação: peça nova ou alterada depois da aprovação, mudança de horário, e qualquer coisa
  fora do cronograma.

## Modelo fixo de legenda (pedido do Mateus, 21/12)
Blocos curtos, uma ideia por linha, com linha em branco entre os blocos. Nunca textão corrido.
Toda legenda de post/Reel leva, sempre, nesta ordem:
1. Gancho (1 linha, com emoji).
2. Destaque principal (ex.: ✅ MOTOR TESTADO E FUNCIONANDO).
3. Lista de peças (curta).
4. Pergunta para comentar (💬 ...).
5. Bloco do WhatsApp em destaque:
   📲 CHAMA NO WHATSAPP:
   👉 (38) 99956-9604 👈
   (O LINK TÁ NA BIO!)        ← só no Instagram; no Facebook sai esta linha
6. 📦 ENVIAMOS PARA TODO O BRASIL! · 🛡️ GARANTIA DE 90 DIAS! · 🧾 TUDO COM NOTA FISCAL (uma por linha).
7. 📍 Endereço oficial.
8. Hashtags em minúsculas.
Ao pedir aprovação, mostrar a legenda INTEIRA ao dono, nunca resumida.

## Trend da semana (pedido do Mateus, 22/12)
- 1 Reel de trend por semana, com gente da loja na câmera e humor de balcão/peça (a piada puxa para o serviço).
- Segunda: o Claude pesquisa trends em alta (áudio + formato) e manda 2–3 opções já adaptadas para a loja, com o texto da tela.
- Gravação até terça; o Claude corta no início do áudio, deixa mudo e coloca só o texto da referência (letra amarela). O Mateus posta pelo app com o áudio da trend.
- Legenda no modelo fixo, com charada/pergunta que puxa comentário e "marca aquele amigo".
- Referência: trend "desabafo / crédito ou débito" (22/12) e trend IA/bateria (15/12: 9.117 views, 29 compartilhamentos).

## Registro DETRAN-MG (23/12)
- A loja é desmanche credenciado no DETRAN-MG, **registro nº 7083** (informação pública; o estado lista as empresas credenciadas).
- Usar de vez em quando nas legendas, no bloco de confiança, logo abaixo de "🧾 TUDO COM NOTA FISCAL":
  `✅ DESMANCHE CREDENCIADO NO DETRAN-MG Nº 7083`
- Sempre nos posts de motor, câmbio e carro novo no pátio (procedência). Não precisa em humor/trend.

## Facebook fora do Windsor (desde 02/01/2027)
- A pedido do filho do dono, a Página do Facebook foi desmarcada no Windsor (plano grátis aceita 1 conta). Assim a leitura de comentários e métricas do Instagram voltou.
- NÃO postar mais no Facebook pelo Windsor. A Página recebe os posts pelo compartilhamento automático do Instagram (Central de Contas › Compartilhamento entre perfis), que o filho do dono liga no app.
- Para voltar a postar no FB por aqui: assinar o plano Basic do Windsor e selecionar a Página de novo.
