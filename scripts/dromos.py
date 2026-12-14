# Turns dromos.kitchen's open leaderboard into the small dromos.json the page reads.
# Usage: python3 -I dromos.py <leaderboard.json> <top-allocators repo dir> <old dromos.json> <out dromos.json>
# If the leaderboard is missing or its format changed, the old file is kept as is.
import json, sys, subprocess, re

board_f, repo, old_f, out_f = sys.argv[1:5]
old = json.load(open(old_f))
AUTOPILOT = old.get("autopilot") or ["20366", "20365"]

def keep_old(why):
    print("dromos: keeping previous file:", why)
    json.dump(old, open(out_f, "w"), ensure_ascii=False)
    sys.exit(0)

try:
    b = json.load(open(board_f))
    pos = b["positions"]
    as_of = str(b["asOf"])
except Exception as e:
    keep_old(e)

def win(p, *keys):
    for k in keys:
        v = (p.get("p") or {}).get(k)
        if isinstance(v, list) and len(v) == 4:
            return [v[0], round(float(v[1]), 2), round(float(v[2]), 4), int(v[3])]
    return None

# position ids that were ever in the top-10 snapshots: the page looks these up
ids = set(AUTOPILOT)
F = "docs/data/top-allocators.json"
try:
    for h in subprocess.check_output(["git", "-C", repo, "log", "--format=%H", "--", F]).decode().split():
        for p in json.loads(subprocess.check_output(["git", "-C", repo, "show", f"{h}:{F}"]))["positions"]:
            ids.add(str(p["id"]))
except Exception as e:
    print("dromos: could not read top-10 history:", e)

rows = []
for p in pos:
    if not isinstance(p, dict) or not re.fullmatch(r"\d+", str(p.get("id", ""))):
        continue
    w7, w30, wall = win(p, "7d"), win(p, "30d"), win(p, "all", "allTime", "total")
    if not (w7 and w30 and wall):
        continue
    pid = str(p["id"])
    size = float(p.get("size") or 0)
    big = size >= 1e6
    top30 = w30[0] is not None and w30[0] <= 15
    if pid in ids or big or top30:
        rows.append([pid, str(p.get("owner", "")).lower(), p.get("contract"), round(size), w7, w30, wall])

if not any(r[0] in AUTOPILOT for r in rows) or len(rows) < 10:
    keep_old(f"only {len(rows)} rows, Autopilot missing?")

out = {"asOf": as_of, "rows": rows, "autopilot": AUTOPILOT, "forecastHit": old.get("forecastHit", {"ratio": 0.55})}
json.dump(out, open(out_f, "w"), ensure_ascii=False)
print("dromos:", len(rows), "rows, as of", as_of)
