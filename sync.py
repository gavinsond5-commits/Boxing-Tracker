#!/usr/bin/env python3
"""Copy the tracker's fighters into this site.

usage: python3 -I sync.py <export_dir> <assets_dir>
  export_dir  one <id>.json per fighter (ArtifactData "list" with out_dir)
  assets_dir  downloaded photos, named <photo id>.<ext>
Prints the photo ids still to download and stops (exit 2) if any are missing.
"""
import datetime, glob, json, os, re, sys
from PIL import Image

FIELDS = ("name", "division", "record", "date", "opp", "group", "rank", "country", "odds", "last5", "belt", "tape", "oppTape", "wba", "regional")
export, assets = sys.argv[1], sys.argv[2]
root = os.path.dirname(os.path.abspath(__file__))
os.chdir(root)

rows = {}
for path in sorted(glob.glob(os.path.join(export, "**", "*.json"), recursive=True)):
    d = json.load(open(path, encoding="utf-8"))
    d = d.get("data", d)
    if not d.get("name"):
        continue
    row = {k: str(d.get(k, ""))[:600 if k == "last5" else 160] for k in FIELDS}
    pid = d.get("photo", "")
    if re.fullmatch(r"[0-9a-f]{32}", pid or ""):
        row["photo"] = f"photos/{pid}.webp"
    rows[os.path.basename(path)[:-5]] = row

old = json.load(open("fighters.json", encoding="utf-8")) if os.path.exists("fighters.json") else {}
if not rows or len(rows) < len(old) * 0.6:
    sys.exit(f"Refusing to sync: {len(rows)} fighters exported, {len(old)} on the site.")

os.makedirs("photos", exist_ok=True)
missing = []
for row in rows.values():
    out = row.get("photo")
    if not out or os.path.exists(out):
        continue
    pid = os.path.basename(out)[:-5]
    found = glob.glob(os.path.join(assets, pid + ".*"))
    if not found:
        missing.append(pid)
        continue
    im = Image.open(found[0]).convert("RGBA")
    im.thumbnail((320, 400), Image.LANCZOS)
    im.save(out, "WEBP", quality=88)
if missing:
    print("Download these photo ids, then run again:", *missing, sep="\n")
    sys.exit(2)

used = {r["photo"] for r in rows.values() if "photo" in r}
for f in glob.glob("photos/*.webp"):
    if f not in used:
        os.remove(f)
with open("fighters.json", "w", encoding="utf-8") as fh:
    json.dump(rows, fh, indent=1, ensure_ascii=False)
with open("updated.txt", "w") as fh:
    fh.write(datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds") + "\n")
print(f"Synced {len(rows)} fighters.")
