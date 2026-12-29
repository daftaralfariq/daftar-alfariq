-- ============================================================
-- تبديل الشيفت: الموظف بيطلب من زميل، الزميل بيوافق، والمدير بيعتمد
-- يتطبق بعد: rbac.sql, notes.sql, locks.sql
--
-- القواعد:
--   1) الطلب من صاحب الشيفت نفسه بس (كود شخصي، أو كود الفريق + الاسم).
--   2) الموافقة من الزميل اللي مطلوب منه بس — أو المدير لو الزميل ملوش كود.
--   3) الاعتماد من المدير بس، وهو اللي بيعمل التبديل في الروستر.
--   4) الاعتماد بيكتب الأكواد في مكانها في الروستر (weeks) — الحضور مش بيتغير،
--      واليوم المتأكد (app_day_locks) مفيش فيه تبديل.
--   5) الموظف بيشوف طلباته هو بس (اللي طالبها واللي مطلوب منه).
-- ============================================================

create table if not exists public.app_swaps (
  id bigserial primary key,
  team_id text not null,
  day date not null,
  from_emp text not null,
  to_emp text not null,
  from_code text,
  to_code text,
  status text not null default 'pending',   -- pending | agreed | approved | rejected | canceled
  created_at timestamptz not null default now(),
  agreed_at timestamptz,
  decided_at timestamptz,
  decided_by text
);
create index if not exists app_swaps_team_day on public.app_swaps (team_id, day desc);
create index if not exists app_swaps_open on public.app_swaps (team_id, status);
alter table public.app_swaps enable row level security;
revoke all on public.app_swaps from anon, authenticated;

-- كود الروستر لموظف في يوم معين (الأسبوع بيبدأ الأحد)
create or replace function public._roster_code(p_team text, p_emp text, p_day date)
returns text language plpgsql stable security definer set search_path = public, extensions as $$
declare d jsonb; wk text; ix int; c text;
begin
  select data into d from team_state where team_id = p_team;
  if d is null then return null; end if;
  wk := to_char(p_day - (extract(dow from p_day)::int), 'YYYY-MM-DD');
  ix := extract(dow from p_day)::int;
  select (e->'weeks'->wk->>ix) into c
  from jsonb_array_elements(coalesce(d->'employees','[]'::jsonb)) e
  where e->>'id' = p_emp
  limit 1;
  return c;
end $$;

-- اسم الموظف
create or replace function public._emp_name(p_team text, p_emp text)
returns text language sql stable security definer set search_path = public, extensions as $$
  select e->>'name'
  from team_state t, jsonb_array_elements(coalesce(t.data->'employees','[]'::jsonb)) e
  where t.team_id = p_team and e->>'id' = p_emp
  limit 1;
$$;

-- الزميل عنده كود شخصي؟ (لو لأ، المدير بيعتمد على طول)
create or replace function public._emp_has_code(p_team text, p_emp text)
returns boolean language sql stable security definer set search_path = public, extensions as $$
  select exists(
    select 1 from emp_codes c
    where c.team_id = p_team and c.emp_id = p_emp and coalesce(c.disabled, false) = false
  );
$$;

-- تبديل الخانتين في الروستر (weeks) — بترجع false لو مفيش خانات
create or replace function public._roster_swap(p_team text, p_a text, p_b text, p_day date)
returns boolean language plpgsql security definer set search_path = public, extensions as $$
declare d jsonb; wk text; ix int; ia int; ib int; ca text; cb text;
begin
  select data into d from team_state where team_id = p_team for update;
  if d is null then return false; end if;
  wk := to_char(p_day - (extract(dow from p_day)::int), 'YYYY-MM-DD');
  ix := extract(dow from p_day)::int;

  select (o - 1)::int, (e->'weeks'->wk->>ix)
    into ia, ca
  from jsonb_array_elements(coalesce(d->'employees','[]'::jsonb)) with ordinality as t(e, o)
  where e->>'id' = p_a;

  select (o - 1)::int, (e->'weeks'->wk->>ix)
    into ib, cb
  from jsonb_array_elements(coalesce(d->'employees','[]'::jsonb)) with ordinality as t(e, o)
  where e->>'id' = p_b;

  if ia is null or ib is null then return false; end if;
  if ca is null or cb is null then return false; end if;

  d := jsonb_set(d, array['employees', ia::text, 'weeks', wk, ix::text], to_jsonb(cb), true);
  d := jsonb_set(d, array['employees', ib::text, 'weeks', wk, ix::text], to_jsonb(ca), true);

  update team_state set data = d, updated_at = now() where team_id = p_team;
  return true;
end $$;

