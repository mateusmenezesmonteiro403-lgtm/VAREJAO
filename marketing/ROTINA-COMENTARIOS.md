# Rotina de comentários e direct (de hora em hora, 8h–21h)

Pedido do dono: responder quem comenta perguntando de peça/preço e avisar a loja para chamar no direct.

## Passo a passo
1. `git pull` na branch de trabalho.
2. Windsor.ai (connector `instagram`, conta 17841451361143076), `get_data` sem force_refresh, `date_preset: last_14dT`,
   campos `media_id, comment_id, comment_text, comment_username, comment_timestamp, comment_like_count`.
   (Se `cache_age` vier alto, leia de novo com `date_from`/`date_to` explícitos — últimos 7 dias até hoje — e acrescente
   o campo `media_caption`: em 07/12 essa troca trouxe dados sem cache.)
3. Ignore os ids que já estão em `marketing/relatorios/comentarios-respondidos.txt`, os comentários do próprio
   @varejao_pecas_usadas e as respostas da loja.
4. Para cada comentário novo, classifique e responda com `reply_to_comment` (TUDO EM MAIÚSCULAS, curto, chamando pelo
   primeiro nome quando der para saber pelo usuário):
   - **Pergunta de peça / preço / "tem?"** → "OPA, NOME! 🔧 MANDA MENSAGEM NO NOSSO WHATSAPP 👉 (38) 99956-9604 👈
     QUE LÁ A GENTE CONFERE [PEÇA] E TE RESPONDE RAPIDINHO! 📲" (o WhatsApp é o canal principal: NÃO prometer
     chamar no direct, a loja não acompanha bem o direct) (pedido do filho do dono em 10/12: respostas
     CURTAS, sempre puxando para o WhatsApp; não perguntar cidade). **Nunca** diga que tem a peça nem dê preço: a loja confere.
   - **Elogio / emoji / marcação de amigo** → agradecimento curto e variado ("VALEU DEMAIS! 🔥", "TMJ! 💛🖤"…).
   - **Pergunta sobre a promoção** → responda a regra: seguir o perfil e mostrar no balcão ou mandar print no WhatsApp.
   - **Endereço** → "AV. CASTELO BRANCO - DE LOURDES, UNAÍ-MG, EM FRENTE AO VIADUTO, DO LADO DA GRANCAR PNEUS."
   - **Reclamação, ofensa, spam ou algo delicado** → NÃO responda; avise o dono.
5. Direct: **pule**. O Windsor.ai não tem permissão de mensagens do Instagram (erro em 07/12); o direct é com a loja.
6. Anote cada id respondido (só o id, uma linha) em `comentarios-respondidos.txt`, commit e push.
7. Tudo em português. Se houve pergunta de peça, mande ao dono um resumo curto: quem, qual peça/carro, em qual post — para alguém da
   loja chamar no direct. Se não houve nada novo, não mande mensagem.

## Família
- @delair.monteiro.1 é a mãe do Claudenir (avó do Mateus): respondemos com carinho, como o Claudenir falando com a mãe
  (ex.: "OBRIGADO, MÃE! 💛 ..."). Na dúvida, perguntar ao Mateus antes.
- @mateus_monteiroo (filho do dono): não responder.
- @gabriel_mmonteiro20 (filho do dono, irmão do Mateus): não responder.

## Como buscar (dados atualizados)
- O get_data com o mesmo conjunto de campos vem de cache de horas. Use date_from = ontem e date_to = amanhã
  e os campos comment_id, comment_text, comment_username, comment_timestamp, comment_parent_id, media_id,
  comment_reply_count, comment_like_count. Confira se cache_age veio vazio ou pequeno.

## Nunca
Postar, apagar posts/comentários, ocultar comentários, dar preço ou confirmar estoque.

- (15/12) Se a busca devolver cache antigo mesmo mudando as datas, troque o conjunto de campos (ex.: tirar comment_parent_id/reply_count/like_count e incluir media_caption): isso força dados novos.
- (18/12) ERRO A EVITAR: o filtro de datas do get_data vale para a DATA DO POST, não do comentário. Com date_from
  recente, comentários novos em posts antigos somem (perdemos 5 comentários de 15/12 a 17/12 em Reels de 10 a 12/12).
  Sempre use date_from = 29 dias atrás e date_to = amanhã (o teste grátis só libera 30 dias) e compare com
  marketing/relatorios/comentarios-respondidos.txt.
- (19/12) LIMITE: no plano grátis da Windsor só aparecem posts dos últimos 30 dias, e comentários do Facebook
  não vêm na leitura. Comentário em post antigo ou no Facebook: o filho do dono avisa (nome + pedido) e a gente
  devolve a resposta pronta para ele colar no app.

## Conferência extra (28/12): a busca geral pode vir vazia por cache
Além da busca por `comment_timestamp`, puxe `media_id, timestamp, media_comments_count` (last_3dT). Se algum post
tiver `media_comments_count` maior que os comentários já registrados, busque os comentários dele com o filtro
`media_id eq <id>` — essa busca não vem do cache. (Em 28/12 a busca geral veio vazia 4 vezes com 2 comentários no Reel.)

- (02/01/2027) A busca de comentários usa a data do POST, não do comentário. Use sempre `last_30dT` (limite do plano grátis) para pegar comentários novos em posts antigos, como o do @mdauto.oficial no carrossel dos faróis, que a busca de 7 dias não mostrou.
