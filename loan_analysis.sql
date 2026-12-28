SELECT COUNT(*) AS total_loans,
       SUM(principal) AS total_disbursed,
       ROUND(SUM(principal_recovered), 2) AS principal_recovered,
       ROUND(SUM(interest_collected), 2) AS interest_collected,
       ROUND(SUM(principal - principal_recovered), 2) AS outstanding_principal,
       ROUND(SUM(overdue_amount), 2) AS overdue_amount
FROM final_loan_dataset;

CREATE VIEW branch_loan_performance AS
SELECT branch,
       loan_type,
       COUNT(*) AS total_loans,
       SUM(principal) AS total_disbursed,
       ROUND(SUM(principal_recovered), 2) AS principal_recovered,
       ROUND(SUM(interest_collected), 2) AS interest_collected,
       ROUND(SUM(principal - principal_recovered), 2) AS outstanding_principal,
       ROUND(SUM(overdue_amount), 2) AS overdue_amount,
       ROUND(100.0 * SUM(principal_recovered + interest_collected) / SUM(principal_due + interest_due), 2) AS collection_rate,
       ROUND(100.0 * SUM(CASE WHEN max_days_overdue > 60 THEN 1 ELSE 0 END) / COUNT(*), 2) AS default_rate,
       ROUND(100.0 * SUM(CASE WHEN max_days_overdue > 30 THEN principal - principal_recovered ELSE 0 END)
             / SUM(principal - principal_recovered), 2) AS par_30,
       ROUND(SUM(interest_collected - operating_cost - funding_cost), 2) AS net_contribution,
       ROUND(100.0 * SUM(interest_collected - operating_cost - funding_cost) / SUM(principal), 2) AS contribution_margin
FROM final_loan_dataset
GROUP BY branch, loan_type;

SELECT * FROM branch_loan_performance ORDER BY branch, loan_type;

CREATE VIEW performance_score AS
SELECT p.*,
       ROUND(50 * return_rank + 50 * (collection_rank + default_rank + par_rank) / 3.0, 1) AS score
FROM (
    SELECT b.*,
           PERCENT_RANK() OVER (ORDER BY contribution_margin) AS return_rank,
           PERCENT_RANK() OVER (ORDER BY collection_rate) AS collection_rank,
           PERCENT_RANK() OVER (ORDER BY default_rate DESC) AS default_rank,
           PERCENT_RANK() OVER (ORDER BY par_30 DESC) AS par_rank
    FROM branch_loan_performance b
) p;

SELECT loan_type,
       branch,
       score,
       contribution_margin,
       collection_rate,
       default_rate,
       par_30,
       RANK() OVER (PARTITION BY loan_type ORDER BY score DESC) AS branch_rank
FROM performance_score
ORDER BY loan_type, branch_rank;

SELECT branch, loan_type, score, net_contribution, collection_rate, default_rate, par_30
FROM (
    SELECT s.*, ROW_NUMBER() OVER (ORDER BY score DESC, contribution_margin DESC) AS rn
    FROM performance_score s
) t
WHERE rn <= 3
ORDER BY rn;

SELECT branch, loan_type, score, net_contribution, collection_rate, default_rate, par_30
FROM (
    SELECT s.*, ROW_NUMBER() OVER (ORDER BY score, contribution_margin) AS rn
    FROM performance_score s
) t
WHERE rn <= 3
ORDER BY rn;

WITH branch_totals AS (
    SELECT branch,
           ROUND(SUM(interest_collected), 2) AS interest_collected,
           ROUND(100.0 * SUM(principal_recovered + interest_collected) / SUM(principal_due + interest_due), 2) AS collection_rate
    FROM final_loan_dataset
    GROUP BY branch
)
SELECT *
FROM branch_totals
WHERE interest_collected > (SELECT AVG(interest_collected) FROM branch_totals)
  AND collection_rate < (SELECT AVG(collection_rate) FROM branch_totals);

SELECT SUBSTR(due_date, 1, 7) AS due_month,
       ROUND(SUM(total_due), 2) AS scheduled,
       ROUND(SUM(total_paid), 2) AS collected
FROM cleaned_repayments
GROUP BY SUBSTR(due_date, 1, 7)
ORDER BY due_month;

WITH company AS (
    SELECT 100.0 * SUM(principal_recovered + interest_collected) / SUM(principal_due + interest_due) AS collection_rate,
           100.0 * SUM(CASE WHEN max_days_overdue > 30 THEN principal - principal_recovered ELSE 0 END)
                 / SUM(principal - principal_recovered) AS par_30
    FROM final_loan_dataset
)
SELECT s.branch,
       s.loan_type,
       s.net_contribution,
       s.collection_rate,
       s.default_rate,
       s.par_30,
       CASE WHEN s.collection_rate >= c.collection_rate AND s.par_30 <= c.par_30 THEN 'Fund'
            WHEN s.collection_rate < c.collection_rate AND s.par_30 > c.par_30 THEN 'Recover'
            ELSE 'Tighten'
       END AS action
FROM performance_score s
CROSS JOIN company c
ORDER BY action, s.score DESC;
