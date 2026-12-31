create or replace function public.app_att_geo(p_team text, p_code text, p_emp text, p_date text)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; d jsonb; emp jsonb; cur text; today text; st text; at timestamptz;
begin
  r := public._role_for(p_team, p_code);
  if r is null then return jsonb_build_object('ok', false, 'error', 'bad_code'); end if;
  today := to_char((now() at time zone 'Africa/Cairo')::date, 'YYYY-MM-DD');
  if p_date is null or p_date <> today then return jsonb_build_object('ok', false, 'error', 'bad_date'); end if;
  if public._day_locked(p_team, p_date::date) then return jsonb_build_object('ok', false, 'error', 'locked_day'); end if;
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
  at := now();
  emp := jsonb_set(emp, '{att}', coalesce(emp->'att','{}'::jsonb) || jsonb_build_object(p_date,'present'), true);
  emp := jsonb_set(emp, '{attSrc}', coalesce(emp->'attSrc','{}'::jsonb) || jsonb_build_object(p_date,'geo'), true);
  emp := jsonb_set(emp, '{attAt}', coalesce(emp->'attAt','{}'::jsonb) || jsonb_build_object(p_date, to_jsonb(at)), true);
  emp := jsonb_set(emp, '{checkIn}', to_jsonb(public._cairo_clock(at)), true);
  emp := jsonb_set(emp, '{status}', to_jsonb('present'::text), true);
  emp := jsonb_set(emp, '{statusDate}', to_jsonb(p_date), true);
  d := jsonb_set(d, '{employees}', (select jsonb_agg(case when v->>'id' = p_emp then emp else v end) from jsonb_array_elements(d->'employees') v), true);
  update team_state set data = d, updated_at = now() where team_id = p_team;
  return jsonb_build_object('ok', true, 'recorded', true, 'status', 'present');
end $$;
grant execute on function public.app_att_geo(text, text, text, text) to anon;
