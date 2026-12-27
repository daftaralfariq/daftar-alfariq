select l->>'id' as id,
       coalesce((select x->>'name' from jsonb_array_elements(t.data->'employees') x where x->>'id' = l->>'empId' limit 1), '?') as name,
       l->>'from' as dfrom, l->>'to' as dto, l->>'type' as type
from public.team_state t
cross join lateral jsonb_array_elements(t.data->'leaves') l
where t.team_id='room-service' and l->>'status'='pending';
