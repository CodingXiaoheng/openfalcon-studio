#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${ROOT_DIR}/.env"
KEY_NAME="projects/494552367203/locations/global/keys/7288fe2c-cf14-4922-8d83-137d7f6d3883"

GEMINI_KEY=""
if command -v gcloud >/dev/null 2>&1; then
  GEMINI_KEY="$(gcloud services api-keys get-key-string "${KEY_NAME}" --format="value(keyString)" 2>/dev/null || true)"
fi

if [[ -z "${GEMINI_KEY}" ]]; then
  echo "[init_local_env] Warning: could not fetch GEMINI_API_KEY from gcloud; keeping placeholder." >&2
  GEMINI_KEY="replace-with-your-gemini-api-key"
fi

JWT_RAND="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
PROXY_VAL=""
if python3 -c 'import socket; s=socket.create_connection(("127.0.0.1", 10809), 0.5); s.close()' 2>/dev/null; then
  PROXY_VAL="http://127.0.0.1:10809"
fi

umask 077
cat > "${ENV_FILE}" <<EOF
GEMINI_API_KEY=${GEMINI_KEY}
GEMINI_MODEL=gemini-4-neon
GEMINI_PROXY=${PROXY_VAL}
JWT_SECRET=${JWT_RAND}
SQLITE_PATH=${ROOT_DIR}/backend/data/studio.db
OF_BUILD_POOL_DIR=${ROOT_DIR}/backend/.build_pool/template
HOST=0.0.0.0
PORT=8000
EOF
chmod 600 "${ENV_FILE}"
echo "[init_local_env] Wrote ${ENV_FILE} (mode 600, GEMINI_MODEL=gemini-4-neon)."
