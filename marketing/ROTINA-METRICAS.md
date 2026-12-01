# Rotina: análise diária de métricas e melhoria do engajamento

Roda todo dia por volta das 10h40 (horário de Brasília), nesta mesma conversa.

## 1. Coletar (Windsor.ai, connector instagram, account 17841451361143076)
- Posts e Reels dos últimos 30 dias: `media_id, timestamp, media_type, media_caption, media_permalink,
  media_reach, media_views, media_like_count, media_comments_count, media_shares, media_saved,
  media_reel_avg_watch_time, media_reel_skip_rate, media_reel_total_watch_time, media_follows, media_profile_visits`.
- Stories das últimas 24h: `story_id, story_timestamp, story_reach, story_views, story_replies, story_exits,
  story_taps_forward, story_taps_back`.
- Conta: `followers_count`, e por dia `reach`, `views`, `follower_count_1d`, `profile_links_taps`.
- O teste do Windsor só mostra 30 dias. Se o Windsor parar de responder, avise o dono (o teste pode ter acabado).

## 2. Registrar
Acrescente uma linha por post em `marketing/relatorios/metricas.csv` (crie com cabeçalho se não existir)
e escreva `marketing/relatorios/AAAA-MM-DD.md` com o resumo do dia. Commit + push.

## 3. Analisar (o que importa para Reels)
- **Retenção:** taxa de quem pula nos 3 primeiros segundos (`skip_rate`) e tempo médio assistido vs. duração.
  Pulo alto = gancho fraco. Tempo médio baixo = vídeo longo ou meio arrastado.
- **Compartilhamentos e salvamentos** valem mais que curtidas: mostram que a dica foi útil.
- **Alcance de não seguidores** vs. seguidores: mede se o Reel está sendo distribuído para gente nova.
- **Visitas ao perfil e toques no link/WhatsApp:** é o que vira cliente.
- **Horário:** compare desempenho por horário de postagem quando houver posts suficientes (mínimo ~6).
- Com poucos posts, não tire conclusão forte: diga que é sinal inicial.

## 4. Pesquisar (uma vez por semana, às segundas)
WebSearch sobre tendências de Reels no nicho automotivo/autopeças no Brasil: formatos de gancho,
duração, temas que estão rendendo. Anote só o que for aplicável e com fonte.

## 5. Melhorar
- Ajuste o próximo roteiro em `marketing/videos/roteiros/` (gancho, duração, tema, chamada) com base nos dados.
- Proponha ajuste de horário em `marketing/config.json` só com evidência (e avise o dono).
- Nunca invente números. Nunca apague posts nem responda comentários sem autorização do dono.

## 6. Avisar o dono
Mensagem curta em português: 3 números principais, o que funcionou, o que vai mudar no próximo vídeo.
