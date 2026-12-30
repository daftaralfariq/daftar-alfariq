-- تنبيهات المدير: طلبات إجازة منتظرة + شيفت بدأ ومفيش تسجيل حضور
-- الراوستر الحقيقي في weeks[weekStart] (weekStart = يوم الأحد)، والكود بيقول الشيفت.
-- بيشتغل بالكود المشترك للقراءة (read-only) — مفيش أي كتابة.
with t as (
  select (now() at time zone 'Africa/Cairo')::date as d,
         (extract(epoch from (now() at time zone 'Africa/Cairo')::time) / 60)::int as mins,
         (now() at time zone 'Africa/Cairo')::date - (extract(dow from (now() at time zone 'Africa/Cairo')::date)::int) as week_start
),
emp as (
  select e->>'id' as id,
         e->>'name' as name,
         coalesce(e->'weeks', '{}'::jsonb) as weeks,
         coalesce(e->'att', '{}'::jsonb) as att
  from team_state s, jsonb_array_elements(coalesce(s.data->'employees', '[]'::jsonb)) e
  where s.team_id = 'room-service'
),
-- كود الشيفت النهارده لكل موظف + ميعاد بدايته بالدقايق (null = مفيش تنبيه)
sh as (
  select emp.id, emp.name,
         upper(coalesce((emp.weeks -> (t.week_start::text) -> (extract(dow from t.d)::int)) #>> '{}', '')) as code,
         case upper(coalesce((emp.weeks -> (t.week_start::text) -> (extract(dow from t.d)::int)) #>> '{}', ''))
           when 'M'        then 7 * 60      -- صباحي (قرار صاحب العمل 30 ديسمبر: 7 الصبح)
           when 'A'        then 15 * 60     -- مسائي (قرار صاحب العمل 30 ديسمبر: 3 العصر)
           when 'N'        then 21 * 60     -- نايت
           when 'M7-7'     then 7 * 60      -- 7 الصبح - 7 بالليل
           when 'N7-7'     then 19 * 60     -- 7 بالليل - 7 الصبح
           when '12-08 PM' then 12 * 60     -- 12 الضهر - 8 بالليل
           when 'M-B7'     then 7 * 60      -- 7 الصبح (قرار صاحب العمل 30 ديسمبر)
           when 'B-M'      then 7 * 60      -- 7 الصبح
           when 'B-A'      then 15 * 60     -- 3 العصر
           when 'M7'       then 7 * 60      -- 7 الصبح (كود جديد من صاحب العمل 30 ديسمبر)
           when 'A3'       then 15 * 60     -- 3 العصر
           when 'N11'      then 23 * 60     -- 11 بالليل
           -- M-B / M-B5 / THE / END: صاحب العمل قال «الباقى عادى كنسليه» — مفيش تنبيه ليهم
           else null                        -- OFF / V / M-B / M-B5 / THE / END
         end as start_min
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
       ('شيفته بدأ (' || sh.code || ') ومفيش تسجيل حضور') as detail
from sh, t, emp
where emp.id = sh.id
  and t.d >= date '2027-01-01'
  and sh.start_min is not null
  and t.mins >= sh.start_min + 15
  and (emp.att ->> (t.d::text)) is null

order by 1, 3;
