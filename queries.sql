-- name: q01_filter
SELECT subscriber_id, city, monthly_charges_inr, churned
FROM subscribers
WHERE city = 'Hyderabad' AND monthly_charges_inr >= 600 AND churned = 0
ORDER BY monthly_charges_inr DESC, subscriber_id;

-- name: q02_plan_summary
SELECT p.plan_name, p.line, COUNT(*) AS subscribers, ROUND(AVG(s.monthly_charges_inr), 2) AS avg_charges_inr
FROM subscribers s
JOIN plans p ON s.plan_id = p.plan_id
GROUP BY p.plan_id, p.plan_name, p.line
ORDER BY subscribers DESC, p.plan_id;

-- name: q03_plan_leftjoin
SELECT p.plan_id, p.plan_name, COUNT(s.subscriber_id) AS active_subscribers
FROM plans p
LEFT JOIN subscribers s ON p.plan_id = s.plan_id AND s.churned = 0
GROUP BY p.plan_id, p.plan_name
ORDER BY p.plan_id;

-- name: q04_idle_agents
SELECT a.agent_id, a.agent_name, a.city, a.hours_before, a.hours_after
FROM agents a
WHERE a.hours_after < 20
ORDER BY a.hours_after ASC, a.agent_id;

-- name: q05_set_operations
SELECT subscriber_id, city, 'mobile_high_usage' AS segment
FROM subscribers s
JOIN plans p ON s.plan_id = p.plan_id
WHERE p.line = 'mobile' AND s.subscriber_id IN (
    SELECT subscriber_id FROM monthly_usage WHERE month = '2026-10' AND data_gb >= 50
)
UNION
SELECT subscriber_id, city, 'broadband_long_tenure' AS segment
FROM subscribers s
JOIN plans p ON s.plan_id = p.plan_id
WHERE p.line = 'broadband' AND s.tenure_months >= 24;

-- name: q06_slow_billing_subscribers
SELECT s.subscriber_id, s.city, AVG(t.resolution_hours) AS avg_resolution_hours
FROM subscribers s
JOIN tickets t ON s.subscriber_id = t.subscriber_id
WHERE t.category = 'billing' AND t.resolution_hours IS NOT NULL
GROUP BY s.subscriber_id, s.city
HAVING AVG(t.resolution_hours) > 30
ORDER BY avg_resolution_hours DESC, s.subscriber_id;

-- name: q07_top_per_city
SELECT city, subscriber_id, monthly_charges_inr
FROM (
    SELECT city, subscriber_id, monthly_charges_inr,
           ROW_NUMBER() OVER (PARTITION BY city ORDER BY monthly_charges_inr DESC, subscriber_id) AS rn
    FROM subscribers
)
WHERE rn <= 3
ORDER BY city, rn;

-- name: q08_usage_trend
SELECT month, ROUND(AVG(data_gb), 2) AS avg_gb, COUNT(*) AS subscribers
FROM monthly_usage
WHERE month BETWEEN '2026-05' AND '2026-10'
GROUP BY month
ORDER BY month;

-- name: q09_features
SELECT
    s.subscriber_id,
    p.line,
    s.contract,
    s.tenure_months,
    s.monthly_charges_inr,
    s.support_calls_30d,
    s.autopay,
    COALESCE(tf.tickets_90d, 0) AS tickets_90d,
    tf.avg_resolution_hours,
    COALESCE(tf.high_priority_tickets, 0) AS high_priority_tickets,
    CASE
        WHEN u0.data_gb IS NULL OR u0.data_gb = 0 THEN NULL
        ELSE ROUND((u1.data_gb - u0.data_gb) * 100.0 / u0.data_gb, 4)
    END AS usage_change_pct,
    ROUND((COALESCE(u0.data_gb, 0) + COALESCE(u1.data_gb, 0) + COALESCE(u2.data_gb, 0)) / 3.0, 4) AS usage_3m_avg_gb,
    s.cancellation_reason,
    s.retention_offer_declined,
    s.churned
FROM subscribers s
JOIN plans p ON s.plan_id = p.plan_id
LEFT JOIN (
    SELECT subscriber_id,
           COUNT(*) AS tickets_90d,
           AVG(resolution_hours) AS avg_resolution_hours,
           SUM(CASE WHEN priority = 'High' THEN 1 ELSE 0 END) AS high_priority_tickets
    FROM tickets
    GROUP BY subscriber_id
) tf ON s.subscriber_id = tf.subscriber_id
LEFT JOIN monthly_usage u0 ON s.subscriber_id = u0.subscriber_id AND u0.month = '2026-07'
LEFT JOIN monthly_usage u1 ON s.subscriber_id = u1.subscriber_id AND u1.month = '2026-08'
LEFT JOIN monthly_usage u2 ON s.subscriber_id = u2.subscriber_id AND u2.month = '2026-09'
ORDER BY s.subscriber_id;