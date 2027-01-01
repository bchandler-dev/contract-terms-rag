"""Step 1. Split the PDFs in documents/ by section, tag each piece, and map which document names which.

Run:  python split.py
Writes data/chunks.jsonl (full text, stays on your machine), sources.csv and reference_map.md.
"""
import csv, json, re, unicodedata
from collections import defaultdict
from pathlib import Path
from pypdf import PdfReader

# file name in documents/ (without .pdf): title, version, effective date as the documents state it
DOCS = {
 "csa": ("Consumer Service Agreement","current","From 2026-09-01 or 2026-11-01 (stated in FAQ only)"),
 "csa_prior": ("Consumer Service Agreement (prior)","prior","Replaced 2026-09-01 / 2026-11-01 (see FAQ)"),
 "csa_faq": ("Consumer Service Agreement FAQ","current",""),
 "fees": ("Internet Fee Schedule (Consumer)","current","2025-01-30"),
 "aup": ("Acceptable Use Policy","current",""),
 "privacy_notice": ("Privacy Notice","current","Last updated 2026-10-15"),
 "access_id": ("Access ID Terms","current",""),
 "attnet_tou": ("att.net Terms of Use","current","Last updated 2018-06-20"),
 "web_tou": ("Web Services Terms of Use","current","2020-01"),
 "dmca": ("Copyright Infringement Policies","current",""),
 "att_guarantee": ("AT&T Guarantee","current",""),
}
NOISE = re.compile(r"Legal Policy Center|^\s*\d+/\d+/\d+,\s+\d+:\d+\s+[AP]M|^\s*https?://\S+\s+\d+/\d+\s*$|^\s*Return to top of page\s*$|^\s*Print\s*$")
CSA_HEAD = re.compile(r"^(\d\.\d{1,2}(?:\.\d{1,2}){0,3})\.?:?\s+([A-Z“\"(].*)$")
AUP_HEADS = ["Introduction","Scope of the AUP","Prohibited Activities","Security Violations","AI Agents and Automated Access",
  "Customer Responsibilities","AUP Enforcement and Notice","Copyright Infringement & Digital Millennium Copyright Act","Incident Reporting","DMCA Copyright Notifications:"]

PRIVACY_HEADS = ["The information we collect","How we use your information","How we share your information",
  "Your privacy choices and controls","Personalized and Personalized Plus","More choices and controls","Industry choices and controls",
  "Data retention and security","Information that we collect and share – in chart format","Changes in ownership or to this notice",
  "Information specific to business customers","Information specific to children","How to contact us about this notice"]

def heading(doc, line, state):
    s = squeeze(line)
    if doc.startswith("csa") and doc != "csa_faq":
        if re.fullmatch(r"[1-9]\.0", s):
            state["major"] = s[0]; return (s, "")
        m = CSA_HEAD.match(s)
        if m and m[1].split(".")[0] == state.get("major","1"):
            return (m[1], m[2].rstrip(":"))
    elif doc == "access_id":
        m = re.match(r"^(\d{1,2}\.(?:\d{1,2}(?:\.\d)*\.?)?)\s+(\S.*)$", s)
        if m: return (m[1].rstrip("."), m[2][:90])
    elif doc in ("web_tou","attnet_tou"):
        m = re.match(r"^(\d{1,2})\.\s+([A-Z][A-Za-z&’' ,/\-]+)$", s)
        if m and sum(c.isupper() for c in m[2]) >= .5*sum(c.isalpha() for c in m[2]) or (m and doc=="attnet_tou" and len(s)<70 and int(m[1])>=6):
            if int(m[1]) > state.get("last", 0):          # skips numbered lists inside a section
                state["last"] = int(m[1]); return (m[1], m[2])
    elif doc == "privacy_notice" and s.replace(" ", "") in {h.replace(" ", "") for h in PRIVACY_HEADS}: return ("", s)
    elif doc == "aup" and s in AUP_HEADS: return ("", s.rstrip(":"))
    elif doc == "csa_faq" and s.endswith("?") and len(s) < 90: return ("", s)
    elif doc == "fees" and re.match(r"^I{1,2}\.\s", s): return (s.split(".")[0], s.split(". ",1)[1])
    return None

def squeeze(line):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", line)).strip()   # NFKC fixes "ﬁ" ligatures

