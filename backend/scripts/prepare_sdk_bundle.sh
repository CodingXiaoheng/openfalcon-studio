#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
SDK_ROOT="${OPENFALCON_SDK_ROOT:-/home/xiaoheng/Documents/youdao/OpenPenOS/openfalcon-sdk}"
BUNDLE_DIR="${BACKEND_DIR}/sdk_bundle"
TEMPLATE_DIR="${BUNDLE_DIR}/template"
POOL_DIR="${BACKEND_DIR}/.build_pool/template"

mkdir -p "${BUNDLE_DIR}" "${TEMPLATE_DIR}/src/pages"

echo "[sdk-bundle] Packing @openfalcon/* packages from ${SDK_ROOT}..."
for pkg in types sdk ui vite-plugin cli; do
  pnpm --dir "${SDK_ROOT}/packages/${pkg}" pack --pack-destination "${BUNDLE_DIR}" >/dev/null
done

# Normalize tarball filenames without version churn if needed, while keeping exact filenames in package.json
TYPES_TGZ="$(basename "$(ls -t "${BUNDLE_DIR}"/openfalcon-types-*.tgz | head -n1)")"
SDK_TGZ="$(basename "$(ls -t "${BUNDLE_DIR}"/openfalcon-sdk-*.tgz | head -n1)")"
UI_TGZ="$(basename "$(ls -t "${BUNDLE_DIR}"/openfalcon-ui-*.tgz | head -n1)")"
VITE_TGZ="$(basename "$(ls -t "${BUNDLE_DIR}"/openfalcon-vite-plugin-*.tgz | head -n1)")"
CLI_TGZ="$(basename "$(ls -t "${BUNDLE_DIR}"/openfalcon-cli-*.tgz | head -n1)")"

cat > "${TEMPLATE_DIR}/package.json" <<EOF
{
  "name": "openfalcon-wish-template",
  "version": "1.0.0",
  "private": true,
  "type": "module",
  "dependencies": {
    "@openfalcon/sdk": "file:../${SDK_TGZ}",
    "@openfalcon/ui": "file:../${UI_TGZ}"
  },
  "devDependencies": {
    "@openfalcon/cli": "file:../${CLI_TGZ}",
    "@openfalcon/types": "file:../${TYPES_TGZ}",
    "@openfalcon/vite-plugin": "file:../${VITE_TGZ}",
    "typescript": "^5.7.2",
    "vite": "^6.0.5"
  },
  "pnpm": {
    "overrides": {
      "@openfalcon/types": "file:../${TYPES_TGZ}",
      "@openfalcon/sdk": "file:../${SDK_TGZ}",
      "@openfalcon/ui": "file:../${UI_TGZ}",
      "@openfalcon/vite-plugin": "file:../${VITE_TGZ}",
      "@openfalcon/cli": "file:../${CLI_TGZ}"
    }
  }
}
EOF

cp "${SDK_ROOT}/templates/starter-strip-app/tsconfig.json" "${TEMPLATE_DIR}/tsconfig.json"
cp "${SDK_ROOT}/templates/starter-strip-app/vite.config.ts" "${TEMPLATE_DIR}/vite.config.ts"
cp "${SDK_ROOT}/templates/starter-strip-app/src/env.d.ts" "${TEMPLATE_DIR}/src/env.d.ts"

cat > "${TEMPLATE_DIR}/manifest.json" <<'EOF'
{
  "appName": "Wish App",
  "appid": "org.openpen.wish.demo",
  "version": "1.0.0",
  "icon": "",
  "openfalcon": {
    "minApiLevel": 1,
    "designHeight": 240,
    "openSource": true,
    "permissions": []
  }
}
EOF

cat > "${TEMPLATE_DIR}/src/app.ts" <<'EOF'
import { defineApp } from "@openfalcon/sdk";
import IndexPage from "./pages/index.vue";

export default defineApp({
  name: "Wish App",
  version: "1.0.0",
  pages: {
    index: async () => IndexPage,
  },
});
EOF

cat > "${TEMPLATE_DIR}/src/pages/index.vue" <<'EOF'
<template>
  <div class="root">
    <text class="title">OpenFalcon Wish Ready</text>
  </div>
</template>

<script lang="ts">
import { definePage } from "@openfalcon/sdk";
export default definePage({
  data() {
    return {};
  },
});
</script>

<style>
.root {
  flex: 1;
  background-color: #000000;
  justify-content: center;
  align-items: center;
}
.title {
  color: #ffffff;
  font-size: 24spx;
}
</style>
EOF

echo "[sdk-bundle] Pre-warming host build pool at ${POOL_DIR}..."
rm -rf "${BACKEND_DIR}/.build_pool"
mkdir -p "${BACKEND_DIR}/.build_pool"
cp -r "${BUNDLE_DIR}"/*.tgz "${BACKEND_DIR}/.build_pool/"
cp -r "${TEMPLATE_DIR}" "${POOL_DIR}"
npm --prefix "${POOL_DIR}" install --no-audit --no-fund >/dev/null
echo "[sdk-bundle] Ready: $(ls -lh "${BUNDLE_DIR}"/*.tgz | wc -l) tarballs packed and build pool warmed."
