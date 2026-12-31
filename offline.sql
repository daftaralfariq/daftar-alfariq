-- ============================================================
-- تسجيل حضور محفوظ على الموبايل: لو النت قطع، العلامة بتتحفظ على الجهاز
-- وبتتبعت لوحدها لما النت يرجع — بوقتها الأصلي ومعلّمة إنها اتسجلت متأخر.
-- يتطبق بعد: locks.sql
-- ============================================================

drop function if exists public.app_att_geo_at(text, text, text, text, timestamptz, text);
create or replace function public.app_att_geo_at(p_team text, p_code text, p_emp text, p_date text, p_at timestamptz default null, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare
  r text; d jsonb; emp jsonb; cur text; today text; st text; late boolean; at timestamptz;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then
    return jsonb_build_object('ok', false, 'error', case when public._locked(p_team, p_device) then 'locked' else 'bad_code' end);
  end if;

  today := to_char((now() at time zone 'Africa/Cairo')::date, 'YYYY-MM-DD');
  if p_date is null or p_date !~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' then
    return jsonb_build_object('ok', false, 'error', 'bad_date');
  end if;
  -- مقبول: النهارده أو آخر 3 أيام (علامة محفوظة على الموبايل) — مش مستقبل
  if p_date::date > (now() at time zone 'Africa/Cairo')::date
     or p_date::date < (now() at time zone 'Africa/Cairo')::date - 3 then
    return jsonb_build_object('ok', false, 'error', 'bad_date');
  end if;

  if public._day_locked(p_team, p_date::date) then
    return jsonb_build_object('ok', false, 'error', 'locked_day');
  end if;

  select data into d from team_state where team_id = p_team for update;
  if d is null then return jsonb_build_object('ok', false, 'error', 'no_team'); end if;
  select v into emp from jsonb_array_elements(coalesce(d->'employees','[]'::jsonb)) v where v->>'id' = p_emp;
  if emp is null then return jsonb_build_object('ok', false, 'error', 'no_emp'); end if;

  cur := coalesce(emp->'att'->>p_date, '');
  if cur <> '' then return jsonb_build_object('ok', true, 'recorded', false, 'status', cur); end if;

  st := coalesce(emp->>'status', '');
  if (st = 'leave' or st = 'off') and coalesce(emp->>'statusDate','') = p_date then
    return jsonb_build_object('ok', true, 'recorded', false, 'status', st);
  end if;

  -- اتسجلت متأخر لو الوقت اللي اتاخدت فيه مش في نفس دقيقة الإرسال (أكتر من 10 دقايق فرق)
  late := p_at is not null and abs(extract(epoch from (now() - p_at))) > 600;
  at := coalesce(p_at, now());

  emp := jsonb_set(emp, '{att}', coalesce(emp->'att','{}'::jsonb) || jsonb_build_object(p_date,'present'), true);
  emp := jsonb_set(emp, '{attSrc}', coalesce(emp->'attSrc','{}'::jsonb) || jsonb_build_object(p_date, case when late then 'geo-late' else 'geo' end), true);
  emp := jsonb_set(emp, '{attAt}', coalesce(emp->'attAt','{}'::jsonb) || jsonb_build_object(p_date, to_jsonb(at)), true);
  if p_date = today then
    emp := jsonb_set(emp, '{checkIn}', to_jsonb(public._cairo_clock(at)), true);
    emp := jsonb_set(emp, '{status}', to_jsonb('present'::text), true);
    emp := jsonb_set(emp, '{statusDate}', to_jsonb(p_date), true);
  end if;

  d := jsonb_set(d, '{employees}', (select jsonb_agg(case when v->>'id' = p_emp then emp else v end) from jsonb_array_elements(d->'employees') v), true);
  update team_state set data = d, updated_at = now() where team_id = p_team;
  return jsonb_build_object('ok', true, 'recorded', true, 'status', 'present', 'late', late);
end $$;
grant execute on function public.app_att_geo_at(text, text, text, text, timestamptz, text) to anon;
