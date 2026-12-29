-- name: typed
create or replace table typed as
select row_number() over () as rn,
       ride_id, rideable_type,
       try_cast(started_at as timestamp) as started,
       try_cast(ended_at as timestamp) as ended,
       nullif(trim(start_station_name), '') as start_station,
       nullif(trim(end_station_name), '') as end_station,
       try_cast(start_lat as double) as start_lat, try_cast(start_lng as double) as start_lng,
       member_casual as rider_type
from raw;
-- name: reasons
-- every row gets one reason, checked in this order, so the counts add up to the row count
create or replace table reasons as
select *,
       case
         when started is null or ended is null then 'unreadable time'
         when ended < started then 'ends before it starts'
         when start_station is null or end_station is null then 'missing station'
         when start_lat is null or start_lng is null then 'missing position'
         when date_diff('second', started, ended) < 60 then 'under one minute'
         when date_diff('second', started, ended) > 86400 then 'over a day'
         else 'kept'
       end as reason
from typed;
-- name: quality
select reason, count(*) as rows from reasons group by 1
order by case reason when 'kept' then 0 else 1 end, rows desc;
-- name: clean
create or replace table trips as
select ride_id, rideable_type, started, ended, start_station, end_station, start_lat, start_lng, rider_type,
       date_diff('second', started, ended) / 60.0 as minutes
from reasons where reason = 'kept';
-- name: kpis
select count(*) as trips,
       round(avg(minutes), 2) as average_minutes,
       round(median(minutes), 2) as median_minutes,
       count(distinct start_station) as start_stations
from trips;
-- name: by_hour
select hour(started) as hour, count(*) as trips from trips group by 1 order by 1;
-- name: by_day
select started::date as day, count(*) as trips from trips group by 1 order by 1;
-- name: top_stations
select start_station as station, count(*) as trips, round(avg(start_lat), 5) as lat, round(avg(start_lng), 5) as lng
from trips group by 1 order by trips desc, station limit 10;
-- name: stations
select start_station as station, count(*) as trips, round(avg(start_lat), 5) as lat, round(avg(start_lng), 5) as lng
from trips group by 1 order by trips desc, station;
-- name: by_rider
select rider_type, count(*) as trips, round(median(minutes), 2) as median_minutes from trips group by 1 order by trips desc;
