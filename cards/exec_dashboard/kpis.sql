-- name: kpis
select round(sum(gross_sales), 2) as gross_sales,
       round(sum(discounts), 2) as discounts,
       round(sum(gross_sales) - sum(discounts), 2) as net_sales,
       round(sum(gross_sales) - sum(discounts) - sum(cogs), 2) as profit,
       round((sum(gross_sales) - sum(discounts) - sum(cogs)) / (sum(gross_sales) - sum(discounts)), 4) as profit_margin
from sales;
-- name: by_segment
select segment, round(sum(gross_sales) - sum(discounts), 2) as net_sales from sales group by 1 order by net_sales desc;
-- name: by_month
select month, round(sum(gross_sales) - sum(discounts), 2) as net_sales from sales group by 1 order by 1;
-- name: by_country
select country, round(sum(gross_sales) - sum(discounts) - sum(cogs), 2) as profit from sales group by 1 order by profit desc;
