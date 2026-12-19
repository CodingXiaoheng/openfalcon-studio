#!/usr/bin/env bash
set -euo pipefail

# Parameterized clean submission packager & Word (.docx) builder.
# Personal identifiers are injected ONLY via CLI flags into git-ignored dist/ outputs.

CLASS_NAME="数科24X"
STUDENT_ID="2024XXXXXXXXX"
STUDENT_NAME="姓名"
REPO_URL="https://github.com/CodingXiaoheng/openfalcon-studio"
OUT_DIR="dist"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --class-name) CLASS_NAME="$2"; shift 2 ;;
    --student-id) STUDENT_ID="$2"; shift 2 ;;
    --student-name) STUDENT_NAME="$2"; shift 2 ;;
    --repo-url) REPO_URL="$2"; shift 2 ;;
    --out-dir) OUT_DIR="$2"; shift 2 ;;
    -h|--help)
      echo "Usage: $0 --class-name <班级> --student-id <学号> --student-name <姓名> [--repo-url <URL>] [--out-dir dist]"
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 1
      ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
if [[ "$OUT_DIR" != /* ]]; then
  OUT_DIR="$REPO_ROOT/$OUT_DIR"
fi
mkdir -p "$OUT_DIR"

SAFE_PREFIX="$(printf '%s-%s-%s' "$CLASS_NAME" "$STUDENT_ID" "$STUDENT_NAME" | tr -d '/\\:*?"<>| ')"
ZIP_PATH="$OUT_DIR/${SAFE_PREFIX}.zip"
STAGE_ROOT="/tmp/of_pkg_stage_$$"
STAGE_DIR="$STAGE_ROOT/${SAFE_PREFIX}"
trap 'rm -rf "$STAGE_ROOT"' EXIT

mkdir -p "$STAGE_DIR"

# 1. Stage clean project source tree (preserving backend/sdk_bundle for standalone docker-compose builds)
rsync -a \
  --exclude '.git/' \
  --exclude '.env' \
  --exclude 'backend/.env' \
  --exclude '*.pem' \
  --exclude '*.key' \
  --exclude 'node_modules/' \
  --exclude 'backend/.build_pool/' \
  --exclude '.venv/' \
  --exclude 'backend/.venv/' \
  --exclude '__pycache__/' \
  --exclude '*.pyc' \
  --exclude '*.pyo' \
  --exclude '.pytest_cache/' \
  --exclude 'backend/data/*.db' \
  --exclude 'backend/data/*.db-wal' \
  --exclude 'backend/data/*.db-shm' \
  --exclude 'backend/data/wishes/' \
  --exclude 'backend/data/mock_pen_fs/' \
  --exclude 'dist/' \
  --exclude '*.docx' \
  --exclude '*.zip' \
  --exclude '*.amr' \
  --exclude '.DS_Store' \
  --exclude '.vscode/' \
  --exclude '.idea/' \
  --exclude 'miniprogram/project.private.config.json' \
  "$REPO_ROOT/" "$STAGE_DIR/"

# 2. Inject personal metadata into STAGED markdown copies only (never modifies git working tree)
python3 - "$STAGE_DIR" "$CLASS_NAME" "$STUDENT_ID" "$STUDENT_NAME" "$REPO_URL" <<'PY'
import sys
from pathlib import Path

stage_dir, cls_name, stu_id, stu_name, repo_url = sys.argv[1:6]
for rel in ("docs/development_report.md", "docs/appendix_c_function_checklist.md"):
    p = Path(stage_dir) / rel
    if p.exists():
        txt = p.read_text(encoding="utf-8")
        txt = (
            txt.replace("数科 24X", cls_name)
               .replace("【请填写学号】", stu_id)
               .replace("【请填写姓名】", stu_name)
               .replace("【推送后填写 GitHub / Gitee 地址】", repo_url)
               .replace("`【班级】-【学号】-【姓名】.zip`", f"`{cls_name}-{stu_id}-{stu_name}.zip`")
        )
        p.write_text(txt, encoding="utf-8")
PY

# 3. Create clean submission zip
rm -f "$ZIP_PATH"
(cd "$STAGE_ROOT" && zip -rq "$ZIP_PATH" "$SAFE_PREFIX")

# 4. Audit zip contents for forbidden files & API key leaks
python3 - "$ZIP_PATH" <<'PY'
import re, sys, zipfile

zpath = sys.argv[1]
key_pat = re.compile(r"AI" + r"za[0-9A-Za-z_-]{20,}")
forbidden_parts = ("node_modules/", ".venv/", ".pytest_cache/", "__pycache__/", ".DS_Store", ".build_pool/", "/.git/")
with zipfile.ZipFile(zpath, "r") as zf:
    names = zf.namelist()
    for name in names:
        base = name.rsplit("/", 1)[-1]
        assert base != ".env", f"Forbidden .env in zip: {name}"
        assert not base.endswith((".db", ".db-wal", ".db-shm", ".docx", ".zip", ".amr")), f"Forbidden artifact in zip: {name}"
        for part in forbidden_parts:
            assert part not in name, f"Forbidden directory/file in zip: {name}"
        info = zf.getinfo(name)
        if not info.is_dir() and info.file_size < 1024 * 1024:
            if name.endswith((".py", ".js", ".json", ".md", ".sh", ".yml", ".yaml", ".wxml", ".wxss", ".example")):
                content = zf.read(name).decode("utf-8", errors="ignore")
                assert not key_pat.search(content), f"API key leak detected in zip entry: {name}"
print(f"ZIP AUDIT PASSED: {len(names)} clean entries, 0 forbidden files, 0 API keys.")
PY

# 5. Export Word (.docx) deliverables into OUT_DIR
PY_BIN="$REPO_ROOT/backend/.venv/bin/python"
if [[ ! -x "$PY_BIN" ]]; then
  PY_BIN="python3"
fi
"$PY_BIN" "$REPO_ROOT/scripts/export_report_docx.py" \
  --class-name "$CLASS_NAME" \
  --student-id "$STUDENT_ID" \
  --student-name "$STUDENT_NAME" \
  --repo-url "$REPO_URL" \
  --out-dir "$OUT_DIR"

echo "=== Local Deliverables Ready in $OUT_DIR ==="
ls -lh "$OUT_DIR"
