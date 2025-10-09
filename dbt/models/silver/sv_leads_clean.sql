{{ config(materialized='incremental', unique_key='lead_id') }}

with base as (
  select * from {{ ref('br_leads_raw') }}
)
select
  lead_id,
  event_ts,
  coalesce(nullif(trim(lower(lead_source)), ''), 'unknown') as lead_source,
  coalesce(nullif(trim(upper(country)), ''), 'UNKNOWN') as country,
  case when age between 0 and 120 then age end as age,
  case when revenue >= 0 then revenue end as revenue,
  lead_description,
  converted,
  ingest_ts
from base
{% if is_incremental() %}
where event_ts > (select ifnull(max(event_ts), timestamp '1970-01-01') from {{ this }})
{% endif %}
