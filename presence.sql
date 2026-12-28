-- ============================================================
-- حضور «جوه النطاق دلوقتي» — نبضة خفيفة من التطبيق المفتوح
-- يتطبق بعد: schema.sql, photos.sql, emp_codes.sql, geo_attendance.sql, auth_security.sql
--
-- صف واحد لكل موظف، بيتكتب فوقه كل نبضة: داخل/بره + وقت آخر نبضة.
-- مفيش إحداثيات ولا مسار ولا تاريخ حركة — الصف القديم بيتمسح.
-- ============================================================

create table if not exists public.presence (
  team_id text not null,
  emp_id text not null,
  inside boolean not null,
  at timestamptz not null default now(),
  primary key (team_id, emp_id)
);
alter table public.presence enable row level security;
revoke all on public.presence from anon, authenticated;

create or replace function public.app_presence(p_team text, p_code text, p_emp text, p_inside boolean, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; me text; ok_emp boolean;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then
    return jsonb_build_object('ok', false, 'error', case when public._locked(p_team, p_device) then 'locked' else 'bad_code' end);
  end if;
  if r = 'emp' then
    me := public._emp_for(p_team, p_code);
    if me is null or me <> p_emp then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;
  end if;
  select exists(
    select 1 from team_state t, jsonb_array_elements(coalesce(t.data->'employees','[]'::jsonb)) e
    where t.team_id = p_team and e->>'id' = p_emp
  ) into ok_emp;
  if not ok_emp then return jsonb_build_object('ok', false, 'error', 'no_emp'); end if;

  insert into public.presence(team_id, emp_id, inside, at)
  values (p_team, p_emp, coalesce(p_inside, false), now())
  on conflict (team_id, emp_id) do update set inside = excluded.inside, at = now();

  -- مفيش داعي نحتفظ بأي حاجة أقدم من ساعتين
  delete from public.presence where team_id = p_team and at < now() - interval '2 hours';

  return jsonb_build_object('ok', true);
end $$;

grant execute on function public.app_presence(text, text, text, boolean, text) to anon;

-- app_get: المدير بيشوف النبضات (داخل/بره + عمر النبضة بالثواني)، والموظف مبيشوفش نبضات غيره
drop function if exists public.app_get(text, text, text);
create or replace function public.app_get(p_team text, p_code text, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; d jsonb; u timestamptz; me text;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then
    return jsonb_build_object('ok', false, 'error', case when public._locked(p_team, p_device) then 'locked' else 'bad_code' end);
  end if;
  select data, updated_at into d, u from team_state where team_id = p_team;
  d := coalesce(d, '{}'::jsonb);
  if r = 'emp' then
    me := public._emp_for(p_team, p_code);
    d := jsonb_build_object(
      'employees', coalesce((select jsonb_agg(e) from jsonb_array_elements(coalesce(d->'employees','[]'::jsonb)) e where e->>'id' = me), '[]'::jsonb),
      'team_schedule', coalesce((select jsonb_agg(jsonb_build_object('id', e->>'id', 'name', e->>'name', 'role', e->>'role', 'dept', e->>'dept', 'schedule', coalesce(e->'schedule','[]'::jsonb))) from jsonb_array_elements(coalesce(d->'employees','[]'::jsonb)) e), '[]'::jsonb),
      'leaves', coalesce((select jsonb_agg(l) from jsonb_array_elements(coalesce(d->'leaves','[]'::jsonb)) l where l->>'empId' = me), '[]'::jsonb),
      'meta', coalesce(d->'meta','{}'::jsonb)
    );
  elsif r = 'manager' then
    d := d || jsonb_build_object(
      'emp_codes', coalesce((select jsonb_object_agg(emp_id, jsonb_build_object('disabled', disabled, 'len', code_len)) from emp_codes where team_id = p_team), '{}'::jsonb),
      'presence', coalesce((select jsonb_agg(jsonb_build_object('id', emp_id, 'inside', inside, 'age', extract(epoch from (now() - at))::int)) from public.presence where team_id = p_team and at > now() - interval '2 hours'), '[]'::jsonb)
    );
  end if;
  return jsonb_build_object('ok', true, 'role', r, 'emp_id', public._emp_for(p_team, p_code), 'data', d, 'updated_at', u);
end $$;

grant execute on function public.app_get(text, text, text) to anon;
