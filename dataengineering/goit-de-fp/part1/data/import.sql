CREATE DATABASE IF NOT EXISTS olympic_dataset CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE olympic_dataset;
CREATE TABLE IF NOT EXISTS athlete_bio (
 athlete_id BIGINT, name TEXT, sex VARCHAR(20), born VARCHAR(100),
 height VARCHAR(100), weight VARCHAR(100), country TEXT,
 country_noc VARCHAR(20), description LONGTEXT, special_notes LONGTEXT
) CHARACTER SET utf8mb4;
CREATE TABLE IF NOT EXISTS athlete_event_results (
 edition VARCHAR(150), edition_id BIGINT, country_noc VARCHAR(20),
 sport VARCHAR(150), event TEXT, result_id BIGINT, athlete TEXT,
 athlete_id BIGINT, pos VARCHAR(100), medal VARCHAR(50), isTeamSport VARCHAR(20)
) CHARACTER SET utf8mb4;
-- Run once on empty tables to avoid duplicate rows.
LOAD DATA LOCAL INFILE '/data/athlete_bio.csv'
INTO TABLE athlete_bio CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' ESCAPED BY ''
LINES TERMINATED BY '\r\n' IGNORE 1 LINES
(athlete_id,name,sex,born,height,weight,country,country_noc,description,@special_notes)
SET special_notes = TRIM(TRAILING '\r' FROM @special_notes);
SHOW WARNINGS LIMIT 20;
LOAD DATA LOCAL INFILE '/data/athlete_event_results.csv'
INTO TABLE athlete_event_results CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' ESCAPED BY ''
LINES TERMINATED BY '\n' IGNORE 1 LINES
(edition,edition_id,country_noc,sport,event,result_id,athlete,athlete_id,pos,medal,@isTeamSport)
SET isTeamSport = TRIM(TRAILING '\r' FROM @isTeamSport);
SHOW WARNINGS LIMIT 20;
SELECT 'athlete_bio' AS table_name, COUNT(*) AS row_count FROM athlete_bio
UNION ALL SELECT 'athlete_event_results', COUNT(*) FROM athlete_event_results;


