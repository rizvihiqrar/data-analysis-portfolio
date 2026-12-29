-- name: kpis
select (select round(sum(order_total), 2) from orders) as revenue,
       (select count(*) from orders) as orders,
       (select count(distinct customer_id) from orders) as customers,
       round((select sum(order_total) from orders) / (select count(*) from orders), 2) as avg_order_value,
       round((select count(*) from (select customer_id from orders group by 1 having count(*) >= 2))
             * 1.0 / (select count(distinct customer_id) from orders), 4) as repeat_customer_rate;
-- name: by_category
select p.category, round(sum(i.line_total), 2) as revenue, count(distinct i.order_id) as orders
from clean_items i join products p using (product_id)
group by 1 order by revenue desc;
-- name: by_city
select c.city, round(sum(o.order_total), 2) as revenue, count(*) as orders
from orders o join clean_customers c using (customer_id)
group by 1 order by revenue desc;
-- name: by_month
select strftime(order_date, '%Y-%m') as month, round(sum(order_total), 2) as revenue, count(*) as orders
from orders group by 1 order by 1;
