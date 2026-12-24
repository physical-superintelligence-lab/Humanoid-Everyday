#!/usr/bin/env bash
# Download one Humanoid Everyday task zip from the authors' public per-task Dropbox links
# (listed in the task spreadsheet linked from README.md). No account or token needed.
# Usage: docker/fetch_task.sh <out_dir> [task_name]   (default task: compress_a_small_air_pump_g1)
#        docker/fetch_task.sh --list                   (print task, robot, size or "disabled")
set -euo pipefail
SHEET="https://docs.google.com/spreadsheets/d/158Wzf8Xywky3aHJSCfp3OZxf4bkhzAJdcG94eHf8gVc/export?format=csv&gid=1307250382"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
curl -sL "$SHEET" -o "$tmp/sheet.csv"
python3 - "$tmp/sheet.csv" > "$tmp/links.tsv" <<'PY'
import csv, sys
for row in list(csv.reader(open(sys.argv[1])))[3:]:
    if len(row) > 5 and row[5].startswith("http"):
        print(row[2], row[3], row[1], row[5].replace("dl=0", "dl=1"), sep="\t")
PY
if [[ "${1:-}" == "--list" ]]; then
  while IFS=$'\t' read -r t r c u; do
    s=$(curl -sIL --max-time 30 "$u" | grep -i '^content-length' | tail -1 | tr -d '\r' | awk '{print $2}')
    echo -e "$t\t$r\t$c\t${s:-disabled}"
  done < "$tmp/links.tsv"; exit 0
fi
out=${1:?out_dir}; task=${2:-compress_a_small_air_pump_g1}
url=$(awk -F'\t' -v t="$task" '$1==t{print $4}' "$tmp/links.tsv")
[[ -n "$url" ]] || { echo "task $task not in spreadsheet" >&2; exit 1; }
mkdir -p "$out"
echo "Downloading $task -> $out/$task.zip"
curl -L --retry 3 -o "$out/$task.zip" "$url"
if ! unzip -tq "$out/$task.zip" >/dev/null 2>&1; then
  echo "ERROR: not a valid zip (Dropbox link probably 'Temporarily Disabled' by traffic limits)" >&2; exit 2
fi
echo "OK: $(du -h "$out/$task.zip" | cut -f1)"
