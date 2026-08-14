"""
Deterministic Data Processor for ICSR (Individual Case Safety Report) Data.
Processes safety data without LLM intervention to guarantee 100% numerical accuracy.
"""

from pathlib import Path
from typing import Dict, Any, List, Optional
import pandas as pd
import numpy as np


class ICSRDataProcessor:
    """Handles parsing, deduplication, and deterministic statistical aggregations on ICSR dataset."""

    def __init__(self, file_path: str):
        self.file_path = Path(file_path)
        self.raw_df: pd.DataFrame = pd.DataFrame()
        self.unique_cases_df: pd.DataFrame = pd.DataFrame()
        self._load_and_preprocess()

    def _load_and_preprocess(self) -> None:
        """Loads dataset and performs initial deduplication and column normalizations."""
        if not self.file_path.exists():
            raise FileNotFoundError(f"Dataset file not found at {self.file_path}")

        if self.file_path.suffix.lower() in [".xlsx", ".xls"]:
            self.raw_df = pd.read_excel(self.file_path)
        elif self.file_path.suffix.lower() == ".csv":
            self.raw_df = pd.read_csv(self.file_path)
        else:
            raise ValueError(f"Unsupported file format: {self.file_path.suffix}")

        # Standardize safetyreportid
        if "safetyreportid" not in self.raw_df.columns:
            raise KeyError("Dataset must contain 'safetyreportid' column")

        # Create unique cases dataframe (deduplicated by safetyreportid)
        self.unique_cases_df = self.raw_df.drop_duplicates(subset=["safetyreportid"]).copy()

        # Parse date fields
        self.unique_cases_df["receivedate_str"] = self.unique_cases_df["receivedate"].astype(str)
        self.unique_cases_df["receivedate_dt"] = pd.to_datetime(
            self.unique_cases_df["receivedate_str"], format="%Y%m%d", errors="coerce"
        )
        self.unique_cases_df["year_month"] = self.unique_cases_df["receivedate_dt"].dt.to_period("M").astype(str)

        # Map age groups
        self.unique_cases_df["derived_age_group"] = self.unique_cases_df["patient_patientonsetage"].apply(
            self._categorize_age
        )

    @staticmethod
    def _categorize_age(age: Any) -> str:
        """Categorize patient onset age into standard age buckets."""
        if pd.isna(age) or str(age).strip() == "":
            return "Unknown"
        try:
            val = float(age)
            if val < 18:
                return "Pediatric (<18)"
            elif val < 65:
                return "Adult (18-64)"
            elif val < 75:
                return "Elderly (65-74)"
            else:
                return "Elderly (75+)"
        except (ValueError, TypeError):
            return "Unknown"

    def get_reporting_period(self) -> Dict[str, str]:
        """Returns reporting period start and end dates derived deterministically from dataset."""
        valid_dates = self.unique_cases_df["receivedate_dt"].dropna().sort_values()
        if valid_dates.empty:
            return {"start_date": "N/A", "end_date": "N/A", "duration": "Unknown"}

        min_date = valid_dates.min().strftime("%Y-%m-%d")
        max_date = valid_dates.max().strftime("%Y-%m-%d")
        return {
            "start_date": min_date,
            "end_date": max_date,
            "duration": "1 Year Reporting Interval"
        }

    def get_case_volume_and_seriousness(self) -> Dict[str, Any]:
        """Computes case volume, serious vs non-serious counts, and seriousness criteria breakdown."""
        total_rows = len(self.raw_df)
        total_cases = len(self.unique_cases_df)

        serious_series = self.unique_cases_df["serious"].astype(str).str.lower()
        serious_cnt = int((serious_series == "serious").sum())
        non_serious_cnt = int((serious_series == "not serious").sum())

        # Seriousness criteria flags
        criteria_cols = [
            ("seriousnessdeath", "Death"),
            ("seriousnesslifethreatening", "Life-threatening"),
            ("seriousnesshospitalization", "Hospitalization / Prolonged Hospitalization"),
            ("seriousnessdisabling", "Disability / Incapacity"),
            ("seriousnesscongenitalanomali", "Congenital Anomaly"),
            ("seriousnessother", "Other Medically Important Condition")
        ]

        criteria_counts = {}
        for col, label in criteria_cols:
            if col in self.unique_cases_df.columns:
                cnt = int((self.unique_cases_df[col].astype(str).str.lower() == "yes").sum())
                pct = round((cnt / total_cases) * 100, 1) if total_cases > 0 else 0.0
                criteria_counts[label] = {"count": cnt, "percentage": pct}

        return {
            "total_rows_in_dataset": total_rows,
            "total_unique_cases": total_cases,
            "serious_cases": serious_cnt,
            "serious_percentage": round((serious_cnt / total_cases) * 100, 1) if total_cases > 0 else 0.0,
            "non_serious_cases": non_serious_cnt,
            "non_serious_percentage": round((non_serious_cnt / total_cases) * 100, 1) if total_cases > 0 else 0.0,
            "seriousness_criteria_breakdown": criteria_counts
        }

    def get_alert_15_day_summary(self) -> Dict[str, Any]:
        """Computes 15-day Alert (expedited) cases analysis."""
        exp_series = self.unique_cases_df["fulfillexpeditecriteria"].astype(str).str.lower()
        alert_df = self.unique_cases_df[exp_series == "yes"]
        total_alerts = len(alert_df)

        fatal_cnt = int((alert_df["seriousnessdeath"].astype(str).str.lower() == "yes").sum())
        non_fatal_cnt = total_alerts - fatal_cnt

        return {
            "total_15_day_alerts": total_alerts,
            "fatal_alerts": fatal_cnt,
            "non_fatal_alerts": non_fatal_cnt,
            "percentage_of_total_cases": round((total_alerts / len(self.unique_cases_df)) * 100, 1)
        }

    def get_demographics(self) -> Dict[str, Any]:
        """Computes age, sex, and country distributions across unique cases."""
        total_cases = len(self.unique_cases_df)

        # Age group
        age_counts = self.unique_cases_df["derived_age_group"].value_counts().to_dict()
        age_data = {
            group: {
                "count": int(count),
                "percentage": round((count / total_cases) * 100, 1)
            }
            for group, count in age_counts.items()
        }

        # Sex
        sex_mapped = self.unique_cases_df["patient_patientsex"].fillna("Unknown").astype(str).str.lower()
        sex_counts = sex_mapped.value_counts().to_dict()
        sex_data = {
            s.capitalize(): {
                "count": int(c),
                "percentage": round((c / total_cases) * 100, 1)
            }
            for s, c in sex_counts.items()
        }

        # Country
        country_series = self.unique_cases_df["occurcountry"].fillna("Unspecified").astype(str).str.title()
        country_counts = country_series.value_counts().to_dict()
        country_data = {
            c: {
                "count": int(cnt),
                "percentage": round((cnt / total_cases) * 100, 1)
            }
            for c, cnt in country_counts.items()
        }

        return {
            "age_groups": age_data,
            "sex_distribution": sex_data,
            "country_distribution": country_data
        }

    def get_adverse_reactions_summary(self, top_n: int = 20) -> Dict[str, Any]:
        """Extracts MedDRA Preferred Terms (PT) reaction counts across rows/cases."""
        # Split PTs which can be comma-separated
        pt_list = []
        for val in self.raw_df["patient_reaction_reactionmeddrapt"].dropna():
            for pt in str(val).split(","):
                cleaned = pt.strip()
                if cleaned:
                    pt_list.append(cleaned)

        pt_series = pd.Series(pt_list)
        total_reaction_occurrences = len(pt_series)
        unique_pts = pt_series.nunique()

        top_pts = pt_series.value_counts().head(top_n).to_dict()
        top_pts_formatted = [
            {"preferred_term": pt, "occurrences": int(cnt)}
            for pt, cnt in top_pts.items()
        ]

        # Top reactions in serious cases
        serious_rows = self.raw_df[self.raw_df["serious"].astype(str).str.lower() == "serious"]
        serious_pt_list = []
        for val in serious_rows["patient_reaction_reactionmeddrapt"].dropna():
            for pt in str(val).split(","):
                cleaned = pt.strip()
                if cleaned:
                    serious_pt_list.append(cleaned)

        top_serious_pts = pd.Series(serious_pt_list).value_counts().head(top_n).to_dict()
        top_serious_pts_formatted = [
            {"preferred_term": pt, "occurrences": int(cnt)}
            for pt, cnt in top_serious_pts.items()
        ]

        return {
            "total_reported_reactions": total_reaction_occurrences,
            "unique_preferred_terms_count": unique_pts,
            "top_preferred_terms": top_pts_formatted,
            "top_serious_preferred_terms": top_serious_pts_formatted
        }

    def get_outcomes_summary(self) -> Dict[str, Any]:
        """Computes breakdown of reported reaction outcomes."""
        outcomes_list = []
        for val in self.raw_df["patient_reaction_reactionoutcome"].dropna():
            for out in str(val).split(","):
                cleaned = out.strip().lower()
                if cleaned:
                    outcomes_list.append(cleaned)

        outcomes_series = pd.Series(outcomes_list)
        total_outcomes = len(outcomes_series)
        counts = outcomes_series.value_counts().to_dict()

        formatted = {
            outcome.replace("/", " / ").capitalize(): {
                "count": int(cnt),
                "percentage": round((cnt / total_outcomes) * 100, 1)
            }
            for outcome, cnt in counts.items()
        }

        return {
            "total_outcomes_recorded": total_outcomes,
            "outcomes_breakdown": formatted
        }

    def get_temporal_trends(self) -> Dict[str, Any]:
        """Computes monthly case counts and identifies key peak months."""
        monthly_counts = self.unique_cases_df["year_month"].value_counts().sort_index().to_dict()
        monthly_list = [{"month": m, "case_count": int(c)} for m, c in monthly_counts.items() if m != "NaT"]

        # Identify peak and lowest months
        if monthly_list:
            sorted_months = sorted(monthly_list, key=lambda x: x["case_count"], reverse=True)
            peak_month = sorted_months[0]
            lowest_month = sorted_months[-1]
        else:
            peak_month, lowest_month = {}, {}

        return {
            "monthly_case_counts": monthly_list,
            "peak_month": peak_month,
            "lowest_month": lowest_month
        }

    def get_history_of_actions(self) -> Dict[str, Any]:
        """Returns explicit status regarding history of regulatory actions (none supplied)."""
        return {
            "actions_supplied": False,
            "statement": "No safety-related regulatory actions (such as labeling updates, clinical holds, or safety-related study initiations) were provided in the dataset for this reporting interval."
        }

    def get_sample_case_index(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Returns a structured listing of sample cases for tracing individual reports."""
        samples = []
        for _, row in self.unique_cases_df.head(limit).iterrows():
            samples.append({
                "case_id": str(row["safetyreportid"]),
                "received_date": str(row.get("receivedate", "N/A")),
                "country": str(row.get("occurcountry", "Unspecified")).title(),
                "age": str(row.get("patient_patientonsetage", "N/A")),
                "sex": str(row.get("patient_patientsex", "N/A")).capitalize(),
                "reaction": str(row.get("patient_reaction_reactionmeddrapt", "N/A")),
                "seriousness": str(row.get("serious", "N/A")).capitalize(),
                "outcome": str(row.get("patient_reaction_reactionoutcome", "N/A"))
            })
        return samples

    def build_full_analytics_summary(self) -> Dict[str, Any]:
        """Consolidates all deterministic analyses into a comprehensive master dictionary."""
        return {
            "product_name": "Bisoprolol",
            "application_number": "B-1",
            "reporting_period": self.get_reporting_period(),
            "case_volume_and_seriousness": self.get_case_volume_and_seriousness(),
            "alert_15_day_summary": self.get_alert_15_day_summary(),
            "demographics": self.get_demographics(),
            "adverse_reactions": self.get_adverse_reactions_summary(),
            "outcomes": self.get_outcomes_summary(),
            "temporal_trends": self.get_temporal_trends(),
            "history_of_actions": self.get_history_of_actions(),
            "case_index_sample": self.get_sample_case_index(15)
        }
