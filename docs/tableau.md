# Tableau Public build guide

Connect each CSV as its own data source (no joins needed).

| Page | Source | Build |
|---|---|---|
| Executive overview | `results/kpi/kpi_active_users.csv` | Lines: DAU, WAU, MAU and stickiness by `day` |
| | `results/kpi/kpi_revenue_per_user.csv` | Line: `revenue_per_user` by `week`, coloured by `is_clean` |
| | `results/kpi/kpi_funnel_weekly.csv` | Line: `session_conversion_open` by `week`, coloured by `is_clean` |
| | `results/kpi/kpi_retention.csv` | Table: cohort by `d7_retention`, `d28_retention` |
| Funnel drill-down | `dashboard/funnel_drilldown.csv` | Bars: SUM(`sessions`) by `step`, sorted by `step_no` |
| | | Filters: `device_category`, `country`, `first_touch_medium`, `visitor_type`, `session_date` |
| | | Step rate: `SUM([sessions]) / LOOKUP(SUM([sessions]), -1)` |
| | `results/friction_segments.csv` | Dots with CI bars: `rate`, `ci_low`, `ci_high` by `segment`, filtered by `dimension` and `step` |
| Experiment readout | `dashboard/experiment_readout.csv` | Dots with CI bars: `diff`, `ci_low`, `ci_high` by `metric`; reference line at 0 |
| | | Show `n_a`, `n_b`, `srm_p`, `p_value` and the label **"Simulated experiment"** |

Grey out weeks where `is_clean` is False and note why: `add_to_cart` is under-tracked before late November and revenue collapses from 26 January.

Then publish to Tableau Public, save screenshots in `docs/img/`, and put the link and images in the README.
