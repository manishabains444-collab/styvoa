"""Synchronize recorded quantities for existing public Styvoa listings only."""
import json
import subprocess
from urllib.request import Request, urlopen
from urllib.error import HTTPError

BASE = "https://firestore.googleapis.com/v1/projects/styvoa/databases/(default)/documents"
def request(path, payload, token):
    req = Request(BASE + path, data=json.dumps(payload).encode(), headers={
        "Authorization": "Bearer " + token, "Content-Type": "application/json"})
    with urlopen(req, timeout=120) as response:
        return json.load(response)

def records(collection, fields, token):
    query = {"from": [{"collectionId": collection}],
             "select": {"fields": [{"fieldPath": f} for f in fields]}}
    result = request(":runQuery", {"structuredQuery": query}, token)
    return {d["name"].split("/")[-1]: d for row in result if (d := row.get("document"))}

def stock_writes(admin, public):
    writes = []
    for key, listing in public.items():
        source = admin.get(key)
        if source is None:
            raise ValueError("Missing owner record: " + key)
        f = source["fields"]
        if f.get("archived", {}).get("booleanValue") or not f.get("published", {}).get("booleanValue"):
            raise ValueError("Publication status needs owner review: " + key)
        quantity = f.get("stock", {}).get("integerValue")
        if quantity is None or not 0 <= int(quantity) <= 9007199254740991:
            raise ValueError("Quantity needs owner review: " + key)
        sourcing = f.get("fulfilmentMode", {}).get("stringValue") == "Purchase on order"
        available = int(quantity) > 0 and (not sourcing or f.get("purchaseAvailable", {}).get("booleanValue") is True)
        patch = {"stock_quantity": {"integerValue": str(quantity)},
                 "fulfilment_mode": {"stringValue": "purchase_on_order" if sourcing else "own_stock"},
                 "available": {"booleanValue": available}}
        if all(listing.get("fields", {}).get(k) == v for k, v in patch.items()):
            continue
        writes.append({"verify": source["name"], "currentDocument": {"updateTime": source["updateTime"]}})
        writes.append({"update": {"name": listing["name"], "fields": patch},
                       "updateMask": {"fieldPaths": list(patch)},
                       "currentDocument": {"updateTime": listing["updateTime"]}})
    return writes

def run():
    token = subprocess.check_output(["gcloud","auth","print-access-token"],text=True).strip()
    owner_fields = ["stock","published","archived","fulfilmentMode","purchaseAvailable"]
    public_fields = ["stock_quantity","fulfilment_mode","available"]
    owner = records("products", owner_fields, token)
    before = records("public_products", public_fields, token)
    if len(before) < 100:
        raise ValueError("Fewer than 100 public listings; review catalog before syncing.")
    writes = stock_writes(owner, before)
    if len(writes) > 500:
        raise ValueError("Change exceeds one atomic commit.")
    if writes:
        request(":commit", {"writes": writes}, token)
    after = records("public_products", public_fields, token)
    if set(before) != set(after) or stock_writes(records("products", owner_fields, token), after):
        raise ValueError("Catalog changed during verification. Recheck before continuing.")
    print(f"STOCK VERIFIED: {len(after)}/{len(after)} public listings match admin. Updated {len(writes)//2}.")

if __name__ == "__main__":
    try:
        run()
    except HTTPError as error:
        raise SystemExit(f"Firestore {error.code}: {error.read().decode()[:500]}")
