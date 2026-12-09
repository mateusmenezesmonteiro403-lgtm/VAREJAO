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
   - **Pergunta de peça / preço / "tem?"** → "OPA, NOME! 🔥 VAMOS CONFERIR AQUI E JÁ TE CHAMAMOS NO DIRECT! SE PREFERIR,
     CHAMA NO WHATSAPP (38) 99956-9604 QUE É MAIS RÁPIDO. TEM GARANTIA DE 90 DIAS E ENTREGAMOS PRA TODO O BRASIL!" + uma linha da promoção que combine com a peça
     (motor/câmbio 15%, resto 30%) e "VAI ATÉ SEGUNDA (14/12)!". **Nunca** diga que tem a peça nem dê preço: a loja confere.
   - **Elogio / emoji / marcação de amigo** → agradecimento curto e variado ("VALEU DEMAIS! 🔥", "TMJ! 💛🖤"…).
   - **Pergunta sobre a promoção** → responda a regra: seguir o perfil e mostrar no balcão ou mandar print no WhatsApp.
   - **Endereço** → "AV. CASTELO BRANCO - DE LOURDES, UNAÍ-MG, EM FRENTE AO VIADUTO, DO LADO DA GRANCAR PNEUS."
   - **Reclamação, ofensa, spam ou algo delicado** → NÃO responda; avise o dono.
5. Direct: **pule**. O Windsor.ai não tem permissão de mensagens do Instagram (erro em 07/12); o direct é com a loja.
6. Anote cada id respondido (só o id, uma linha) em `comentarios-respondidos.txt`, commit e push.
7. Tudo em português. Se houve pergunta de peça, mande ao dono um resumo curto: quem, qual peça/carro, em qual post — para alguém da
   loja chamar no direct. Se não houve nada novo, não mande mensagem.

## Nunca
Postar, apagar posts/comentários, ocultar comentários, dar preço ou confirmar estoque.
