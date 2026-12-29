-- Share of final responses that ended in monetary or non-monetary relief.
-- "In progress" complaints have a blank got_relief, so COUNT skips them.
SELECT
    week_start,
    bank,
    COUNT(got_relief) AS final_responses,
    COUNT(*) FILTER (WHERE got_relief) AS with_relief,
    ROUND(100.0 * COUNT(*) FILTER (WHERE got_relief) / NULLIF(COUNT(got_relief), 0), 1)
        AS relief_rate
FROM complaints
WHERE week_start <= $relief_week
GROUP BY week_start, bank
ORDER BY week_start, bank;
