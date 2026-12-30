# Rotina: Story automático das 7h30

Esta rotina roda todo dia por volta das 7h20 (horário de Brasília) numa sessão nova do Claude Code.
O dono do Varejão autorizou que o Story seja postado sem aprovação prévia.

## Passos

1. Atualize o repositório: `git fetch origin claude/event-social-media-skill-47iwpa && git checkout claude/event-social-media-skill-47iwpa && git pull`.
2. Gere a imagem: `python3 marketing/scripts/story.py`.
   - Se imprimir `modo: fechado`, encerre sem postar (loja fechada hoje).
   - Caso contrário, anote o caminho do JPEG gerado (`marketing/stories/story-AAAA-MM-DD.jpg`) e o modo (`bomdia` ou `promocao`).
3. Olhe a imagem gerada (Read) e confira: logo visível, data certa, textos sem cortes. Se algo estiver errado, não poste; relate o problema.
4. Publique a imagem no GitHub: `git add marketing/stories/ && git commit -m "Story AAAA-MM-DD" && git push`.
5. Confira que a URL pública responde 200:
   `https://raw.githubusercontent.com/mateusmenezesmonteiro403-lgtm/VAREJAO/claude/event-social-media-skill-47iwpa/marketing/stories/story-AAAA-MM-DD.jpg`
6. Poste com o Windsor.ai: `execute_action`, connector `instagram`, account `17841451361143076`,
   action `create_story`, params `{"image_url": "<URL do passo 5>"}`.
7. **Confirme que saiu**: o Windsor deve devolver um Media id. Se der erro ou a sessão cair, avise o dono na hora.
8. Poste a mesma imagem no Story da Página do Facebook: `execute_action`, connector `facebook_organic`,
   account `1385141564691869`, action `create_photo_story`, params `{"image_url": "<URL do passo 5>"}`
   (regra do filho do dono, 10/12: tudo que sobe no Instagram sobe no Facebook).
9. Termine com uma linha: data, modo, e o resultado do Windsor nos dois (ids ou erro).

## Regras
- Poste no máximo **um** Story por dia. Antes de postar, se já existir commit "Story <data de hoje>" e o
  Windsor tiver confirmado, não poste de novo.
- Nunca apague posts, comentários ou mensagens nesta rotina.
- Promoções ficam em `marketing/promocoes.json`. Dias de funcionamento e dados da loja em `marketing/config.json`.
