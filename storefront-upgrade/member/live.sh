#!/usr/bin/env bash
# Publish only the existing Styvoa Hosting site, from its verified V34 through V44 folder.
set -euo pipefail
dir="$(cd "$(dirname "$0")" && pwd)"
test -f firebase.json && test -f public/admin.html || { echo 'Use the existing site directory'; exit 1; }
node "$dir/test.cjs"
node "$dir/otp/test.cjs"
login_url="${1:-}"
if [[ -n "$login_url" && ! "$login_url" =~ ^https://script\.google\.com/macros/s/[A-Za-z0-9_-]{20,}/exec$ ]]; then
  echo 'Expected your separate login Apps Script /exec URL'; exit 1
fi
node "$dir/../secure-checkout/recovery.test.cjs"
site="$PWD"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp -R public "$tmp/public"
cp firebase.json "$tmp/firebase.json"
cd "$tmp"
python3 - <<'PY'
import json
from pathlib import Path
p=Path('firebase.json')
hosting=json.loads(p.read_text())['hosting']
if not isinstance(hosting,dict) or hosting.get('public') not in ('public','./public') or hosting.get('site','styvoa')!='styvoa' or 'target' in hosting:
    raise SystemExit('Expected the Styvoa public directory')
hosting['site']='styvoa'
# Cache only public, fingerprinted images and release-specific scripts.
for source in ['/catalog-thumbs/*.jpg', '/sty-ui-v43.js', '/sty-stock-v43.js', '/room-*-v44.mp4', '/room-*-v44.webp', '/room-hero-v44.js']:
    rule = next((r for r in hosting.setdefault('headers', []) if r.get('source') == source), None)
    if rule is None:
        rule = {'source': source, 'headers': []}
        hosting['headers'].append(rule)
    if not any(h['key'].lower() == 'cache-control' for h in rule['headers']):
        rule['headers'].append({'key':'Cache-Control','value':'public, max-age=604800'})
if not hosting.get('cleanUrls') and not any(r.get('source')=='/shop' for r in hosting.setdefault('redirects',[])):
    hosting['redirects'].insert(0,{'source':'/shop','destination':'/shop.html','type':302})
p.write_text(json.dumps({'hosting':hosting}))
PY
manifest=v34
if grep -q 'src="/styvoa-account-v35.js"' public/account.html; then manifest=v35; fi
if grep -q 'src="/styvoa-account-v36.js"' public/account.html; then manifest=v36; fi
for version in 37 38; do
  if grep -q "src=\"/styvoa-account-v$version.js\"" public/account.html; then manifest=v$version; fi
done
if grep -q 'src="/sty-stock-v39.js"' public/shop.html; then manifest=v39; fi
if grep -q 'src="/sty-product-view-v40.js"' public/product.html; then manifest=v40; fi
if grep -q 'id="sty-cards41"' public/shop.html; then manifest=v41; fi
if grep -q 'src="/sty-stock-v42.js"' public/shop.html; then manifest=v42; fi
if grep -q 'src="/sty-stock-v43.js"' public/shop.html; then manifest=v43; fi
if grep -q 'name="sty-cinema" content="44"' public/index.html; then manifest=v44; fi
(cd public && sha256sum -c "$dir/$manifest.sha256")
if [[ $manifest == v42 || $manifest == v43 || $manifest == v44 ]]; then
  account=styvoa-account-v38.js
elif [[ $manifest == v37 || $manifest == v38 || $manifest == v39 || $manifest == v40 || $manifest == v41 ]]; then
  python3 "$dir/shop-login.py" public
  account=styvoa-account-v38.js
else
  python3 "$dir/stage.py" public
  account=styvoa-account-v36.js
  if [[ -n "$login_url" ]]; then
    curl -fsSL --max-time 30 "$login_url" -o readiness.json
    python3 "$dir/otp/stage.py" public "$login_url" readiness.json
    python3 "$dir/shop-login.py" public
    account=styvoa-account-v38.js
  elif [[ $manifest == v36 ]]; then
    echo 'Google login V36 already installed. Configure email sender before publishing V37.'
    exit 1
  fi
fi
files=(checkout.html account.html styvoa-checkout-secure-v35.js "$account")
scripts=(styvoa-checkout-secure-v35.js "$account")
if [[ $account == styvoa-account-v38.js && $manifest != v42 && $manifest != v43 && $manifest != v44 ]]; then
  if [[ $manifest != v41 ]]; then
    python3 "$dir/../speed/stage.py" public
  fi
  python3 "$dir/../speed/product.py" public
  python3 "$dir/../speed/cards.py" public
  speed=(sty-stock-v41.js sty-product-live-v40.js sty-product-view-v40.js sty-stock-v39.js sty-preview-v39.js sty-catalog-v39.js)
  scripts+=("${speed[@]}")
  files+=("${speed[@]}" index.html shop.html product.html)
  (cd public && sha256sum -c "$dir/v41.sha256")
fi
if [[ $account == styvoa-account-v38.js ]]; then
  if [[ $manifest != v42 && $manifest != v43 && $manifest != v44 ]]; then
    python3 "$dir/../finalize/stage.py" public
  fi
  if [[ $manifest != v43 && $manifest != v44 ]]; then
    (cd public && sha256sum -c "$dir/v42.sha256")
    python3 "$dir/../speed/fast.py" public
  fi
  if [[ $manifest != v44 ]]; then
    (cd public && sha256sum -c "$dir/v43.sha256")
    python3 "$dir/../cinema/stage.py" public
  fi
  (cd public && sha256sum -c "$dir/v44.sha256")
  mapfile -t files < <(awk '{print $2}' "$dir/v44.sha256")
  scripts=()
  for file in "${files[@]}"; do
    if [[ $file == *.js ]]; then scripts+=("$file"); fi
  done
fi
for file in "${scripts[@]}"; do
  node --input-type=module --check <"public/$file"
done
firebase deploy --only hosting --project styvoa --config firebase.json
for file in "${files[@]}"; do
  curl -fsSL --max-time 30 --retry 2 "https://styvoa.web.app/$file?release=44" -o "$file"
  cmp "$file" "public/$file" || { echo "Published but live verification failed for $file"; exit 1; }
done
# Keep future deployments from the same Cloud Shell folder on the new entry points.
for file in "${files[@]}"; do
  cp "public/$file" "$site/public/$file"
done
echo "Hosting files verified on https://styvoa.web.app"
