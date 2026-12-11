"""
Exporte les 4 tables résumées vers dashboard_data.xlsx (1 feuille = 1 Table Excel).
Les données sont mises en "Tableau Excel" pour que Power BI en ligne les détecte.

Usage :
    python export_dashboard_data.py dw_marts.duckdb                # local
    python export_dashboard_data.py "md:ta_base"                   # MotherDuck (variable MOTHERDUCK_TOKEN)
    python export_dashboard_data.py dw_marts.duckdb sortie.xlsx

Installation : pip install duckdb pandas openpyxl
"""
import re
import sys
from pathlib import Path

import duckdb
import pandas as pd
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

SHEETS = ["offres_agg", "skills_agg", "companies_agg", "dim_role"]


def load_queries(sql_path: Path) -> list:
    """Découpe queries.sql : 1 requête par bloc, dans l'ordre des feuilles."""
    text = re.sub(r"--[^\n]*", "", sql_path.read_text(encoding="utf-8"))
    queries = [q.strip() for q in text.split(";") if q.strip()]
    if len(queries) != len(SHEETS):
        raise ValueError(f"{len(SHEETS)} requêtes attendues, {len(queries)} trouvées")
    return queries


def as_excel_table(ws, name: str, n_rows: int, n_cols: int) -> None:
    """Transforme la plage de la feuille en Tableau Excel nommé + largeur de colonnes."""
    ref = f"A1:{get_column_letter(n_cols)}{max(n_rows + 1, 2)}"
    tab = Table(displayName=name, ref=ref)
    tab.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
    ws.add_table(tab)
    for i in range(1, n_cols + 1):
        ws.column_dimensions[get_column_letter(i)].width = 18


def main():
    db = sys.argv[1] if len(sys.argv) > 1 else "md:"
    out = sys.argv[2] if len(sys.argv) > 2 else "dashboard_data.xlsx"
    queries = load_queries(Path(__file__).with_name("queries.sql"))

    con = duckdb.connect(db)
    with pd.ExcelWriter(out, engine="openpyxl", date_format="yyyy-mm-dd", datetime_format="yyyy-mm-dd") as writer:
        for name, query in zip(SHEETS, queries):
            df = con.sql(query).df()
            if "mois" in df.columns:
                df["mois"] = pd.to_datetime(df["mois"]).dt.date
            df.to_excel(writer, sheet_name=name, index=False)
            as_excel_table(writer.sheets[name], name, len(df), len(df.columns))
            print(f"{name:15s} {len(df):>8,} lignes")
    print(f"\nFichier écrit : {out}")


if __name__ == "__main__":
    main()