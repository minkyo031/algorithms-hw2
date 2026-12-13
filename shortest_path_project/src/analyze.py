from pathlib import Path
import csv
from benchmark import summarize

ROOT = Path(__file__).resolve().parents[1]
rows = []
for p in sorted((ROOT / 'results').glob('raw_measurements_*.csv')):
    with p.open(encoding='utf-8-sig', newline='') as f:
        rows.extend(csv.DictReader(f))
if not rows:
    raise SystemExit("No raw measurement CSV files found.")
out = ROOT / 'results' / 'raw_measurements.csv'
with out.open('w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
summarize(rows)
print(f"Combined {len(rows)} measurements into {out}")
