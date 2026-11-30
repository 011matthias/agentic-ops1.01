# /// script
# dependencies = ["playwright", "pypdf"]
# ///
"""Cold phone-width drive of a demo form: fill, submit, read the result screen, open the PDF link."""
import io
import sys

import pypdf
from playwright.sync_api import sync_playwright

url, out = sys.argv[1], sys.argv[2]
fills = sys.argv[3:]  # optional "Label=value" / "@Option" args; default fills first input + first textarea
with sync_playwright() as p:
    b = p.chromium.launch(args=["--host-resolver-rules=MAP unpauseai-demo.fly.dev 66.241.124.241"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, locale="de-DE", accept_downloads=True)
    pg = ctx.new_page()
    pg.goto(url, wait_until="networkidle")
    pg.screenshot(path=out + "-form.png", full_page=True)
    if fills:
        for pair in fills:
            if pair.startswith("@"):  # "@Option text" clicks a radio/checkbox option by its label
                pg.get_by_text(pair[1:], exact=True).first.click()
                continue
            label, value = pair.split("=", 1)
            pg.get_by_label(label, exact=False).first.fill(value)
    else:
        pg.locator("input:visible").first.fill("Max Müller (Demo)")
        pg.locator("textarea:visible").first.fill("Heizung läuft nicht, bitte Rückruf. Preis ca. 120 €")
    pg.locator("button").first.click()
    pg.wait_for_timeout(4000)
    print("result text:", pg.locator("body").inner_text()[:400].replace("\n", " | "))
    pg.screenshot(path=out + "-result.png", full_page=True)
    link = None
    for fr in pg.frames:
        if fr.locator("a:has-text('PDF')").count():
            link = fr.locator("a:has-text('PDF')").first
    if link is None:
        print("no PDF link found")
        sys.exit(1)
    print("href:", (link.get_attribute("href") or "")[:70])
    resp = []
    pg.on("response", lambda r: resp.append(r) if "/webhook/" in r.url else None)
    with pg.expect_download(timeout=20000) as dl:
        link.click()
    data = open(dl.value.path(), "rb").read()
    if resp:
        r = resp[-1]
        print("pdf GET:", r.status, r.headers.get("content-type"), r.headers.get("content-disposition"))
    print("download:", dl.value.suggested_filename, len(data))
    print("pdf text:", pypdf.PdfReader(io.BytesIO(data)).pages[0].extract_text()[:300].replace("\n", " | "))
    open(out + ".pdf", "wb").write(data)
    b.close()
