-- ============================================================
-- إشعارات الموبايل (Web Push)
-- 1) جدول الاشتراكات + طابور الإشعارات + سجل الاستلام
-- 2) دوال: تسجيل اشتراك / إلغاء / طابور (للمدير) / استلام (من الـ service worker)
-- الإرسال نفسه بيتعمل من بره (سكربت push_send.py) لأن مفتاح VAPID الخاص مينفعش يبقى في الصفحة.
-- ============================================================

create table if not exists public.push_subs (
  id          bigserial primary key,
  team_id     text not null,
  emp_id      text not null,
  endpoint    text not null,
  p256dh      text not null,
  auth        text not null,
  device_id   text,
  created_at  timestamptz not null default now(),
  last_ok_at  timestamptz,
  gone_at     timestamptz,
  unique (team_id, endpoint)
);
create index if not exists push_subs_team on public.push_subs (team_id) where gone_at is null;
alter table public.push_subs enable row level security;
revoke all on public.push_subs from anon, authenticated;

create table if not exists public.push_queue (
  id          bigserial primary key,
  team_id     text not null,
  kind        text not null,
  title       text not null,
  body        text,
  created_at  timestamptz not null default now(),
  sent_at     timestamptz,
  sent_ok     int default 0,
  sent_fail   int default 0,
  result      text
);
create index if not exists push_queue_pending on public.push_queue (team_id) where sent_at is null;
alter table public.push_queue enable row level security;
revoke all on public.push_queue from anon, authenticated;

create table if not exists public.push_receipts (
  id          bigserial primary key,
  team_id     text not null,
  tag         text,
  device_id   text,
  at          timestamptz not null default now()
);
create index if not exists push_receipts_team on public.push_receipts (team_id, at desc);
alter table public.push_receipts enable row level security;
revoke all on public.push_receipts from anon, authenticated;

-- تسجيل اشتراك الجهاز
create or replace function public.app_push_sub(p_team text, p_code text, p_emp text, p_sub jsonb, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; me text; ep text; k text; a text;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then
    return jsonb_build_object('ok', false, 'error', case when public._locked(p_team, p_device) then 'locked' else 'bad_code' end);
  end if;
  if r = 'emp' then
    me := public._emp_for(p_team, p_code);
    if me is null then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;
  else
    me := coalesce(nullif(btrim(coalesce(p_emp, '')), ''), case when r = 'manager' then 'manager' else '' end);
    if me = '' then return jsonb_build_object('ok', false, 'error', 'no_emp'); end if;
  end if;
  ep := btrim(coalesce(p_sub->>'endpoint', ''));
  k  := btrim(coalesce(p_sub->'keys'->>'p256dh', ''));
  a  := btrim(coalesce(p_sub->'keys'->>'auth', ''));
  if length(ep) < 20 or length(k) < 20 or length(a) < 8 then
    return jsonb_build_object('ok', false, 'error', 'bad_sub');
  end if;
  insert into public.push_subs(team_id, emp_id, endpoint, p256dh, auth, device_id, created_at, gone_at)
  values (p_team, me, ep, k, a, p_device, now(), null)
  on conflict (team_id, endpoint) do update
    set emp_id = excluded.emp_id, p256dh = excluded.p256dh, auth = excluded.auth,
        device_id = excluded.device_id, gone_at = null;
  return jsonb_build_object('ok', true, 'emp_id', me);
end $$;
grant execute on function public.app_push_sub(text, text, text, jsonb, text) to anon;

create or replace function public.app_push_unsub(p_team text, p_code text, p_endpoint text, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then
    return jsonb_build_object('ok', false, 'error', case when public._locked(p_team, p_device) then 'locked' else 'bad_code' end);
  end if;
  delete from public.push_subs where team_id = p_team and endpoint = btrim(coalesce(p_endpoint, ''));
  return jsonb_build_object('ok', true);
end $$;
grant execute on function public.app_push_unsub(text, text, text, text) to anon;

-- المدير بس: يحط إشعار في الطابور لما ينشر حاجة
create or replace function public.app_push_enqueue(p_team text, p_code text, p_kind text, p_title text, p_body text, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; nid bigint;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then
    return jsonb_build_object('ok', false, 'error', case when public._locked(p_team, p_device) then 'locked' else 'bad_code' end);
  end if;
  if r <> 'manager' then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;
  insert into public.push_queue(team_id, kind, title, body)
  values (p_team, left(coalesce(p_kind, 'news'), 24), left(coalesce(p_title, 'Room Service'), 90), left(coalesce(p_body, ''), 300))
  returning id into nid;
  return jsonb_build_object('ok', true, 'id', nid);
end $$;
grant execute on function public.app_push_enqueue(text, text, text, text, text, text) to anon;

-- الـ service worker بيقول إن الإشعار وصل فعلًا (سطر بس، مفيش بيانات)
create or replace function public.app_push_receipt(p_team text, p_tag text, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
begin
  if length(btrim(coalesce(p_team, ''))) = 0 then return jsonb_build_object('ok', false); end if;
  insert into public.push_receipts(team_id, tag, device_id) values (p_team, left(coalesce(p_tag, ''), 60), left(coalesce(p_device, ''), 60));
  delete from public.push_receipts where at < now() - interval '30 days';
  return jsonb_build_object('ok', true);
end $$;
grant execute on function public.app_push_receipt(text, text, text) to anon;
