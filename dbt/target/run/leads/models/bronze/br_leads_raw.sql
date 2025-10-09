
  
    

    create or replace table `batista-393221`.`leads`.`br_leads_raw`
      
    
    

    
    OPTIONS()
    as (
      

-- Modelo bronze (lendo dados brutos gerados pelo Dataflow)
-- Normaliza tipos e garante consistência no esquema

select
  timestamp(event_ts) as event_ts,
  cast(lead_id as string) as lead_id,
  cast(lead_source as string) as lead_source,
  cast(country as string) as country,
  cast(age as int64) as age,
  cast(revenue as float64) as revenue,
  cast(lead_description as string) as lead_description,
  cast(converted as bool) as converted,
  timestamp(ingest_ts) as ingest_ts
from `batista-393221.leads.br_leads_raw`
    );
  