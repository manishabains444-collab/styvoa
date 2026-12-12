#!/usr/bin/env bash
set -euo pipefail
dir="$(cd "$(dirname "$0")" && pwd)"
worker="${1%/}"
[[ "$worker" =~ ^https://styvoa-upi\.[a-z0-9-]+\.workers\.dev$ ]] || { echo 'Enter your own https://styvoa-upi.SUBDOMAIN.workers.dev URL'; exit 1; }
node "$dir/recovery.test.cjs"
node "$dir/worker.test.mjs"
curl -fsS --max-time 12 -H 'Origin: https://styvoa--storefront-upgrade-9jo48rcx.web.app' "$worker/qr" | python3 -c 'import sys,json; d=json.load(sys.stdin); assert d.get("workerRevision")==31 and d["version"]==29, "Update the Cloudflare Worker first"'
python3 "$dir/stage.py" public --worker "$worker"
node --input-type=module --check <public/styvoa-checkout-secure-v34.js
config=$(mktemp ./sty-preview-XXXXXXXX.json)
trap 'rm -f "$config"' EXIT
python3 "$dir/../repair.py" public "$config"
node --input-type=module --check <public/styvoa-payment-direct-v19.js
node --check public/sty-marketplace-catalog-v34.js
node "$dir/../member/test.cjs"
python3 "$dir/../member/stage.py" public
node --input-type=module --check <public/styvoa-checkout-secure-v35.js
node --input-type=module --check <public/styvoa-account-v36.js
firebase hosting:channel:deploy storefront-upgrade --config "$config" --project styvoa --expires 7d
