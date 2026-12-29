-- Late responses per bank per week. Used as an alert, not a headline.
SELECT
    week_start,
    bank,
    COUNT(*) AS complaints,
    COUNT(*) FILTER (WHERE NOT is_timely) AS late_responses,
    ROUND(100.0 * COUNT(*) FILTER (WHERE is_timely) / COUNT(*), 1) AS timely_rate
FROM complaints
WHERE week_start <= $report_week
GROUP BY week_start, bank
ORDER BY week_start, bank;
