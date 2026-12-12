# Varejão Gestão: como colocar no ar

Site: **https://mateusmenezesmonteiro403-lgtm.github.io/VAREJAO/gestao/** (depois do passo 4).

## 1. Banco de dados (Supabase): uma vez só
1. supabase.com → criar conta com o e-mail da loja → **New project**
   - Nome: `varejao-gestao` · Região: **South America (São Paulo)**
   - Senha do banco: forte, **guardada com vocês** (não mandar para ninguém).
2. Menu **SQL Editor → New query** → colar TODO o arquivo `gestao/banco.sql` → **Run**.
3. **Project Settings → API**: copiar a **Project URL** e a chave **anon public**.
   Mandar só essas duas para o Claude (são públicas). **Nunca** mandar a `service_role` nem a senha do banco.

## 2. Login por e-mail
**Authentication → URL Configuration**
- Site URL: `https://mateusmenezesmonteiro403-lgtm.github.io/VAREJAO/gestao/`
- Redirect URLs: o mesmo endereço.

## 3. Ligar o site ao banco
O Claude coloca a URL e a chave no arquivo `gestao/config.js`.

## 4. Publicar o site (GitHub Pages)
GitHub → repositório VAREJAO → **Settings → Pages** → Source: *Deploy from a branch* →
Branch: `claude/event-social-media-skill-47iwpa`, pasta `/ (root)` → Save. Em 1–2 minutos o site abre.

## 5. Primeiro acesso
- **O dono cria a conta primeiro**: a primeira conta vira Chefe sozinha.
- Funcionário: abre o site → **Criar conta** → confirma o e-mail → espera o chefe liberar em **Equipe e acessos**.

## Regras de acesso (garantidas pelo banco)
| | Chefe | Financeiro | Vendedor |
|---|---|---|---|
| Vendas, estoque, etiquetas | ✅ | ✅ | ✅ |
| Caixa, contas, salários | ✅ | ✅ | ❌ |
| Cadastrar cliente | ✅ | ✅ | ❌ |
| Excluir qualquer coisa | ✅ | ❌ | ❌ |
| Aprovar / bloquear pessoas | ✅ | ❌ | ❌ |

## Impressoras
- Etiqueta: no driver da térmica, papel **50 × 30 mm**, margem zero. No Chrome, ao imprimir etiqueta escolha a térmica.
- Nota (pedido de venda, 2 vias numa folha A4): escolha a impressora comum.
- O pedido de venda **não é nota fiscal**.

## Cópia de segurança
O plano grátis do Supabase não dá para baixar cópias automáticas. Uma vez por semana: **Dados da loja → Baixar cópia**
e guardar no computador e num pen drive.
Projeto grátis parado por 7 dias é pausado pelo Supabase (com uso diário, não acontece).
