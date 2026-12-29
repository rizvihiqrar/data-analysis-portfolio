-- Cleaning steps. Each one fixes one kind of dirty row and nothing else.
create or replace table clean_customers as
select customer_id, name, upper(left(lower(trim(city)), 1)) || substr(lower(trim(city)), 2) as city, signup_date
from customers;
create or replace table clean_items as
select item_id, order_id, product_id, quantity, unit_price, line_total
from order_items
where quantity > 0
  and product_id in (select product_id from products)
qualify row_number() over (partition by order_id, product_id, quantity, unit_price order by item_id) = 1;
