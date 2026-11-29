-- Latest full snapshot for the final database screenshot.
SELECT sport, medal, sex, country_noc, avg_height, avg_weight,
       event_count, timestamp, batch_id
FROM olympic_dataset.athlete_avg_stats
WHERE batch_id = (SELECT MAX(batch_id) FROM olympic_dataset.athlete_avg_stats)
ORDER BY sport, medal, sex, country_noc;

-- Compare snapshot sizes and number of joined competition appearances.
SELECT batch_id, COUNT(*) AS groups_count, SUM(event_count) AS joined_events,
       MAX(timestamp) AS calculated_at
FROM olympic_dataset.athlete_avg_stats
GROUP BY batch_id
ORDER BY batch_id;