-- معاينة قبل الطلب: شيفت مين وشيفت مين في اليوم ده
create or replace function public.app_swap_look(p_team text, p_code text, p_emp text, p_with text, p_day date, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; me text; a text; b text;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then return jsonb_build_object('ok', false, 'error', 'bad_code'); end if;
  me := public._who_am_i(p_team, p_code, p_device, p_emp);
  if me is null then return jsonb_build_object('ok', false, 'error', 'no_emp'); end if;
  if p_with is null or btrim(p_with) = '' then return jsonb_build_object('ok', false, 'error', 'no_with'); end if;
  if p_day is null then return jsonb_build_object('ok', false, 'error', 'bad_day'); end if;

  a := public._roster_code(p_team, me, p_day);
  b := public._roster_code(p_team, btrim(p_with), p_day);
  return jsonb_build_object('ok', true,
    'from_emp', me, 'from_name', public._emp_name(p_team, me), 'from_code', a,
    'to_emp', btrim(p_with), 'to_name', public._emp_name(p_team, btrim(p_with)), 'to_code', b,
    'has_code', public._emp_has_code(p_team, btrim(p_with)),
    'locked', public._day_locked(p_team, p_day));
end $$;

-- طلب تبديل
create or replace function public.app_swap_request(p_team text, p_code text, p_emp text, p_with text, p_day date, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; me text; a text; b text; nid bigint; t_day date;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then return jsonb_build_object('ok', false, 'error', 'bad_code'); end if;
  me := public._who_am_i(p_team, p_code, p_device, p_emp);
  if me is null then return jsonb_build_object('ok', false, 'error', 'no_emp'); end if;
  if p_with is null or btrim(p_with) = '' or btrim(p_with) = me then
    return jsonb_build_object('ok', false, 'error', 'no_with');
  end if;
  if p_day is null then return jsonb_build_object('ok', false, 'error', 'bad_day'); end if;

  t_day := (now() at time zone 'Africa/Cairo')::date;
  if p_day < t_day then return jsonb_build_object('ok', false, 'error', 'past_day'); end if;
  if p_day > t_day + 60 then return jsonb_build_object('ok', false, 'error', 'far_day'); end if;
  if public._day_locked(p_team, p_day) then return jsonb_build_object('ok', false, 'error', 'locked'); end if;

  if public._emp_name(p_team, btrim(p_with)) is null then
    return jsonb_build_object('ok', false, 'error', 'no_with');
  end if;

  a := public._roster_code(p_team, me, p_day);
  b := public._roster_code(p_team, btrim(p_with), p_day);
  if a is null or b is null then return jsonb_build_object('ok', false, 'error', 'no_roster'); end if;
  if btrim(a) = '' or btrim(b) = '' then return jsonb_build_object('ok', false, 'error', 'no_roster'); end if;
  if btrim(a) = btrim(b) then return jsonb_build_object('ok', false, 'error', 'same_shift'); end if;
  if btrim(a) = 'V' or btrim(b) = 'V' then return jsonb_build_object('ok', false, 'error', 'has_leave'); end if;

  if exists(select 1 from public.app_swaps
             where team_id = p_team and day = p_day
               and status in ('pending', 'agreed')
               and (from_emp in (me, btrim(p_with)) or to_emp in (me, btrim(p_with)))) then
    return jsonb_build_object('ok', false, 'error', 'already_open');
  end if;

  insert into public.app_swaps(team_id, day, from_emp, to_emp, from_code, to_code, status)
  values (p_team, p_day, me, btrim(p_with), a, b, 'pending')
  returning id into nid;

  return jsonb_build_object('ok', true, 'id', nid, 'day', p_day, 'from_code', a, 'to_code', b,
    'has_code', public._emp_has_code(p_team, btrim(p_with)));
end $$;

-- موافقة الزميل أو رفضه (الزميل نفسه، أو المدير)
create or replace function public.app_swap_answer(p_team text, p_code text, p_emp text, p_id bigint, p_accept boolean, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; me text; s public.app_swaps; hit int;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then return jsonb_build_object('ok', false, 'error', 'bad_code'); end if;
  me := public._who_am_i(p_team, p_code, p_device, p_emp);

  select * into s from public.app_swaps where id = p_id and team_id = p_team;
  if s.id is null then return jsonb_build_object('ok', false, 'error', 'no_swap'); end if;
  if r <> 'manager' and (me is null or me <> s.to_emp) then
    return jsonb_build_object('ok', false, 'error', 'forbidden');
  end if;
  if s.status <> 'pending' then return jsonb_build_object('ok', false, 'error', 'not_pending'); end if;

  if coalesce(p_accept, false) then
    update public.app_swaps set status = 'agreed', agreed_at = now()
     where id = p_id and team_id = p_team and status = 'pending';
  else
    update public.app_swaps set status = 'rejected', decided_at = now(), decided_by = coalesce(me, 'manager')
     where id = p_id and team_id = p_team and status = 'pending';
  end if;
  get diagnostics hit = row_count;
  return jsonb_build_object('ok', true, 'changed', hit, 'status', case when coalesce(p_accept, false) then 'agreed' else 'rejected' end);
end $$;

-- اعتماد المدير: بيعمل التبديل في الروستر (أو يرفض)
create or replace function public.app_swap_decide(p_team text, p_code text, p_id bigint, p_approve boolean, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; s public.app_swaps; ok_swap boolean;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then return jsonb_build_object('ok', false, 'error', 'bad_code'); end if;
  if r <> 'manager' then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;

  select * into s from public.app_swaps where id = p_id and team_id = p_team;
  if s.id is null then return jsonb_build_object('ok', false, 'error', 'no_swap'); end if;
  if s.status not in ('pending', 'agreed') then return jsonb_build_object('ok', false, 'error', 'closed'); end if;

  if not coalesce(p_approve, false) then
    update public.app_swaps set status = 'rejected', decided_at = now(), decided_by = 'manager'
     where id = p_id and team_id = p_team;
    return jsonb_build_object('ok', true, 'status', 'rejected');
  end if;

  if public._day_locked(p_team, s.day) then return jsonb_build_object('ok', false, 'error', 'locked'); end if;

  ok_swap := public._roster_swap(p_team, s.from_emp, s.to_emp, s.day);
  if not ok_swap then return jsonb_build_object('ok', false, 'error', 'no_roster'); end if;

  update public.app_swaps set status = 'approved', decided_at = now(), decided_by = 'manager'
   where id = p_id and team_id = p_team;

  return jsonb_build_object('ok', true, 'status', 'approved', 'day', s.day,
    'from_emp', s.from_emp, 'to_emp', s.to_emp, 'from_code', s.from_code, 'to_code', s.to_code);
end $$;

-- قايمة الطلبات: المدير بيشوف كل حاجة، والموظف طلباته هو بس
create or replace function public.app_swaps_list(p_team text, p_code text, p_emp text default null, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; me text; rows jsonb;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then return jsonb_build_object('ok', false, 'error', 'bad_code'); end if;
  me := public._who_am_i(p_team, p_code, p_device, p_emp);

  if r = 'manager' then
    select coalesce(jsonb_agg(jsonb_build_object(
             'id', s.id, 'day', s.day, 'from_emp', s.from_emp, 'to_emp', s.to_emp,
             'from_name', public._emp_name(p_team, s.from_emp), 'to_name', public._emp_name(p_team, s.to_emp),
             'from_code', s.from_code, 'to_code', s.to_code, 'status', s.status,
             'created_at', s.created_at, 'agreed_at', s.agreed_at, 'decided_at', s.decided_at,
             'has_code', public._emp_has_code(p_team, s.to_emp)) order by s.created_at desc), '[]'::jsonb) into rows
    from public.app_swaps s
    where s.team_id = p_team and s.created_at > now() - interval '90 days';
  else
    if me is null then return jsonb_build_object('ok', true, 'role', r, 'emp_id', null, 'swaps', '[]'::jsonb); end if;
    select coalesce(jsonb_agg(jsonb_build_object(
             'id', s.id, 'day', s.day, 'from_emp', s.from_emp, 'to_emp', s.to_emp,
             'from_name', public._emp_name(p_team, s.from_emp), 'to_name', public._emp_name(p_team, s.to_emp),
             'from_code', s.from_code, 'to_code', s.to_code, 'status', s.status,
             'created_at', s.created_at, 'agreed_at', s.agreed_at, 'decided_at', s.decided_at,
             'has_code', public._emp_has_code(p_team, s.to_emp)) order by s.created_at desc), '[]'::jsonb) into rows
    from public.app_swaps s
    where s.team_id = p_team and (s.from_emp = me or s.to_emp = me)
      and s.created_at > now() - interval '90 days';
  end if;

  return jsonb_build_object('ok', true, 'role', r, 'emp_id', me, 'swaps', rows);
end $$;

grant execute on function public.app_swap_look(text, text, text, text, date, text) to anon;
grant execute on function public.app_swap_request(text, text, text, text, date, text) to anon;
grant execute on function public.app_swap_answer(text, text, text, bigint, boolean, text) to anon;
grant execute on function public.app_swap_decide(text, text, bigint, boolean, text) to anon;
grant execute on function public.app_swaps_list(text, text, text, text) to anon;
