-- تنبيهات المدير: طلبات إجازة منتظرة + شيفت بدأ ومفيش تسجيل حضور
-- بيشتغل بالكود المشترك للقراءة (read-only) — مفيش أي كتابة
with t as (
  select (now() at time zone 'Africa/Cairo')::date as d,
         (extract(epoch from (now() at time zone 'Africa/Cairo')::time) / 60)::int as mins
),
emp as (
  select e->>'id' as id,
         e->>'name' as name,
         coalesce(e->'schedule', '[]'::jsonb) as sch,
         coalesce(e->'att', '{}'::jsonb) as att
  from team_state s, jsonb_array_elements(coalesce(s.data->'employees', '[]'::jsonb)) e
  where s.team_id = 'room-service'
),
sh as (
  select emp.id, emp.name,
         (emp.sch -> ((extract(dow from t.d)::int + 1) % 7)) #>> '{}' as shift
  from emp, t
)
select 'leave' as kind,
       l->>'id' as ref,
       coalesce((select e2.name from emp e2 where e2.id = l->>'empId'), l->>'empId') as who,
       (l->>'from') || ' → ' || (l->>'to') as detail
from team_state s,
     jsonb_array_elements(coalesce(s.data->'leaves', '[]'::jsonb)) l
where s.team_id = 'room-service'
  and coalesce(l->>'status', 'pending') = 'pending'

union all

select 'shift' as kind,
       'shift:' || t.d::text || ':' || sh.id as ref,
       sh.name as who,
       ('شيفته بدأ ' || case sh.shift when 'morning' then '٩ الصبح' else '١ الضهر' end || ' ومفيش تسجيل حضور') as detail
from sh, t
where t.d >= date '2027-01-01'          -- التنبيهات دي تبدأ مع الشغل الحقيقي 1 يناير
  and sh.shift in ('morning', 'evening')
  and t.mins >= case sh.shift when 'morning' then 9 * 60 + 15 else 13 * 60 + 15 end
  and (select att from emp where emp.id = sh.id) ->> (t.d::text) is null

order by 1, 3;
