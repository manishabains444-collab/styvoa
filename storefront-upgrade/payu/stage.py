"""Stage the direct PayU handoff against the known v12 payment picker."""

import argparse
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
PICKER = "styvoa-payment-picker-v12.js"
HANDOFF = "styvoa-payment-handoff-v13.js"
CANDIDATE = "styvoa-payment-direct-v14.js"
START = "const f=document.createElement('form');f.method='POST';f.action=hashEndpoint+'?action=launch';"
END = "document.body.append(f);f.submit()"


def stage(public):
    payment = public / "payment.html"
    page = payment.read_text(encoding="utf-8")
    handoff = f'src="/{HANDOFF}"' in page
    already_staged = f'src="/{CANDIDATE}"' in page
    base = HANDOFF if handoff or (already_staged and (public / HANDOFF).is_file()) else PICKER
    source = (public / base).read_text(encoding="utf-8")
    if source.count(START) != 1:
        raise ValueError("Expected PayU launch handler not found in the current v12 picker")
    start = source.index(START)
    end = source.index(END, start) + len(END)
    if end - start > 600 or "'?action=launch'" not in source[start:end]:
        raise ValueError("Unexpected PayU launch handler")
    replacement = (ROOT / "prepare-payment.js").read_text(encoding="utf-8").strip()
    legacy = source[start:end]
    picker = source[:start] + (
        "if (['upi','card','banking'].includes(draft.payuPreference)) {\n"
        + replacement + "\n} else {" + legacy + "} "
    ) + source[end:]
    original = 'src="/' + base + '"'
    patched = 'src="/' + CANDIDATE + '"'
    if page.count(original) + page.count(patched) != 1:
        raise ValueError("Unexpected payment.html script entry")
    csp = re.compile(r"(connect-src [^;\"]+)")
    page, count = csp.subn(
        lambda match: match[0] if "https://script.google.com" in match[0] else
        match[0] + " https://script.google.com https://script.googleusercontent.com",
        page, count=1,
    )
    if count != 1 or "form-action https://secure.payu.in" not in page:
        raise ValueError("Unexpected PayU payment page security policy")
    (public / CANDIDATE).write_text(picker, encoding="utf-8")
    payment.write_text(page.replace(original, patched), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("public", type=Path)
    stage(parser.parse_args().public)
