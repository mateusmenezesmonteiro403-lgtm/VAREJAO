-- =====================================================================
-- Varejão Gestão: banco de dados (Supabase / PostgreSQL)
-- Rodar UMA vez no Supabase: SQL Editor → New query → colar tudo → Run.
-- Pode rodar de novo sem estragar nada (é idempotente).
-- =====================================================================

-- ---------- quem pode entrar ----------
create table if not exists public.perfis (
  id uuid primary key references auth.users(id) on delete cascade,
  email text not null,
  nome text not null default '',
  telefone text not null default '',
  funcao text not null default '',
  perfil text not null default 'Vendedor' check (perfil in ('Chefe', 'Financeiro', 'Vendedor')),
  status text not null default 'pendente' check (status in ('pendente', 'aprovado', 'recusado', 'bloqueado')),
  criado_em timestamptz not null default now(),
  decidido_por uuid references auth.users(id),
  decidido_em timestamptz
);
alter table public.perfis enable row level security;

-- perfil de quem está logado (só conta se estiver aprovado)
create or replace function public.meu_perfil() returns text
language sql stable security definer set search_path = public as $$
  select perfil from public.perfis where id = auth.uid() and status = 'aprovado'
$$;

-- conta nova: a PRIMEIRA vira Chefe aprovado; as outras ficam pendentes
create or replace function public.nova_conta() returns trigger
language plpgsql security definer set search_path = public as $$
declare primeira boolean;
begin
  perform pg_advisory_xact_lock(4242);
  select not exists (select 1 from public.perfis) into primeira;
  insert into public.perfis (id, email, nome, telefone, funcao, perfil, status, decidido_em)
  values (new.id, coalesce(new.email, ''),
          left(coalesce(new.raw_user_meta_data->>'nome', ''), 120),
          left(coalesce(new.raw_user_meta_data->>'telefone', ''), 40),
          left(coalesce(new.raw_user_meta_data->>'funcao', ''), 60),
          case when primeira then 'Chefe' else 'Vendedor' end,
          case when primeira then 'aprovado' else 'pendente' end,
          case when primeira then now() end);
  return new;
end $$;
drop trigger if exists ao_criar_conta on auth.users;
create trigger ao_criar_conta after insert on auth.users for each row execute function public.nova_conta();

-- só o Chefe muda perfil/status; ninguém muda o próprio perfil/status; sempre sobra um Chefe
create or replace function public.protege_perfil() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if (new.perfil, new.status) is distinct from (old.perfil, old.status) then
    if coalesce(public.meu_perfil(), '') <> 'Chefe' then raise exception 'Só o chefe aprova ou muda perfil'; end if;
    if new.id = auth.uid() then raise exception 'Ninguém muda o próprio perfil'; end if;
    new.decidido_por := auth.uid(); new.decidido_em := now();
  end if;
  new.email := old.email; new.criado_em := old.criado_em;
  return new;
end $$;
drop trigger if exists protege_perfil on public.perfis;
create trigger protege_perfil before update on public.perfis for each row execute function public.protege_perfil();

drop policy if exists perfis_ler on public.perfis;
create policy perfis_ler on public.perfis for select to authenticated
  using (id = auth.uid() or public.meu_perfil() is not null);
drop policy if exists perfis_editar on public.perfis;
create policy perfis_editar on public.perfis for update to authenticated
  using (id = auth.uid() or public.meu_perfil() = 'Chefe') with check (true);
-- sem policy de insert/delete: só o gatilho cria; conta se apaga pelo painel do Supabase

-- ---------- dados da loja ----------
-- cada registro é um item de uma "coleção" (carros, peças, vendas...)
create table if not exists public.registros (
  colecao text not null,
  id text not null,
  dados jsonb not null,
  atualizado_em timestamptz not null default now(),
  atualizado_por uuid default auth.uid(),
  primary key (colecao, id)
);
alter table public.registros enable row level security;
create index if not exists registros_colecao on public.registros (colecao);

-- quem pode o quê em cada coleção
create table if not exists public.regras (
  colecao text primary key,
  ler text[] not null,      -- perfis que leem
  gravar text[] not null,   -- perfis que criam/alteram
  apagar text[] not null    -- perfis que excluem
);
alter table public.regras enable row level security;
drop policy if exists regras_ler on public.regras;
create policy regras_ler on public.regras for select to authenticated using (public.meu_perfil() is not null);

