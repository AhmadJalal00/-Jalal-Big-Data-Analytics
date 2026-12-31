-- GoogleSQL study queries. The instructor's ten exact prompts and assigned month were not supplied.
-- Bind @month as an INT64 from 1 through 12. Use the US processing location.
-- This script reads public data into a temporary table. Check the bytes estimate before running.
DECLARE d DATE DEFAULT DATE(2018,@month,1);
CREATE TEMP TABLE trips AS
SELECT pickup_datetime AS started, dropoff_datetime AS finished,
       pickup_location_id AS zone, dropoff_location_id AS destination,
       passenger_count AS passengers, trip_distance AS miles, fare_amount AS fare,
       total_amount AS total, tip_amount AS tip
FROM `bigquery-public-data.new_york_taxi_trips.tlc_yellow_trips_2018`
WHERE pickup_datetime>=TIMESTAMP(d,'America/New_York')
AND pickup_datetime<TIMESTAMP(DATE_ADD(d,INTERVAL 1 MONTH),'America/New_York');
-- 1. Monthly volume
SELECT COUNT(*) AS rides FROM trips;
-- 2. Daily totals
SELECT DATE(started,'America/New_York') AS day, COUNT(*) AS rides FROM trips GROUP BY day ORDER BY day;
-- 3. Typical distance
SELECT AVG(miles) AS mean_miles, APPROX_QUANTILES(miles,100)[OFFSET(50)] AS median_miles FROM trips WHERE miles>0;
-- 4. Passenger mix
SELECT passengers,COUNT(*) AS rides FROM trips GROUP BY passengers ORDER BY rides DESC;
-- 5. Active pickup zones
SELECT zone, COUNT(*) AS rides FROM trips GROUP BY zone ORDER BY rides DESC LIMIT 10;
-- 6. Fare and total by origin
SELECT zone, AVG(fare) AS mean_fare, AVG(total) AS mean_total FROM trips WHERE fare>0 GROUP BY zone HAVING COUNT(*)>=100 ORDER BY mean_fare DESC;
-- 7. Routes with high fare per mile
SELECT zone,destination,SAFE_DIVIDE(SUM(fare),SUM(miles)) AS usd_per_mile FROM trips
 WHERE fare>0 AND miles>0 GROUP BY zone,destination HAVING COUNT(*)>=100 ORDER BY usd_per_mile DESC LIMIT 20;
-- 8. Busiest routes within origin
WITH r AS (SELECT zone,destination,COUNT(*) AS n FROM trips GROUP BY zone,destination)
SELECT *,DENSE_RANK() OVER(PARTITION BY zone ORDER BY n DESC) AS position FROM r QUALIFY position<=3;
-- 9. Change from previous observed day
WITH daily AS (SELECT DATE(started,'America/New_York') AS day,COUNT(*) AS rides FROM trips GROUP BY day)
SELECT *,rides-LAG(rides) OVER(ORDER BY day) AS change_in_rides,SUM(rides) OVER(ORDER BY day) AS running_rides FROM daily ORDER BY day;
-- 10. Anomalous values, including overlaps
SELECT COUNTIF(finished<=started) AS invalid_time, COUNTIF(miles<=0) AS invalid_distance,
 COUNTIF(fare<0) AS negative_fare,COUNTIF(tip>fare AND fare>0) AS high_tip FROM trips;
