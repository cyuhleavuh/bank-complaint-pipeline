-- Which products and issues moved in the report week, for every bank.
-- The changes for one bank add up to its total change in 01_weekly_volume.
WITH counts AS (
    SELECT
        bank,
        product_label,
        issue,
        COUNT(*) FILTER (WHERE week_start = $report_week) AS this_week,
        COUNT(*) FILTER (WHERE week_start < $report_week) / 8.0 AS normal
    FROM complaints
    WHERE week_start BETWEEN $report_week - INTERVAL 56 DAY AND $report_week
    GROUP BY bank, product_label, issue
)
SELECT
    bank,
    product_label,
    issue,
    this_week,
    normal,
    this_week - normal AS change
FROM counts
ORDER BY bank, change DESC, product_label, issue;
