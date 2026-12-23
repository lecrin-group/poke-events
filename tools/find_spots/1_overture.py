import duckdb,time
c=duckdb.connect('ov.db');c.execute("install httpfs;load httpfs;install spatial;load spatial;set s3_region='us-west-2'")
t=time.time()
src="read_parquet('s3://overturemaps-us-west-2/release/2026-12-16.0/theme=places/type=place/*',hive_partitioning=1)"
c.execute(f"""create or replace table p as select id,names.primary as name,taxonomy.primary as cat,taxonomy.hierarchy as hier,taxonomy.alternates as alt,basic_category as bc,confidence as conf,websites,phones,addresses,sources,operating_status as st,(bbox.xmin+bbox.xmax)/2 as lng,(bbox.ymin+bbox.ymax)/2 as lat from {src} where bbox.xmin between 122.9 and 146 and bbox.ymin between 24 and 45.6""")
print(c.execute("select count(*),count(websites) from p").fetchall(),time.time()-t)