insert into public.regras (colecao, ler, gravar, apagar) values
  ('carros',     '{Chefe,Financeiro,Vendedor}', '{Chefe,Financeiro,Vendedor}', '{Chefe}'),
  ('pecas',      '{Chefe,Financeiro,Vendedor}', '{Chefe,Financeiro,Vendedor}', '{Chefe}'),
  ('vendas',     '{Chefe,Financeiro,Vendedor}', '{Chefe,Financeiro,Vendedor}', '{Chefe}'),
  ('clientes',   '{Chefe,Financeiro,Vendedor}', '{Chefe,Financeiro}',          '{Chefe}'),
  ('aprazo',     '{Chefe,Financeiro,Vendedor}', '{Chefe,Financeiro,Vendedor}', '{Chefe}'),
  ('anuncios',   '{Chefe,Financeiro,Vendedor}', '{Chefe,Financeiro,Vendedor}', '{Chefe}'),
  ('atividades', '{Chefe,Financeiro}',          '{Chefe,Financeiro,Vendedor}', '{}'),
  ('equipe',     '{Chefe,Financeiro,Vendedor}', '{Chefe,Financeiro}',          '{Chefe}'),
  ('equipe_priv','{Chefe,Financeiro}',          '{Chefe,Financeiro}',          '{Chefe}'),
  ('pagamentos', '{Chefe,Financeiro}',          '{Chefe,Financeiro}',          '{Chefe}'),
  ('contas',     '{Chefe,Financeiro}',          '{Chefe,Financeiro}',          '{Chefe}'),
  ('saidas',     '{Chefe,Financeiro}',          '{Chefe,Financeiro}',          '{Chefe}'),
  ('loja',       '{Chefe,Financeiro,Vendedor}', '{Chefe,Financeiro}',          '{Chefe}')
on conflict (colecao) do update set ler = excluded.ler, gravar = excluded.gravar, apagar = excluded.apagar;

create or replace function public.pode(acao text, col text) returns boolean
language sql stable security definer set search_path = public as $$
  select coalesce((select public.meu_perfil() = any (case acao when 'ler' then ler when 'gravar' then gravar else apagar end)
                   from public.regras where colecao = col), false)
$$;

drop policy if exists reg_ler on public.registros;
create policy reg_ler on public.registros for select to authenticated using (public.pode('ler', colecao));
drop policy if exists reg_criar on public.registros;
create policy reg_criar on public.registros for insert to authenticated with check (public.pode('gravar', colecao));
drop policy if exists reg_alterar on public.registros;
create policy reg_alterar on public.registros for update to authenticated using (public.pode('gravar', colecao)) with check (public.pode('gravar', colecao));
drop policy if exists reg_apagar on public.registros;
create policy reg_apagar on public.registros for delete to authenticated using (public.pode('apagar', colecao));

create or replace function public.carimbo() returns trigger language plpgsql as $$
begin new.atualizado_em := now(); new.atualizado_por := auth.uid(); return new; end $$;
drop trigger if exists carimbo on public.registros;
create trigger carimbo before insert or update on public.registros for each row execute function public.carimbo();

-- ---------- código das etiquetas (VJ-00001...) sem repetir, mesmo com duas pessoas lançando juntas ----------
create sequence if not exists public.codigo_peca;
create or replace function public.reservar_codigos(qtd int) returns setof bigint
language plpgsql security definer set search_path = public as $$
begin
  if public.meu_perfil() is null then raise exception 'Sem acesso'; end if;
  if qtd < 1 or qtd > 300 then raise exception 'Quantidade inválida'; end if;
  return query select nextval('public.codigo_peca') from generate_series(1, qtd);
end $$;

-- ---------- permissões ----------
revoke all on public.perfis, public.registros, public.regras from anon;
grant select, update on public.perfis to authenticated;
grant select, insert, update, delete on public.registros to authenticated;
grant select on public.regras to authenticated;
revoke all on function public.reservar_codigos(int) from public, anon;
grant execute on function public.reservar_codigos(int) to authenticated;
grant usage on sequence public.codigo_peca to authenticated;

-- avisa a tela quando outra pessoa lançar algo (tempo real)
do $$ begin
  if exists (select 1 from pg_publication where pubname = 'supabase_realtime')
     and not exists (select 1 from pg_publication_tables where pubname = 'supabase_realtime' and tablename = 'registros') then
    alter publication supabase_realtime add table public.registros;
  end if;
end $$;

-- número do pedido de venda (sequencial, sem repetir)
create sequence if not exists public.numero_pedido;
create or replace function public.reservar_pedido() returns bigint
language plpgsql security definer set search_path = public as $$
begin
  if public.meu_perfil() is null then raise exception 'Sem acesso'; end if;
  return nextval('public.numero_pedido');
end $$;
revoke all on function public.reservar_pedido() from public, anon;
grant execute on function public.reservar_pedido() to authenticated;
