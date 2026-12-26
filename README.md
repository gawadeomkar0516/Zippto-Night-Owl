# Zippto Night Owl - are late-night orders making or losing money?

India AI Open Round 2 (Data Analyst, Gen AI - Build).

## Run it
​```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python src/profile_raw.py     # see the data problems (read-only)
python src/clean.py           # raw -> data/clean + data/clean/dq_log.json
python src/checks.py          # verify the cleaned data
​```

## Layout
| Path | What |
|---|---|
| `data/raw/` | Original files, never edited |
| `src/profile_raw.py` | Evidence of each data problem (M1) |
| `src/clean.py` | Cleaning pipeline (M1) |
| `src/checks.py` | Assertions that verify the cleaned data |
| `sql/` | One SQL file per question / analysis (M2, M3) |
| `dashboard/` | Streamlit app (M5) |
| `report/` | Report, CFO memo, AI-judgment note (M6, M7) |
| `docs/data_quality_log.md` | M1 write-up |

## Progress
- [x] Day 1: setup, profiling, cleaning, checks (M1)
- [x] Day 2: the 12 questions and unit economics (M3, M2)
- [x] Day 3: experiment readout (M4)
- [X] Day 4: dashboard (M5)
- [X] Day 5: report, CFO memo, AI judgment (M6, M7)
- [X] Day 6: submit