def split(doc, pages):
    chunks, state = [], {}
    cur = {"section":"", "heading":"Preamble", "page":1, "lines":[]}
    for page_no, page in enumerate(pages, 1):
        for line in page.splitlines():
            if NOISE.search(line): continue
            h = heading(doc, line, state)
            if h:
                h = (h[0], squeeze(h[1]))
            if h:
                chunks.append(cur)
                cur = {"section":h[0], "heading":h[1], "page":page_no, "lines":[]}
            cur["lines"].append(squeeze(line))
    chunks.append(cur)
    out = []
    for c in chunks:
        words = " ".join(c.pop("lines")).split()
        if not words: continue
        parts = [words[i:i+600] for i in range(0, len(words), 550)]   # 50-word overlap
        for n, p in enumerate(parts, 1):
            if n > 1 and len(p) <= 50: continue
            out.append({**c, "part":n, "text":" ".join(p)})
    return out

# reference name -> pattern. Targets not in the collection show up as gaps.
REFS = {
 "csa": r"terms\.consumerServiceAgreement\.html|internetAttTermsOfService|High Speed Internet Terms of Service|Consumer Services? Agreement(?! FAQ)",
 "csa_prior": r"att\.com/priorcsa",
 "fees": r"ConsumerInternetFees|Internet Fee Schedule",
 "aup": r"terms\.aup|Acceptable Use Policy|att\.com/aup",
 "access_id": r"accessidterms|Access ID Terms",
 "dmca": r"terms\.dmca",
 "web_tou": r"attWebsiteTermsOfUse|Online Terms of Use",
 "attnet_tou": r"attNetTermsOfUse|att\.net Terms of Use",
 "privacy_notice": r"att\.com/privacy|Privacy Notice",
 "att_guarantee": r"att\.com/(business)?guarantee",
 "temporary_terms": r"att\.com/temporaryterms",
 "business_service_guides": r"serviceguidenew",
 "business_fees": r"BusinessInternetFees",
 "phone_fees": r"attPhoneFeeSchedule",
 "speed_tiers": r"att\.net/speedtiers",
 "broadband_info": r"att\.com/broadbandinfo",
}

def main():
    Path("data").mkdir(exist_ok=True)
    sources, chunks = [], []
    for doc, (title, version, effective) in DOCS.items():
        pdf = Path("documents") / f"{doc}.pdf"
        if not pdf.exists():
            print("missing:", pdf); continue
        pages = [p.extract_text(extraction_mode="layout") for p in PdfReader(pdf).pages]
        text = "\n".join(pages)
        url = re.search(r"(https://(?:www|about)\.att\.com/\S+?)#?\s+1/\d+", text)
        got = re.search(r"(\d+/\d+/\d+),\s+\d+:\d+\s+[AP]M", text)
        for c in split(doc, pages):
            chunks.append({"id": f"{doc}:{len(chunks)}", "doc": doc, "title": title, "version": version, **c})
        sources.append({"doc_id": doc, "title": title, "version": version, "url": url[1] if url else "",
                        "retrieved": got[1] if got else "", "effective_or_updated": effective})

    # edges: (from, to) -> the sections of "from" that name "to"
    edges = defaultdict(list)
    for c in chunks:
        for target, pattern in REFS.items():
            if target == c["doc"] or (c["doc"] == "csa_prior" and target == "csa"):
                continue
            where = c["section"] or c["heading"]
            if re.search(pattern, c["text"], re.I) and where not in edges[(c["doc"], target)]:
                edges[(c["doc"], target)].append(where)
    edges = {k: v for k, v in edges.items() if v}

    with open("data/chunks.jsonl", "w", encoding="utf-8") as f:
        f.writelines(json.dumps(c, ensure_ascii=False) + "\n" for c in chunks)
    with open("data/references.json", "w", encoding="utf-8") as f:
        json.dump([{"from": a, "to": b, "sections": s} for (a, b), s in edges.items()], f, indent=1)
    with open("sources.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=sources[0].keys()); w.writeheader(); w.writerows(sources)
    have = {s["doc_id"] for s in sources}
    lines = ["# Reference map", "", "Which document names which. A name is a mention; read the section before treating it as incorporated.", "",
             "| From | To | In collection? | Sections |", "|---|---|---|---|"]
    for (a, b), secs in sorted(edges.items()):
        shown = ", ".join(secs[:6]) + (f" (+{len(secs)-6} more)" if len(secs) > 6 else "")
        lines.append(f"| {a} | {b} | {'yes' if b in have else '**no**'} | {shown} |")
    lines += ["", "## Checked by hand",
              "- 2026-12-31: att.net Terms of Use names an 'AT&T High Speed Internet Terms of Service'. Its link redirects to the current Consumer Service Agreement, so the name is out of date but the link works."]
    Path("reference_map.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    for s in sources:
        print(f"{s['doc_id']:15} {sum(c['doc'] == s['doc_id'] for c in chunks):4} pieces")
    print(len(chunks), "pieces total")


if __name__ == "__main__":
    main()
