-- Collapse one-to-many profile records before accumulating shares.
CREATE TEMP TABLE components AS
WITH surfaces AS (
 SELECT cokey, bool_or(hzname='R') AS has_r, bool_or(br=1) AS has_br,
        bool_or(nonbr=1) AS nonbr, count(*) AS surfaces
 FROM read_csv_auto('surface.csv') GROUP BY cokey
), rocks AS (
 SELECT cokey, bool_or(reskind='Lithic bedrock' AND depth=0) AS lithic,
        bool_or(reskind='Lithic bedrock' AND depth>0) AS buried
 FROM read_csv_auto('restrictions.csv') GROUP BY cokey
)
SELECT s.*, lower(trim(compname))='rock outcrop' AS exact_name,
       lower(trim(compname))='rock outcrop' AND kind='Miscellaneous area' AS rock,
       coalesce(has_r,false) AS r, coalesce(has_br,false) AS br,
       coalesce(lithic,false) AS at_zero, coalesce(buried,false) AS below_zero,
       coalesce(nonbr,false) AS other_texture, coalesce(surfaces,0) AS n_surface
FROM read_csv_auto('source.csv',sample_size=-1) s
LEFT JOIN surfaces USING(cokey) LEFT JOIN rocks USING(cokey);

CREATE TEMP TABLE units AS
WITH shares AS (
 SELECT mukey, any_value(muname) AS muname, any_value(mukind) AS mukind,
        any_value(area) AS area, any_value(acres) AS acres,
        arg_max(compname,pct) AS largest, max(pct) AS largest_pct,
        count(*) AS n, sum(pct) AS total,
        count(DISTINCT cokey)=count(*) AND count(pct)=count(*) AND min(pct)>=0 AND max(pct)<=100 AND sum(pct)=100 AS complete,
        count(major)=count(*) AND count(*) FILTER(major='Yes')=1 AND bool_or(rock AND major='Yes') AS one_major,
        sum(if(rock,pct,0)) AS rock_pct, sum(if(exact_name,pct,0)) AS name_pct,
        sum(if(contains(lower(compname),'outcrop'),pct,0)) AS broad_pct,
        sum(if(cover='Barren land' AND detail='Rock',pct,0)) AS barren_rock,
        sum(if(cover IN ('Tree cover','Shrub cover','Grass/herbaceous cover','Crop cover','Water cover'),pct,0)) AS conflicting_cover,
        sum(if(cover IS NULL,pct,0)) AS no_cover,
        sum(if(r OR br OR at_zero,pct,0)) AS physical,
        sum(if(rock AND major='Yes' AND (r OR br OR at_zero),pct,0)) AS major_surface_pct,
        sum(if(rock AND major='Yes' AND cover='Barren land' AND detail='Rock'
               AND (r OR br OR at_zero),pct,0)) AS same_component_pct,
        sum(if(rock AND major='Yes' AND (r OR br),pct,0)) AS major_rbr_pct,
        sum(if(at_zero,pct,0)) AS lithic_pct,
        sum(if(below_zero,pct,0)) AS buried_pct,
        sum(if(other_texture,pct,0)) AS other_pct,
        sum(if(n_surface=0,pct,0)) AS missing_top_pct
 FROM components GROUP BY mukey
), tests AS (
 SELECT *, regexp_matches(lower(trim(muname)), '^rock outcrop(,|$)') AS anchored,
        regexp_matches(lower(muname),'quarr|pit(s)?[, -]|min(e|ed|ing)|urban|landfill|dump') AS disturbed_name,
        coalesce(complete AND one_major AND rock_pct>50 AND mukind='Consociation',false) AS strict_unit
 FROM shares
)
SELECT *, strict_unit AND anchored AND major_surface_pct>0 AS prior,
       complete AND name_pct>50 AND anchored AS simple,
       complete AND barren_rock>50 AS cover_check,
       complete AND physical>50 AS physical_check
FROM tests ORDER BY mukey;
