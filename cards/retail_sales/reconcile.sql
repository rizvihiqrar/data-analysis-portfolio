-- One row per order: does the stored total equal the item lines and the payments?
-- {items} is replaced with order_items (before cleaning) or clean_items (after).
create or replace table recon as
select o.order_id,
       round(o.order_total * 100)::bigint as total_cents,
       coalesce(i.cents, 0) as items_cents,
       coalesce(p.cents, 0) as paid_cents
from orders o
left join (select order_id, round(sum(line_total) * 100)::bigint as cents from {items} group by 1) i using (order_id)
left join (select order_id, round(sum(amount) * 100)::bigint as cents from payments group by 1) p using (order_id);
