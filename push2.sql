-- توجيه الإشعار لموظف واحد (null = الكل)
alter table public.push_queue add column if not exists emp_id text;

-- مساعد داخلي: يحط سطر في الطابور
create or replace function public._push_queue(p_team text, p_emp text, p_kind text, p_title text, p_body text)
returns void language plpgsql security definer set search_path = public, extensions as $$
begin
  insert into public.push_queue(team_id, emp_id, kind, title, body)
  values (p_team, nullif(btrim(coalesce(p_emp, '')), ''), left(coalesce(p_kind,'news'),24), left(coalesce(p_title,'Room Service'),90), left(coalesce(p_body,''),300));
exception when others then null;
end $$;
revoke all on function public._push_queue(text, text, text, text, text) from anon, authenticated;

-- طلب تبديل الشيفت: إشعار للزميل صاحب الطلب
create or replace function public.app_swap_request(p_team text, p_code text, p_emp text, p_with text, p_day date, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; me text; a text; b text; nid bigint; t_day date;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then
    return jsonb_build_object('ok', false, 'error', case when public._locked(p_team, p_device) then 'locked' else 'bad_code' end);
  end if;
  if r = 'emp' then
    me := public._emp_for(p_team, p_code);
    if me is null or me <> p_emp then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;
  else
    me := btrim(coalesce(p_emp, ''));
    if public._emp_name(p_team, me) is null then return jsonb_build_object('ok', false, 'error', 'no_emp'); end if;
  end if;
  t_day := (now() at time zone 'Africa/Cairo')::date;
  if p_day is null then return jsonb_build_object('ok', false, 'error', 'bad_day'); end if;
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

  -- إشعار للزميل اللي اتبعتله الطلب
  perform public._push_queue(p_team, btrim(p_with), 'swap', 'طلب تبديل شيفت',
    public._emp_name(p_team, me) || ' عايز يبدّل معاك شيفت يوم ' || to_char(p_day, 'DD/MM') || '. افتح التطبيق ووافق أو ارفض.');

  return jsonb_build_object('ok', true, 'id', nid, 'day', p_day, 'from_code', a, 'to_code', b,
    'has_code', public._emp_has_code(p_team, btrim(p_with)));
end $$;
grant execute on function public.app_swap_request(text, text, text, text, date, text) to anon;
