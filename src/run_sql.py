"""
Run one SQL file (or every sql/q*.sql file) against data/zippto.duckdb and print the result.

    python src/run_sql.py sql/q01_delivered_orders.sql     # one query
    python src/run_sql.py                                  # all queries, in order
"""
import sys
from pathlib import Path

import duckdb
import pandas as pd

DB_PATH = Path("data/zippto.duckdb")
pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 30)


def run(path):
    con = duckdb.connect(str(DB_PATH), read_only=True)
    df = con.execute(Path(path).read_text()).df()
    con.close()
    print(f"\n=== {path} ===")
    print(df.to_string(index=False))
    return df


if __name__ == "__main__":
    files = sys.argv[1:] or sorted(str(p) for pat in ("q*.sql", "m*.sql") for p in Path("sql").glob(pat))
    for f in files:
        run(f)
