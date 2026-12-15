CREATE VIEW units AS FROM 'units.parquet';
CREATE VIEW components AS FROM 'components.parquet';
CREATE TEMP TABLE live AS SELECT * FROM read_csv_auto('live.csv',sample_size=-1);
CREATE TEMP TABLE differences AS
 SELECT coalesce(a.mukey,b.mukey) mukey,coalesce(a.cokey,b.cokey) cokey,
 a.compname AS source_name,b.compname AS received_name,a.pct AS source_pct,b.pct AS received_pct,
 a.aggname AS source_unit,b.muname AS received_unit
 FROM components a FULL OUTER JOIN live b USING(mukey,cokey)
 WHERE a.cokey IS NULL OR b.cokey IS NULL OR a.pct IS DISTINCT FROM b.pct
 OR a.compname IS DISTINCT FROM b.compname OR a.aggname IS DISTINCT FROM b.muname;
CREATE TEMP TABLE comparison AS
WITH soils AS (
 SELECT h.cokey,bool_or(h.hzname='R' OR t.texture='BR') AS at_surface
 FROM 'horizons.csv' h LEFT JOIN 'textures.csv' t USING(chkey)
 WHERE h.top=0 GROUP BY h.cokey
), observed AS (
 SELECT l.*, lower(trim(l.compname))='rock outcrop' AS named,
        coalesce(s.at_surface,false) AS direct,
        coalesce(r.reskind='Lithic bedrock',false) AS lithic
 FROM live l LEFT JOIN soils s USING(cokey) LEFT JOIN 'limits.csv' r USING(cokey)
), checks AS (
 SELECT mukey,
        count(pct)=count(*) AND count(distinct cokey)=count(*) AND sum(pct)=100
          AND min(pct)>=0 AND max(pct)<=100 AND count(distinct muname)=1 AS valid,
        regexp_matches(lower(trim(any_value(muname))), '^rock outcrop(,|$)') AS head_match,
        regexp_matches(lower(any_value(muname)), 'complex|association|quarr|pit|min(e|ed|ing)|urban|landfill|dump') AS exclusion,
        sum(if(named,pct,0)) AS share,
        sum(if(named AND direct,pct,0)) AS direct_pct,
        sum(if(named AND (direct OR lithic),pct,0)) AS loose_pct
 FROM observed GROUP BY mukey
)
SELECT u.*, valid AND head_match AND share>50 AS api_simple,
 valid AND head_match AND direct_pct>50 AS api_surface,
 valid AND head_match AND loose_pct>50 AS api_loose,
 valid AND head_match AND direct_pct>50 AND NOT exclusion AS api_guarded,
 strict_unit AND major_surface_pct>0 AND NOT disturbed_name AS unanchored_test,
 strict_unit AND barren_rock>50 AND NOT disturbed_name AS corroborated,
 strict_unit AND conflicting_cover>50 AS contradictory,
       strict_unit AND same_component_pct>50 AND NOT disturbed_name AS same_component
FROM units u JOIN checks USING (mukey);
