# Styvoa Website Editor v35.5 — reviewed deployment source

This branch is **not** the current production website source. The GitHub main branch is older than the complete Firebase Hosting release, so **do not merge this branch or deploy the GitHub main/public directory to Firebase**. The complete release and its source/hash guard are held in the separately prepared `Styvoa-Website-Editor-v35.5.zip` installer artifact.

## Scope
- Add the editor inside the **existing** `/admin.html`, not a new admin.
- 60 optional presentation controls (brown/white theme, fonts, home sections, headings, layout).
- Owner-only private drafts and revision history; public visitors can read published presentation settings only.
- Preview, draft, publish and restore workflows.
- Preserve payments, customers, products, contacts, testimonials, existing rules and Firebase Spark (no billing upgrade).

## Fix / blocker addressed
The Firebase Rules REST simulation may return `(default)` encoded as `%28default%29` within synthetic document paths. `rules_preflight.py` normalizes only those two percent-encodings and rejects all other encoded characters. This keeps service-document path verification strict without treating an equivalent path as a mismatch.

## Verification
- `python3 test_v35_5.py` (run within the packaged directory layout) checks 138 mocked cases and rejects an encoded-path injection.
- The installer checks the active Hosting release, local file hashes, source completeness, current rules, owner access and the live Rules REST test suite before it stages anything.
- The previous user-published Rules block, supplied as a 468-line file, matches the expected canonical block in `rules_patch.py` byte-for-byte, according to local comparison.
- **No production deployment or authenticated owner save was performed from this branch.**

## Production installation
Use the previously prepared complete ZIP against the user's **existing full Cloud Shell project**:
```bash
python3 "$HOME/Styvoa-Website-Editor-v35.5.zip" --preflight
python3 "$HOME/Styvoa-Website-Editor-v35.5.zip" --deploy
```
Only deploy after preflight passes. The ZIP includes the complete 20-file website patch, verification manifests and these rules helpers. A read-only rules test must **not** be skipped. If preflight fails, preserve the error and do not override live rules or existing admin settings.

## Safety
No merchant key/salt, customer credentials, orders, live payment attempts or prod environment configuration are included here. This change is a **draft review**, not a deployment.
