-- name: load_assignments
-- one row per label in the run; the same comment can appear twice
create or replace table run_assignments as
select row_number() over () as row_no, comment_id, theme from assignments_raw;
-- name: unassigned
-- comments the run never labelled
select c.comment_id
from comments c
left join run_assignments a using (comment_id)
where a.comment_id is null
order by 1;
-- name: assigned_twice
-- comments that got more than one label
select comment_id, count(*) as labels, string_agg(theme, ' + ' order by theme) as themes
from run_assignments
where comment_id in (select comment_id from comments)
group by 1
having count(*) > 1
order by 1;
-- name: unknown_ids
-- labels for a comment that is not in the file
select a.row_no, a.comment_id, a.theme
from run_assignments a
left join comments c using (comment_id)
where c.comment_id is null
order by 1;
-- name: off_list
-- labels that are not on the fixed theme list
select a.row_no, a.comment_id, a.theme
from run_assignments a
left join themes t using (theme)
where t.theme is null
order by 1;
-- name: theme_counts
-- comments per theme, counting each comment once, only for labels on the list
select t.theme, count(distinct a.comment_id) as comments
from themes t
left join run_assignments a on a.theme = t.theme and a.comment_id in (select comment_id from comments)
group by 1
order by comments desc, t.theme;
-- name: quote_check
-- each quote must appear word for word in a comment the run put under that theme
select q.theme, q.quote,
       exists (
         select 1 from run_assignments a join comments c using (comment_id)
         where a.theme = q.theme and contains(c.text, q.quote)
       ) as found
from quotes q
order by q.theme, q.quote;
