
  
    

    create or replace table `batista-393221`.`leads`.`gd_leads_kpis`
      
    
    

    
    OPTIONS()
    as (
      

select
  date_trunc(event_ts, month) as month,
  country,
  lead_source,
  count(*) as leads_total,
  sum(case when converted then 1 else 0 end) as leads_convertidos,
  safe_divide(sum(case when converted then 1 else 0 end), count(*)) as taxa_conversao,
  avg(revenue) as revenue_medio,
  sum(coalesce(revenue,0)) as revenue_total
from `batista-393221`.`leads`.`sv_leads_clean`
group by 1,2,3
    );
  