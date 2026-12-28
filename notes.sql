-- ============================================================
-- ملاحظات المدير لموظف واحد: نص بس، من المدير، والموظف بيعلم «تم الاطلاع»
-- يتطبق بعد: rbac.sql
--
-- القواعد:
--   1) الإرسال للمدير بس.
--   2) الموظف بيشوف الملاحظات اللي باسمه هو بس — من السيرفر مش من الشاشة.
--   3) «تم الاطلاع» بيتحط مرة واحدة، وصاحب الملاحظة بس هو اللي بيحطها.
--   4) الملاحظة مالهاش أي علاقة بالحضور ولا الإجازات ولا الرصيد.
-- ============================================================

create table if not exists public.app_notes (
  id bigserial primary key,
  team_id text not null,
  emp_id text not null,
  body text not null,
  created_at timestamptz not null default now(),
  read_at timestamptz
);
create index if not exists app_notes_team_emp on public.app_notes (team_id, emp_id, created_at desc);
alter table public.app_notes enable row level security;
revoke all on public.app_notes from anon, authenticated;

-- مين صاحب الكود ده؟ (كود شخصي = صاحبه، كود فريق = الاسم المطالب بيه)
create or replace function public._who_am_i(p_team text, p_code text, p_device text, p_emp text)
returns text language plpgsql security definer set search_path = public, extensions as $$
declare r text; me text;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then return null; end if;
  if r = 'manager' then return 'manager'; end if;
  if r = 'emp' then return public._emp_for(p_team, p_code); end if;
  if p_emp is null or length(btrim(p_emp)) not between 1 and 40 then return null; end if;
  select e->>'id' into me
  from team_state t, jsonb_array_elements(coalesce(t.data->'employees','[]'::jsonb)) e
  where t.team_id = p_team and e->>'id' = btrim(p_emp)
  limit 1;
  return me;
end $$;

-- إرسال ملاحظة (مدير بس)
create or replace function public.app_note_send(p_team text, p_code text, p_emp text, p_body text, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; ok_emp boolean; b text; nid bigint;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then return jsonb_build_object('ok', false, 'error', 'bad_code'); end if;
  if r <> 'manager' then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;

  b := btrim(coalesce(p_body, ''));
  if length(b) < 1 then return jsonb_build_object('ok', false, 'error', 'empty'); end if;
  if length(b) > 600 then b := left(b, 600); end if;

  select exists(
    select 1 from team_state t, jsonb_array_elements(coalesce(t.data->'employees','[]'::jsonb)) e
    where t.team_id = p_team and e->>'id' = p_emp
  ) into ok_emp;
  if not ok_emp then return jsonb_build_object('ok', false, 'error', 'no_emp'); end if;

  insert into public.app_notes(team_id, emp_id, body) values (p_team, p_emp, b) returning id into nid;
  return jsonb_build_object('ok', true, 'id', nid);
end $$;

-- قراءة الملاحظات: المدير بيشوف كل حاجة، والموظف بيشوف اللي باسمه بس
drop function if exists public.app_notes_list(text, text, text, text);
create or replace function public.app_notes_list(p_team text, p_code text, p_emp text default null, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; me text; rows jsonb;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then return jsonb_build_object('ok', false, 'error', 'bad_code'); end if;
  me := public._who_am_i(p_team, p_code, p_device, p_emp);

  if r = 'manager' then
    select coalesce(jsonb_agg(jsonb_build_object('id', id, 'emp_id', emp_id, 'body', body,
             'created_at', created_at, 'read_at', read_at) order by created_at desc), '[]'::jsonb) into rows
    from public.app_notes where team_id = p_team and created_at > now() - interval '120 days';
  else
    if me is null then return jsonb_build_object('ok', true, 'role', r, 'emp_id', null, 'notes', '[]'::jsonb); end if;
    select coalesce(jsonb_agg(jsonb_build_object('id', id, 'emp_id', emp_id, 'body', body,
             'created_at', created_at, 'read_at', read_at) order by created_at desc), '[]'::jsonb) into rows
    from public.app_notes where team_id = p_team and emp_id = me and created_at > now() - interval '120 days';
  end if;

  return jsonb_build_object('ok', true, 'role', r, 'emp_id', me, 'notes', rows);
end $$;

-- «تم الاطلاع»: صاحب الملاحظة بس
drop function if exists public.app_note_read(text, text, text, bigint, text);
create or replace function public.app_note_read(p_team text, p_code text, p_emp text, p_id bigint, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; me text; hit int;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then return jsonb_build_object('ok', false, 'error', 'bad_code'); end if;
  if r = 'manager' then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;
  me := public._who_am_i(p_team, p_code, p_device, p_emp);
  if me is null then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;

  update public.app_notes set read_at = now()
   where id = p_id and team_id = p_team and emp_id = me and read_at is null;
  get diagnostics hit = row_count;
  return jsonb_build_object('ok', true, 'marked', hit);
end $$;

grant execute on function public.app_note_send(text, text, text, text, text) to anon;
grant execute on function public.app_notes_list(text, text, text, text) to anon;
grant execute on function public.app_note_read(text, text, text, bigint, text) to anon;
