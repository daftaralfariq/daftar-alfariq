-- صور الموظفين: بتتخزن في الداتابيز كـ data URL صغيرة (بعد تصغيرها على الموبايل)
create table if not exists public.team_photos (
  team_id text not null,
  emp_id text not null,
  data text not null,
  updated_at timestamptz not null default now(),
  primary key (team_id, emp_id)
);
alter table public.team_photos enable row level security;

create or replace function public.app_photo_set(p_team text, p_code text, p_emp text, p_data text)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text;
begin
  r := public._role_for(p_team, p_code);
  if r is null then return jsonb_build_object('ok', false, 'error', 'bad_code'); end if;
  if r <> 'manager' then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;
  if p_data is null or length(p_data) < 50 then
    delete from public.team_photos where team_id = p_team and emp_id = p_emp;
    return jsonb_build_object('ok', true, 'removed', true);
  end if;
  if length(p_data) > 400000 then return jsonb_build_object('ok', false, 'error', 'too_large'); end if;
  if p_data not like 'data:image/%' then return jsonb_build_object('ok', false, 'error', 'bad_type'); end if;
  insert into public.team_photos(team_id, emp_id, data, updated_at)
  values (p_team, p_emp, p_data, now())
  on conflict (team_id, emp_id) do update set data = excluded.data, updated_at = now();
  return jsonb_build_object('ok', true, 'bytes', length(p_data));
end $$;

create or replace function public.app_photos(p_team text, p_code text)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; out_photos jsonb;
begin
  r := public._role_for(p_team, p_code);
  if r is null then return jsonb_build_object('ok', false, 'error', 'bad_code'); end if;
  select coalesce(jsonb_object_agg(emp_id, data), '{}'::jsonb) into out_photos
  from public.team_photos where team_id = p_team;
  return jsonb_build_object('ok', true, 'photos', out_photos);
end $$;

grant execute on function public.app_photo_set(text, text, text, text) to anon;
grant execute on function public.app_photos(text, text) to anon;
