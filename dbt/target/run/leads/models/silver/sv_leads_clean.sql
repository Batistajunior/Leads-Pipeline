-- back compat for old kwarg name
  
  
        
            
	    
	    
            
        
    

    

    merge into `batista-393221`.`leads`.`sv_leads_clean` as DBT_INTERNAL_DEST
        using (

with base as (
  select * from `batista-393221`.`leads`.`br_leads_raw`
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

where event_ts > (select ifnull(max(event_ts), timestamp '1970-01-01') from `batista-393221`.`leads`.`sv_leads_clean`)

        ) as DBT_INTERNAL_SOURCE
        on ((DBT_INTERNAL_SOURCE.lead_id = DBT_INTERNAL_DEST.lead_id))

    
    when matched then update set
        `lead_id` = DBT_INTERNAL_SOURCE.`lead_id`,`event_ts` = DBT_INTERNAL_SOURCE.`event_ts`,`lead_source` = DBT_INTERNAL_SOURCE.`lead_source`,`country` = DBT_INTERNAL_SOURCE.`country`,`age` = DBT_INTERNAL_SOURCE.`age`,`revenue` = DBT_INTERNAL_SOURCE.`revenue`,`lead_description` = DBT_INTERNAL_SOURCE.`lead_description`,`converted` = DBT_INTERNAL_SOURCE.`converted`,`ingest_ts` = DBT_INTERNAL_SOURCE.`ingest_ts`
    

    when not matched then insert
        (`lead_id`, `event_ts`, `lead_source`, `country`, `age`, `revenue`, `lead_description`, `converted`, `ingest_ts`)
    values
        (`lead_id`, `event_ts`, `lead_source`, `country`, `age`, `revenue`, `lead_description`, `converted`, `ingest_ts`)


    