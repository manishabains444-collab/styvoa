"""Read-only production-source gate for the website editor rules.

No Firestore data is read or written by this helper. Every service document
lookup in simulated cases is mocked. The full timestamp-sensitive write matrix
is tested against the exact canonical block in the isolated emulator harness;
this REST gate checks compilation, source preservation, read ACLs, forbidden
writes and the timestamp-independent draft-delete/immutability behaviour.

The REST cases intentionally do not pretend that a raw JSON ISO string is a
Firestore Timestamp. Their owner read/delete positives and an independent
request-shape control make API/mocking failure explicit. See README.md.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import re

from rules_patch import RulesPatchError, prepare_source, validate_test_response

BASE = "https://firebaserules.googleapis.com/v1/"
RELEASE = BASE + "projects/styvoa/releases/cloud.firestore"
OWNER = "editor_probe_owner"
SECOND_OWNER = "editor_probe_other_owner"
ROOT = "/databases/(default)/documents/"


def identities():
    return [
        ("public", None, False, "customer", False),
        ("anonymous", {"uid":"editor_probe_anon", "token":{"firebase":{"sign_in_provider":"anonymous"}}}, False, "customer", False),
        ("customer", {"uid":"editor_probe_customer", "token":{"firebase":{"sign_in_provider":"password"}}}, False, "customer", True),
        ("forged_claim", {"uid":"editor_probe_claim", "token":{"admin":True,"owner":True,"role":"owner","firebase":{"sign_in_provider":"password"}}}, False, "customer", True),
        ("staff", {"uid":"editor_probe_staff", "token":{"firebase":{"sign_in_provider":"password"}}}, True, "staff", True),
        ("inactive_owner", {"uid":"editor_probe_inactive", "token":{"firebase":{"sign_in_provider":"password"}}}, True, "owner", False),
        ("owner", {"uid":OWNER, "token":{"firebase":{"sign_in_provider":"password"}}}, True, "owner", True),
    ]


def cases(now=None):
    now = now or datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    rows, descriptions = [], []
    before = {"schema":1, "revision":1, "data":{"background":"#fffdf9"}, "updatedAt":now}
    after = {**before, "revision":2}
    history = {"schema":1, "revision":1, "data":{"background":"#fffdf9"}, "createdAt":now}

    def add(label, ident, path, method, expectation, old=None, new=None):
        name, auth, exists, role, active = ident
        mocks = [
            {"function":"exists", "args":[{"anyValue":{}}], "result":{"value":exists}},
            {"function":"get", "args":[{"anyValue":{}}], "result":{"value":{"data":{"role":role,"active":active,"admin":False,"isAdmin":False}}}},
            {"function":"getAfter", "args":[{"anyValue":{}}], "result":{"value":{"data":deepcopy(before)}}},
        ]
        req = {"path":ROOT+path, "method":method, "auth":deepcopy(auth), "time":now, "headers":{}, "params":{}}
        case = {"expectation":expectation, "request":req, "pathEncoding":"PLAIN", "expressionReportLevel":"VISITED", "functionMocks":mocks}
        if old is not None: case["resource"] = {"data":deepcopy(old)}
        if new is not None: req["resource"] = {"data":deepcopy(new)}
        descriptions.append(name + ": " + label)
        rows.append(case)

    for ident in identities():
        name, auth, _, _, _ = ident
        is_owner = name == "owner"
        own = auth["uid"] if auth else "no_user"
        add("read exact published config",ident,"public_website/config","get","ALLOW",before)
        for path in ["public_website/other", "public_website/config/private/leak"]:
            add("cannot read "+path,ident,path,"get","DENY",before)
        for path in ["public_website", "public_website/config"]:
            add("cannot list public config collection",ident,path,"list","DENY",before)
        add("read own draft",ident,"website_editor_drafts/"+own,"get","ALLOW" if is_owner else "DENY",before)
        add("cannot read another owner's draft",ident,"website_editor_drafts/"+SECOND_OWNER,"get","DENY",before)
        add("cannot list drafts",ident,"website_editor_drafts/"+own,"list","DENY",before)
        add("read history",ident,"website_editor_history/probe","get","ALLOW" if is_owner else "DENY",history)
        add("list history",ident,"website_editor_history/probe","list","ALLOW" if is_owner else "DENY",history)
        add("delete own draft",ident,"website_editor_drafts/"+own,"delete","ALLOW" if is_owner else "DENY",before)
        add("cannot delete published config",ident,"public_website/config","delete","DENY",before)
        add("cannot edit history",ident,"website_editor_history/probe","update","DENY",history,history)
        add("cannot delete history",ident,"website_editor_history/probe","delete","DENY",history)
        if not is_owner:
            for path, old, new in [
                ("public_website/config",before,after),
                ("website_editor_drafts/"+own,before,after),
                ("website_editor_history/probe",history,history),
            ]:
                add("cannot create "+path,ident,path,"create","DENY",None,new)
                add("cannot update "+path,ident,path,"update","DENY",old,new)
        else:
            for path in ["public_website/other", "website_editor_drafts/"+SECOND_OWNER]:
                add("owner cannot write unrelated ID",ident,path,"create","DENY",None,after)
                add("owner cannot delete unrelated ID",ident,path,"delete","DENY",before)
    return rows, descriptions


CONTROL = {"files":[{"name":"editor-control.rules", "content": """rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {
    match /{document=**} {
      allow read, write: if request.time is timestamp &&
        (request.method in ['get', 'list', 'delete'] || request.resource.data is map);
    }
  }
}
"""}]}


def _canonical_mock_path(value):
    """Decode only encoded parentheses in Rules API path arguments.

    Firestore's REST tester sometimes serializes `(default)` as `%28default%29`.
    Other encoded characters stay forbidden, especially separators and double
    encodings, so a different document cannot satisfy the expected-path check.
    """
    if not isinstance(value, str):
        return None
    # Do not accept arbitrary URL encodings that might conceal a different path.
    if re.search(r"%(?!28|29)", value, flags=re.IGNORECASE):
        return None
    return re.sub(r"%28|%29", lambda m: "(" if m.group().lower() == "%28" else ")", value, flags=re.IGNORECASE)


def test_source(request, source: dict) -> dict:
    suite, descriptions = cases()
    control = deepcopy(suite)
    for row in control:
        row["expectation"] = "ALLOW"
        row.pop("functionMocks", None)
    endpoint = BASE + "projects/styvoa:test"
    # Keep batches below service payload/response limits. Requests stay read-only.
    for start in range(0, len(control), 40):
        batch = control[start:start+40]
        reply = request(endpoint,"POST",{"source":CONTROL,"testSuite":{"testCases":batch}},True)
        validate_test_response(reply,len(batch),f"Rules request control {start+1}")
    for start in range(0, len(suite), 40):
        batch = suite[start:start+40]
        reply = request(endpoint,"POST",{"source":source,"testSuite":{"testCases":batch}},True)
        validate_test_response(reply,len(batch),f"Website rules {start+1}")
        for offset, result in enumerate(reply["testResults"]):
            auth = batch[offset]["request"]["auth"]
            expected = ROOT + "admins/" + auth["uid"] if auth else None
            for call in result.get("functionCalls", []):
                function = call.get("function")
                args = call.get("args")
                if function in ("get", "exists", "getAfter"):
                    target = (ROOT + "public_website/config") if function == "getAfter" else expected
                    # The Rules API can report a fully qualified project path or a
                    # rules-relative path. Compare only documented path equivalents,
                    # never arbitrary suffixes (which would mask unsafe lookups).
                    permitted = {target} if target else set()
                    if target:
                        permitted.add("projects/styvoa" + target)
                        permitted.add("/projects/styvoa" + target)
                    if not isinstance(args, list) or len(args) != 1 or _canonical_mock_path(args[0]) not in permitted:
                        # Diagnostic contains only simulated rule paths and synthetic UIDs.
                        # Never print credentials, production doc contents or API tokens.
                        raise RulesPatchError(
                            "Rules simulation path mismatch at case " + str(start+offset+1) +
                            " (" + descriptions[start+offset] + ") for " + str(function) +
                            "; expected " + repr(target) + "; received " +
                            repr(args)[:380] + ". No deployment performed."
                        )
                else:
                    raise RulesPatchError(
                        "Rules simulation unexpected service function at case " +
                        str(start+offset+1) + ": " + repr(function) +
                        ". No deployment performed."
                    )
    return {"cases":len(suite),"labels":descriptions,"scope":"compile/read ACL/forbidden writes; exact block write validation tested in emulator"}


def read_current(request) -> dict:
    release = request(RELEASE, authenticated=True)
    name = release.get("rulesetName", "")
    if not re.fullmatch(r"projects/styvoa/rulesets/[A-Za-z0-9_-]+", name):
        raise RulesPatchError("Could not identify the active Styvoa Firestore rules.")
    response = request(BASE+name, authenticated=True)
    source = response.get("source")
    if not source:
        raise RulesPatchError("Active Firestore rules source was not returned.")
    return {"rulesetName":name,"source":source}


def run(request) -> dict:
    """Return reviewed sources and test report; caller handles local staging."""
    current = read_current(request)
    prepared = prepare_source(current["source"])
    checked = test_source(request, prepared["source"])
    if read_current(request)["rulesetName"] != current["rulesetName"]:
        raise RulesPatchError("Active Firestore rules changed during preflight. Restart the check.")
    return {**prepared,"before_source":current["source"],"before_ruleset_name":current["rulesetName"],"test_report":checked}