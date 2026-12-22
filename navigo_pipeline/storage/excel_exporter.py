"""Multi-sheet Excel (.xlsx) exporter with automatic CSV fallback when openpyxl is absent."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd


class ExcelExporter:
    """Writes scraped datasets and change logs to structured Excel workbooks."""

    def __init__(self, output_dir: str | Path) -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _has_openpyxl() -> bool:
        try:
            import openpyxl  # noqa: F401
            return True
        except ImportError:
            return False

    def export_master_workbook(
        self,
        sheets: dict[str, list[dict[str, Any]]],
        filename: str = "navigo_master_data.xlsx",
    ) -> list[Path]:
        """Export all domain sheets into one master .xlsx workbook (or CSV files if openpyxl is missing)."""
        non_empty = {
            name[:31]: (pd.DataFrame(rows) if rows else pd.DataFrame([{"note": "No records scraped in this run"}]))
            for name, rows in sheets.items()
        }

        if self._has_openpyxl():
            target = self.output_dir / filename
            with pd.ExcelWriter(target, engine="openpyxl") as writer:
                for sheet_name, df in non_empty.items():
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
                    self._fit_column_widths(writer.sheets[sheet_name], df)
            return [target]

        # Graceful fallback so pipelines remain testable without openpyxl installed.
        written: list[Path] = []
        for sheet_name, df in non_empty.items():
            csv_path = self.output_dir / f"{sheet_name.lower()}.csv"
            df.to_csv(csv_path, index=False, encoding="utf-8-sig")
            written.append(csv_path)
        return written

    @staticmethod
    def _fit_column_widths(worksheet: Any, df: pd.DataFrame) -> None:
        """Adjust Excel column widths for readability, capped at 60 characters."""
        for idx, col in enumerate(df.columns, start=1):
            max_len = max([len(str(col))] + [len(str(val)) for val in df[col].head(100).tolist()])
            col_letter = worksheet.cell(row=1, column=idx).column_letter
            worksheet.column_dimensions[col_letter].width = min(max(max_len + 3, 14), 60)
