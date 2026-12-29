-- name: typed
create or replace table typed as
select row_number() over () as rn,
       InvoiceNo as invoice, StockCode as stock, Description as description,
       try_cast(Quantity as integer) as qty,
       try_cast(InvoiceDate as timestamp) as ts,
       try_cast(UnitPrice as double) as price,
       nullif(trim(CustomerID), '') as customer,
       Country as country
from raw;
-- name: reasons
-- every row gets exactly one reason, checked in this order, so the counts add up to the row count
create or replace table reasons as
select *,
       case
         when invoice like 'C%' then 'cancelled order'
         when customer is null then 'missing customer id'
         when row_number() over (partition by invoice, stock, description, qty, ts, price, customer, country order by rn) > 1 then 'repeated row'
         when qty is null or qty <= 0 or price is null or price <= 0 then 'bad quantity or price'
         else 'kept'
       end as reason
from typed;
-- name: quality
select reason, count(*) as rows from reasons group by 1
order by case reason when 'kept' then 0 when 'cancelled order' then 1 when 'missing customer id' then 2 when 'repeated row' then 3 else 4 end;
-- name: clean
create or replace table clean as
select invoice, stock, qty, ts, price, qty * price as amount, customer, country,
       date_trunc('month', ts)::date as month
from reasons where reason = 'kept';
