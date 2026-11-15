CREATE TABLE olympic_dataset.athlete_event_results (
    edition VARCHAR(24),
    edition_id INT,
    country_noc CHAR(3),
    sport VARCHAR(25),
    event VARCHAR(150),
    result_id BIGINT,
    athlete VARCHAR(100),
    athlete_id BIGINT,
    pos VARCHAR(20),
    medal VARCHAR(10),
    isTeamSport BOOLEAN,
    loaded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

LOAD DATA INFILE '/var/lib/mysql-files/athlete_event_results.csv'
INTO TABLE olympic_dataset.athlete_event_results
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(@edition, @edition_id, @country_noc, @sport, @event, @result_id,
 @athlete, @athlete_id, @pos, @medal, @is_team_sport)
SET
    edition = @edition,
    edition_id = NULLIF(@edition_id, ''),
    country_noc = @country_noc,
    sport = @sport,
    event = @event,
    result_id = NULLIF(@result_id, ''),
    athlete = @athlete,
    athlete_id = NULLIF(@athlete_id, ''),
    pos = NULLIF(@pos, ''),
    medal = NULLIF(@medal, ''),
    isTeamSport = CASE LOWER(@is_team_sport)
        WHEN 'true' THEN TRUE
        WHEN '1' THEN TRUE
        ELSE FALSE
    END;
