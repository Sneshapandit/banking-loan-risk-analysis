# Banking Loan Risk Analysis

Analysis of a 160-loan portfolio across four branches (Delhi, Jaipur, Mumbai, Pune) and four loan types (Business, Education, Personal, Vehicle), as on 30 November 2026.

**Live dashboard:** https://banking-loan-risk.streamlit.app

**Question:** the bank has an additional ₹2 crore to lend. Which branches and loan types should get it, where should lending rules be tightened, and where should recovery come first?

![Executive summary](images/executive_summary.png)

## Portfolio at a glance

| Measure | Value |
|---|---|
| Total disbursed | ₹4.56 crore |
| Outstanding principal | ₹3.63 crore |
| Interest collected | ₹13.65 lakh |
| Overdue amount | ₹17.74 lakh |
| Collection rate | 85.7% |
| Default rate | 11.3% |
| PAR 30 | 20.3% |

- **Collection rate:** principal and interest collected as a share of the amount due
- **Default rate:** share of loans more than 60 days overdue
- **PAR 30:** share of outstanding principal on loans more than 30 days overdue

## Findings

- Jaipur is the healthiest branch, with 98.6% of dues collected and PAR 30 of 1.5%.
- Mumbai has the largest overdue amount (₹7.32 lakh) and the lowest collection rate (76.8%).
- Pune has the highest branch PAR 30 (33.5%), although Pune Personal earns the highest net contribution.
- 16 loans are 31 to 60 days late and are close to the default limit.

## Recommendation

| Use of the ₹2 crore | Amount |
|---|---|
| Jaipur Business | ₹50 lakh |
| Jaipur Education | ₹50 lakh |
| Jaipur Vehicle | ₹10 lakh |
| Jaipur Personal (pilot) | ₹10 lakh |
| Held back | ₹80 lakh |

The held-back amount is released only if Jaipur stays at 95% collection or higher and PAR 30 of 5% or lower.

![Action plan](images/action_plan.png)

**Limitation:** each branch and loan type combination has only 6 to 17 loans, so a single loan can move a rate noticeably.

## Files

| File | Contents |
|---|---|
| `DA_Exit_Banking_Loan_Risk.xlsx` | Raw data |
| `cleaning.ipynb` | Data cleaning and the final loan dataset |
| `cleaned_*.csv`, `final_loan_dataset.csv` | Cleaned data |
| `loan_analysis.sql`, `sql_analysis.ipynb` | SQL queries and their results |
| `app.py` | Web dashboard: `pip install -r requirements.txt`, then `streamlit run app.py` |
| `dashboard/Banking_Loan_Risk_Dashboard.pbix` | Five-page Power BI dashboard |
| `dashboard/Banking_Loan_Risk_Dashboard_Single_Page.pbix` | Single-page Power BI dashboard |

![Risk and recovery](images/risk_and_recovery.png)

## How to run

1. Install the Python packages: `pip install pandas openpyxl jupyter`
2. Run `cleaning.ipynb`, then `sql_analysis.ipynb`, from the main folder.
3. Open either dashboard in Power BI Desktop. To refresh the data, go to **Transform data > Data source settings** and point the sources to your copies of `final_loan_dataset.csv` and `cleaned_repayments.csv`.

In Power BI Desktop, use Ctrl + click on the dashboard's page menu.

## Tools

Python (pandas), SQL (SQLite), Power BI, Streamlit
