-- name: dedupe
create or replace table events_clean as
select distinct session_id, event_name, event_time from events;
-- name: per_session
create or replace table per_session as
select s.session_id, s.device,
       min(event_time) filter (event_name = 'view_item') as t_view,
       min(event_time) filter (event_name = 'add_to_cart') as t_cart,
       min(event_time) filter (event_name = 'begin_checkout') as t_checkout,
       min(event_time) filter (event_name = 'purchase') as t_purchase
from sessions s left join events_clean e using (session_id)
group by 1, 2;
-- name: skipped_steps
-- sessions that show a step without the step before it
select session_id,
       case when t_purchase is not null and t_checkout is null then 'purchase without checkout'
            when t_cart is not null and t_view is null then 'add to cart without a view' end as problem
from per_session
where (t_purchase is not null and t_checkout is null) or (t_cart is not null and t_view is null)
order by 1;
-- name: naive
-- what a dashboard shows when it counts sessions per event and trusts the data
select event_name as step, count(distinct session_id) as sessions
from events_clean
group by 1
order by case event_name when 'view_item' then 1 when 'add_to_cart' then 2 when 'begin_checkout' then 3 else 4 end;
-- name: strict
-- a session counts at a step only if it reached every step before it, in order
select 1 as n, 'view_item' as step, count(*) as sessions from per_session where t_view is not null
union all
select 2, 'add_to_cart', count(*) from per_session where t_view is not null and t_cart >= t_view
union all
select 3, 'begin_checkout', count(*) from per_session where t_view is not null and t_cart >= t_view and t_checkout >= t_cart
union all
select 4, 'purchase', count(*) from per_session
 where t_view is not null and t_cart >= t_view and t_checkout >= t_cart and t_purchase >= t_checkout
order by n;
-- name: by_device
select device,
       count(*) filter (where t_view is not null) as viewed,
       count(*) filter (where t_view is not null and t_cart >= t_view and t_checkout >= t_cart and t_purchase >= t_checkout) as purchased
from per_session group by 1 order by 1;
