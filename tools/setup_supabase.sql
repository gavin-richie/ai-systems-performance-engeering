-- =====================================================================
-- AI Systems Performance Engineering 站点所需的 Supabase 表结构
-- 在 Supabase Dashboard -> SQL Editor 中执行本文件即可。
--
-- 站点前端（annotation.js / page-stats.js）依赖：
--   表: annotations, page_views, page_view_logs
--   RPC: increment_page_view(p_page_url, p_page_title, p_visitor_id)
-- =====================================================================

-- ---------- 1. 划线标注 ----------
create table if not exists public.annotations (
  id             uuid primary key default gen_random_uuid(),
  created_at     timestamptz not null default now(),
  user_id        text,
  page_url       text not null,
  page_title     text,
  selected_text  text not null,
  start_offset   integer,
  end_offset     integer,
  start_container text,
  end_container  text,
  color          text default 'yellow',
  note           text
);

create index if not exists annotations_page_url_idx
  on public.annotations (page_url);

-- ---------- 2. 页面访问计数 ----------
create table if not exists public.page_views (
  page_url        text primary key,
  page_title      text,
  view_count      bigint not null default 0,
  unique_visitors bigint not null default 0,
  updated_at      timestamptz not null default now()
);

-- ---------- 3. 访问日志 ----------
create table if not exists public.page_view_logs (
  id         bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  page_url   text not null,
  visitor_id text not null
);

create index if not exists page_view_logs_page_url_idx
  on public.page_view_logs (page_url);

-- ---------- 4. 原子递增 RPC ----------
create or replace function public.increment_page_view(
  p_page_url   text,
  p_page_title text,
  p_visitor_id text
)
returns jsonb
language plpgsql
security definer set search_path = public
as $$
declare
  v_view_count  bigint;
  v_visitors    bigint;
  v_is_new      boolean;
begin
  -- 记录访问日志
  insert into public.page_view_logs (page_url, visitor_id)
  values (p_page_url, p_visitor_id);

  -- 判断是否新访客
  select not exists (
    select 1 from public.page_view_logs
    where page_url = p_page_url and visitor_id = p_visitor_id
      and created_at < now() - interval '1 second'
  ) into v_is_new;

  -- upsert 页面计数
  insert into public.page_views (page_url, page_title, view_count, unique_visitors)
  values (p_page_url, coalesce(p_page_title, ''), 1,
          case when v_is_new then 1 else 0 end)
  on conflict (page_url) do update
    set view_count      = public.page_views.view_count + 1,
        unique_visitors = public.page_views.unique_visitors
                        + case when v_is_new then 1 else 0 end,
        updated_at      = now();

  select view_count, unique_visitors
    into v_view_count, v_visitors
  from public.page_views
  where page_url = p_page_url;

  return jsonb_build_object(
    'view_count', v_view_count,
    'unique_visitors', v_visitors
  );
end;
$$;

-- ---------- 5. RLS 策略（公开读写，匿名访客可用） ----------
alter table public.annotations   enable row level security;
alter table public.page_views    enable row level security;
alter table public.page_view_logs enable row level security;

drop policy if exists "annotations_public" on public.annotations;
create policy "annotations_public" on public.annotations
  for all using (true) with check (true);

drop policy if exists "page_views_public" on public.page_views;
create policy "page_views_public" on public.page_views
  for all using (true) with check (true);

drop policy if exists "page_view_logs_public" on public.page_view_logs;
create policy "page_view_logs_public" on public.page_view_logs
  for all using (true) with check (true);

-- RPC 以 security definer 运行，绕过 RLS 写入计数
grant execute on function public.increment_page_view(text, text, text) to anon, authenticated;
