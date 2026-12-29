-- ============================================================
-- المدير يقدر يقرا الكود اللي حطه لكل موظف (عشان يبعته لصاحبه)
-- يتطبق بعد: codes4.sql
--
-- القواعد:
--   1) الكود بيتخزن زي ما هو في عمود code_plain، والهاش هو اللي بيتحقق منه الدخول.
--   2) القراءة للمدير بس (RPC لوحده بيفحص الدور)، والموظف مش بياخد أي أكواد في app_get.
--   3) لو الكود اتغيّر، العمود بيتحدّث معاه.
-- ============================================================

alter table public.emp_codes add column if not exists code_plain text;

-- نفس app_emp_code بتاعت codes4 + تخزين الكود المقروء
drop function if exists public.app_emp_code(text, text, text, text, boolean, text);

create or replace function public.app_emp_code(p_team text, p_code text, p_emp text, p_new_code text, p_disabled boolean, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; has boolean; nc text; tc record; hit text;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then
    return jsonb_build_object('ok', false, 'error', case when public._locked(p_team, p_device) then 'locked' else 'bad_code' end);
  end if;
  if r <> 'manager' then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;

  nc := btrim(coalesce(p_new_code, ''));

  if p_new_code is null and p_disabled is null then
    delete from public.emp_codes where team_id = p_team and emp_id = p_emp;
  elsif nc <> '' then
    if nc !~ '^[0-9]+$' then return jsonb_build_object('ok', false, 'error', 'code_digits'); end if;
    if length(nc) < 4 then return jsonb_build_object('ok', false, 'error', 'code_short'); end if;
    if length(nc) > 12 then return jsonb_build_object('ok', false, 'error', 'code_long'); end if;

    select c.emp_id into hit
      from public.emp_codes c
     where c.team_id = p_team and c.emp_id <> p_emp
       and c.code_hash = extensions.crypt(nc, c.code_hash)
     limit 1;
    if hit is not null then
      return jsonb_build_object('ok', false, 'error', 'dup_emp', 'other', hit);
    end if;

    select * into tc from public.team_codes where team_id = p_team;
    if found then
      if tc.manager_hash is not null and extensions.crypt(nc, tc.manager_hash) = tc.manager_hash then
        return jsonb_build_object('ok', false, 'error', 'dup_team');
      end if;
      if tc.staff_hash is not null and extensions.crypt(nc, tc.staff_hash) = tc.staff_hash then
        return jsonb_build_object('ok', false, 'error', 'dup_team');
      end if;
    end if;

    insert into public.emp_codes(team_id, emp_id, code_hash, disabled, code_len, code_plain, updated_at)
    values (p_team, p_emp, extensions.crypt(nc, extensions.gen_salt('bf')), coalesce(p_disabled, false), length(nc), nc, now())
    on conflict (team_id, emp_id) do update
      set code_hash = excluded.code_hash, disabled = excluded.disabled,
          code_len = excluded.code_len, code_plain = excluded.code_plain, updated_at = now();
  elsif p_disabled is not null then
    update public.emp_codes set disabled = p_disabled, updated_at = now() where team_id = p_team and emp_id = p_emp;
  end if;

  select exists(select 1 from public.emp_codes where team_id = p_team and emp_id = p_emp) into has;
  return jsonb_build_object('ok', true, 'has', has);
end $$;

grant execute on function public.app_emp_code(text, text, text, text, boolean, text) to anon;

-- قراءة الأكواد: للمدير بس
create or replace function public.app_emp_codes_read(p_team text, p_code text, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; rows jsonb;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then
    return jsonb_build_object('ok', false, 'error', case when public._locked(p_team, p_device) then 'locked' else 'bad_code' end);
  end if;
  if r <> 'manager' then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;

  select coalesce(jsonb_object_agg(emp_id, jsonb_build_object(
           'code', code_plain, 'disabled', disabled, 'len', code_len)), '{}'::jsonb) into rows
  from public.emp_codes where team_id = p_team;

  return jsonb_build_object('ok', true, 'codes', rows);
end $$;

grant execute on function public.app_emp_codes_read(text, text, text) to anon;
