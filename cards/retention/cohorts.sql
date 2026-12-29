-- name: active
create or replace table active as
select customer, month from clean group by 1, 2;
-- name: first_month
create or replace table first_month as
select customer, min(month) as cohort from active group by 1;
-- name: retention
create or replace table retention as
select f.cohort,
       date_diff('month', f.cohort, a.month) as k,
       count(distinct a.customer) as active
from active a join first_month f using (customer)
group by 1, 2;
-- name: cohort_sizes
select cohort, count(*) as customers from first_month group by 1 order by 1;
-- name: frequency_segments
with per_customer as (
  select customer, count(distinct invoice) as invoices, sum(amount) as revenue,
         max(case when country = 'United Kingdom' then 1 else 0 end) as uk
  from clean group by 1
)
select case when invoices = 1 then '1 one-time (1 order)'
            when invoices <= 4 then '2 repeat (2 to 4 orders)'
            else '3 frequent (5 or more orders)' end as segment,
       count(*) as customers,
       round(sum(revenue), 2) as revenue
from per_customer group by 1 order by 1;
-- name: country_segments
with per_customer as (
  select customer, sum(amount) as revenue,
         case when max(case when country = 'United Kingdom' then 1 else 0 end) = 1 then 'United Kingdom' else 'Other countries' end as region
  from clean group by 1
)
select region, count(*) as customers, round(sum(revenue), 2) as revenue from per_customer group by 1 order by 1;
