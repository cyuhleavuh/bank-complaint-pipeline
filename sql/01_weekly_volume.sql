-- Complaints per bank per week, compared with the bank's own previous 8 weeks.
-- The average is left blank until a full 8 weeks of history is available.
WITH weekly AS (
    SELECT week_start, bank, COUNT(*) AS complaints
    FROM complaints
    WHERE week_start <= $report_week
    GROUP BY week_start, bank
),
with_average AS (
    SELECT
        *,
        AVG(complaints) OVER prior_weeks AS avg_8wk,
        COUNT(*) OVER prior_weeks AS weeks_in_avg
    FROM weekly
    WINDOW prior_weeks AS (
        PARTITION BY bank
        ORDER BY week_start
        ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING
    )
),
with_change AS (
    SELECT
        week_start,
        bank,
        complaints,
        CASE WHEN weeks_in_avg = 8 THEN avg_8wk END AS normal
    FROM with_average
)
SELECT
    week_start,
    bank,
    complaints,
    ROUND(normal, 1) AS normal,
    ROUND((complaints - normal) / normal * 100, 1) AS pct_vs_normal,
    COALESCE(ABS((complaints - normal) / normal * 100) > $warning_pct, FALSE) AS is_warning
FROM with_change
ORDER BY week_start, bank;
