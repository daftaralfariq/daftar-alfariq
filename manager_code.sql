-- ============================================================
-- تغيير كود المدير من جوه جلسة مدير شغالة (بدون ما الكود القديم يظهر)
-- يتطبق بعد: auth_security.sql, codes4.sql, codes_show.sql
--
-- القواعد:
--   1) اللي بيغيّر لازم يكون داخل بكود المدير أصلاً (مفيش طريق تاني).
--   2) الكود الجديد: أرقام بس، 4 إلى 12 رقم.
--   3) ممنوع يساوي كود الفريق ولا كود أي موظف (لو ساوى كود موظف، الموظف ده هيدخل مدير).
--   4) القديم بيتمسح بالاستبدال — مش بيتخزن ومش بيتعرض في أي مكان.
-- ============================================================

create or replace function public.app_manager_code_set(p_team text, p_code text, p_new_code text, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; nc text; tc record; clash text;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then
    return jsonb_build_object('ok', false, 'error', case when public._locked(p_team, p_device) then 'locked' else 'bad_code' end);
  end if;
  if r <> 'manager' then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;

  nc := btrim(coalesce(p_new_code, ''));
  if nc !~ '^[0-9]+$' then return jsonb_build_object('ok', false, 'error', 'code_digits'); end if;
  if length(nc) < 4 then return jsonb_build_object('ok', false, 'error', 'code_short'); end if;
  if length(nc) > 12 then return jsonb_build_object('ok', false, 'error', 'code_long'); end if;

  select * into tc from public.team_codes where team_id = p_team;
  if not found then return jsonb_build_object('ok', false, 'error', 'no_team'); end if;

  if tc.staff_hash is not null and extensions.crypt(nc, tc.staff_hash) = tc.staff_hash then
    return jsonb_build_object('ok', false, 'error', 'dup_team');
  end if;

  select c.emp_id into clash
    from public.emp_codes c
   where c.team_id = p_team and c.code_hash = extensions.crypt(nc, c.code_hash)
   limit 1;
  if clash is not null then
    return jsonb_build_object('ok', false, 'error', 'dup_emp', 'other', clash);
  end if;

  update public.team_codes
     set manager_hash = extensions.crypt(nc, extensions.gen_salt('bf'))
   where team_id = p_team;

  return jsonb_build_object('ok', true, 'changed', true);
end $$;

grant execute on function public.app_manager_code_set(text, text, text, text) to anon;
