import csv
import gzip
import argparse
import io
import zipfile
from datetime import datetime, timedelta


def parse_ts(s):
    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(s, fmt)
        except (TypeError, ValueError):
            pass
    return None


ap = argparse.ArgumentParser()
ap.add_argument("zip", help="monthly Citi Bike zip, e.g. 202401-citibike-tripdata.zip")
ap.add_argument("--from", dest="t_from", required=True)
ap.add_argument("--to", dest="t_to", required=True)
args = ap.parse_args()
t_from, t_to = parse_ts(args.t_from), parse_ts(args.t_to)
last_day = t_to - timedelta(microseconds=1)
out_path = f"data/citibike_{t_from:%Y-%m-%d}_to_{last_day:%Y-%m-%d}.csv.gz"

header, rows, total = None, [], 0
with zipfile.ZipFile(args.zip) as z:
    for name in sorted(n for n in z.namelist() if n.endswith(".csv") and "__MACOSX" not in n):
        with z.open(name) as f:
            reader = csv.reader(io.TextIOWrapper(f, encoding="utf-8", newline=""))
            header = next(reader)
            i_start, i_end = header.index("started_at"), header.index("ended_at")
            for row in reader:
                total += 1
                s, e = parse_ts(row[i_start]), parse_ts(row[i_end])
                if s and ((t_from <= s < t_to) or (e and t_from <= e < t_to)):
                    rows.append((s, row))

rows.sort(key=lambda r: r[0])
with gzip.open(out_path, "wt", encoding="utf-8", newline="") as out:
    writer = csv.writer(out)
    writer.writerow(header)
    writer.writerows(row for _, row in rows)

print(f"{len(rows)} / {total} trips -> {out_path}")
