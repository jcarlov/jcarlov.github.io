"""The public data atlas of Puerto Rico: the jmp atlas without the research design.

Reads   ~/Dropbox/PR_Sugar_Project/jmp/atlas/{index.html, centrales.html, data/, usgs/}
Writes  assets/atlas/index.html in this site (and, once SHOW_CENTRALES is on, the centrales page).

What the user asked for:
  8 Dec 2026  "show the aggregate level and centrales, similar to what we have now, but without
              giving anything away"
  9 Dec 2026  "hide the data files so people cant download. include a note on 'contact author for
              data'. dont show the centrales yet"; "include sources for each data source. also,
              idk what 'best fit' means and such"

So:
  - left out of the barrio atlas: the sugar-nearby measures (dose4, dose410, sugar_in,
    sugar_15km), the location model (fitted_central, likely sites, the comparison table), the
    matched comparison (designs), the nature-fitted crop shares (cane_pred, coffee_pred), the
    build notes that name the repo's scripts, the fit statistics and "best fit" badges;
  - the centrales: off (SHOW_CENTRALES). The mills layer of the map is emptied and its controls
    hidden; the centrales page is still cut below (the treatment units, the designs, the 4 km
    ring and checks) so it is ready when the user wants it, but it is not written;
  - the data: there is no data file. The map's data is packed into the page (deflate, then a
    byte mask, then base64) and unpacked in the browser. This stops a plain download; it does
    not stop someone determined, since whatever a browser draws it has to receive;
  - every measure names its source, with a link where there is one; the notes on the census
    figures are in plain words.
Every cut is an exact match that must hit once: if the jmp pages change, this stops instead of
publishing a half-cut page. The last step lists any word that could give the design away.

Run from the site root after the jmp atlas is rebuilt:
    ~/anaconda3/envs/pr_census/bin/python atlas_public/make_public.py
"""
import base64, hashlib, json, re, shutil, sys, zlib
from pathlib import Path

SRC = Path.home() / "Dropbox/PR_Sugar_Project/jmp/atlas"
OUT = Path(__file__).resolve().parent.parent / "assets/atlas"
SHOW_CENTRALES = False   # the user, 9 Dec 2026: "dont show the centrales yet"
CONTACT = "mailto:j.velezlebron@mail.utoronto.ca"
BACK = '<a href="/data/">About this map</a>'
DATA_NOTE = f'The data isn\'t public yet, but if you\'d like to use it, <a href="{CONTACT}">email me</a>.'


def once(s, pat, new, flags=0, what=""):
    out, n = re.subn(pat, new, s, flags=flags)
    if n != 1:
        sys.exit(f"cut '{what or pat[:60]}' matched {n} times, not once: the source page changed; stop")
    return out


def lit(s, old, new, what=""):
    return once(s, re.escape(old), new.replace("\\", "\\\\"), what=what or old[:60])


def drop_line(s, needle):
    return once(s, r"\n[^\n]*" + re.escape(needle) + r"[^\n]*", "", what=needle)


def a(url, text):
    return f"<a href='{url}' target='_blank' rel='noopener'>{text}</a>"


def set_field(s, k, field, new):
    """Set (or, with None, drop) one field of the measure k in the page's list of measures."""
    lines = s.split("\n")
    idx = [i for i, l in enumerate(lines) if re.match(r'\s*\{ k: "' + re.escape(k) + '"', l)]
    if len(idx) != 1:
        sys.exit(f"measure {k}: {len(idx)} lines, not one")
    val = r'"(?:[^"\\]|\\.)*"(?: \+ CHECK)?'
    l = lines[idx[0]]
    if new is None:
        l, n = re.subn(r",\s*" + field + ": " + val, "", l)
    else:
        l, n = re.subn(field + ": " + val, lambda m: field + ": " + json.dumps(new, ensure_ascii=False), l)
    if n != 1:
        sys.exit(f"measure {k}: field {field} matched {n} times")
    lines[idx[0]] = l
    return "\n".join(lines)


def clean_note(x):
    """Strip the repo's file and script names from a note; the evidence stays as written."""
    x = re.sub(r"\s*\|\|\s*\d{1,2} \w{3} 20\d\d, ", " Added later, from ", x)
    x = x.replace("01's audited opening", "audited opening")
    x = re.sub(r"\(01 R/\d+\w*(?:, )?", "(", x)
    x = re.sub(r"\s*\([^()]*(?:\.csv|\.R\b|\.py\b|R/\d|mills_\d|3_checks|_sources)[^()]*\)", "", x)
    x = re.sub(r"\s*\(\)", "", x)
    return x


def clean_all(o):
    if isinstance(o, str):
        return clean_note(o)
    if isinstance(o, list):
        return [clean_all(v) for v in o]
    if isinstance(o, dict):
        return {k: clean_all(v) for k, v in o.items()}
    return o


def load_js(path, var):
    t = path.read_text()
    return t[t.index(f"window.{var} =") + len(f"window.{var} ="):].strip().rstrip(";")


# the public map drops the fit statistics behind the crop measures, and words a few notes more plainly

WARN = {
    "land_class_1_3": None, "cane_agro": None, "gaez5_cane_irr": None, "coffee_soil_cwt_ac": None, "coffee_agro": None,
    "gaez5_arabica_yield": None,
    "cane_grass_1899": "A sketch map, which its maker called 'relatively correct only'; its grass is pasture, mostly in the lowlands. "
                       "Vieques and Culebra are off the map.",
    "coffee_1899": "A sketch map. Vieques and Culebra are off the map.",
    "dist_city_km": "The 1899 town table gives Las Piedras 17,728 and Hormigueros 11,235 people, more than their whole municipios had; "
                    "both are left out.",
    "gov_acres_rural": "A town's land is shown whole or not at all: a year is left out where the classes and the printed total differ, "
                       "where the land is far from the town's usual share of its area (Manatí 1905–1911, printed with Barceloneta in it; "
                       "Morovis 1905–1909, assessed past its borders), or where a figure leaps for one year. 1914 and 1918 are reassessments.",
    "gov_value_rural": "1922: 38 of the 64 towns; part of that year's table could not be read cleanly, and a line that does not add up is left out.",
    "gov_vpa_coffee": "1933 as printed: coffee land was revalued at about a quarter after the hurricanes of 1928 and 1932 ($19.06 an acre "
                      "in Adjuntas). 1920: 37 of the 64 towns.",
    "gov_wage_cane_field": "The middle of the wages printed for each mill or farm (one to four kinds of work), averaged over the town's lines.",
}


# ── the barrio atlas: data ──────────────────────────────────────────────────────────
A = json.loads(load_js(SRC / "data/atlas_data.js", "ATLAS"))
A.pop("designs", None)
A.pop("island_sugar", None)
for f in A["barrios"]["features"]:
    for k in ["fitted_central", "likely_no_mill", "ever_central", "dist_mill_km", "cane_pred", "coffee_pred"]:
        f["properties"].pop(k, None)
for g in A["bgroups"].values():
    g.pop("dose4", None); g.pop("dose410", None)
for g in A["mgroups"].values():
    g.pop("sugar_in", None); g.pop("sugar_15km", None)
for k in ["care", "tiers"]:
    for m in ["dose4", "dose410", "sugar_in", "sugar_15km", "fitted_central", "cane_pred", "coffee_pred"]:
        A.get(k, {}).pop(m, None)
if not SHOW_CENTRALES:
    A["mills"]["features"] = []
    A["mill_years"] = {}

# ── the barrio atlas: page ──────────────────────────────────────────────────────────
s = (SRC / "index.html").read_text()
# the census warnings, their plain words and the sources are the jmp page's own (since 10 Dec 2026); here they are
# applied to the data before it is packed, so the raw notes never ship, and each must have exactly one plain form
care_words = json.loads(re.search(r"const CARE_WORDS = (\[.*?\]);\n", s).group(1))
care_trim = json.loads(re.search(r"const CARE_TRIM = (\{.*?\});", s).group(1))
for v in A["care"].values():
    for y, x in v.items():
        hit = [plain for key, plain in care_words if key in x]
        if len(hit) != 1:
            sys.exit(f"care note matched {len(hit)} plain notes in the jmp page, not one: {x[:80]}")
        v[y] = hit[0]   # the raw notes name the repo's files: the public data carry only the plain words
for k, (gone, note) in care_trim.items():
    c = A["care"].get(k, {})
    if not set(gone) <= set(c):
        sys.exit(f"the warnings for {k} have changed: {sorted(c)}")
    for y in gone:
        del c[y]
    for y in c:
        c[y] = note or c[y]
    if not c:
        A["care"].pop(k, None)
for k in A["tiers"]:
    if not A["care"].get(k):
        A["tiers"][k] = "reliable"
s = once(s, r"\n  // ── the census warnings, in plain words ──.*?A\.tiers\[k\] = \"reliable\"; \}\);", "", flags=re.S,
         what="the page's own translation of the notes, done above")
s = lit(s, "<title>Barrio Atlas of Puerto Rico</title>", "<title>PR Historical Data</title>")
s = lit(s, "<h1>Barrio Atlas of Puerto Rico</h1>", "<h1>PR Historical Data</h1>")
s = once(s, r'<p class="sub">.*?</p>',
         '<p class="sub">Puerto Rico\'s 898 barrios, 1899 to 1960 (each source covers different years). '
         'Pick a measure on the left, hover over a barrio or town to see its numbers, '
         'and click a barrio to follow it over time. ' + DATA_NOTE + '</p>', flags=re.S, what="sub")
s = once(s, r'<div class="meta">.*?</div>',
         '<div class="meta">2020 barrios (TIGER), as land<br>Mona and Monito not drawn<br>'
         + ('<a href="centrales.html">The sugar centrales →</a><br>' if SHOW_CENTRALES else "")
         + BACK + '</div>', flags=re.S, what="meta")
s = drop_line(s, 'id="t-likely"')
s = drop_line(s, 'id="t-design"')
s = once(s, r'\n\s*<div class="row" id="designrow" hidden>.*?(\n\s*</div>\n\s*<div class="mapbox")', r"\1", flags=re.S, what="design and likely rows")
s = once(s, r'\n\s*<section class="sheet" id="compare" hidden>.*?</section>', "", flags=re.S, what="compare section")
census_note = re.search(r'<div>(The census figures are as printed.*?)</div>', s).group(1)   # the jmp page's note
s = once(s, r'<div class="foot">.*?(\n\s*</div>\n\s*</main>)',
         '<div class="foot">\n'
         + ('        <div>Mills: every sugar central with a known place, sized by its largest crop; hollow where no crop is recorded. '
            'With "every year" off, only the mills that ground a crop in the chosen year show.</div>\n' if SHOW_CENTRALES else "")
         + '        <div>Towns: each municipio\'s town in 1899, sized by its people. Old rail: OpenStreetMap\'s abandoned lines (partial). '
         'Barrio and municipio lines moved between 1899 and 1960, so the census figures are shown for groups with fixed borders: '
         '474 barrio groups and 64 municipio groups. Each measure names its source under "About this measure".</div>\n'
         '        <div>' + census_note + '</div>\n'
         '        <div>' + DATA_NOTE + '</div>\n'
         '        <div>Built by Jeancarlo Vélez Lebrón (University of Toronto) (<span id="built"></span>). ' + BACK + '.</div>'
         r"\1", flags=re.S, what="foot")
s = drop_line(s, '{ k: "cane_pred"')
s = drop_line(s, '{ k: "coffee_pred"')
s = once(s, r'\n\s*\["Sugar nearby \(treatment, draft\)", \[.*?\n\s*\]\],', "", flags=re.S, what="sugar nearby group")
s = once(s, r'\n\s*\["Where centrales located", \[.*?\n\s*\]\],', "", flags=re.S, what="location model group")
s = lit(s, '["mills", "towns", "likely", "rivers", "rails", "munis"]', '["mills", "towns", "rivers", "rails", "munis"]')
s = drop_line(s, 'getElementById("l-top")')
s = drop_line(s, 'getElementById("l-km")')
s = once(s, r"\n[ \t]*drawLikely\(\);[ \t]*(?=\n)", "", what="drawLikely call")
s = once(s, r'\n\s*const ds = document\.getElementById\("design-sel"\).*?\n\s*drawDesign\(\);', "", flags=re.S, what="design selector")
s = once(s, r"\n\s*// ── likely sites:.*?(\n\s*// ── over time)", r"\1", flags=re.S, what="likely sites and design code")
s = once(s, r"\n\s*function pop99\(f\).*?(\n\s*function layers\(\))", r"\1", flags=re.S, what="comparison table code")
for needle in ['gLikely.attr("display"', 'getElementById("likelyrow").hidden', 'gDesign.attr("display"',
               'getElementById("designrow").hidden', 'getElementById("compare").hidden',
               'if (on("likely")) items.push', 'if (on("design")) items.push']:
    s = drop_line(s, needle)
s = once(s, r' \+\n\s*\(document\.getElementById\("t-likely"\)\.checked && likelyIds\.has\(p\.GEOID\).*?: ""\);', ";", flags=re.S, what="likely tooltip")
s = once(s, r"\n\.design \{.*?\n\.likely \{[^\n]*", "", flags=re.S, what="design and likely styles")
s = lit(s, "gLikely, gDesign, ", "")
s = drop_line(s, 'gLikely = svg.append("g");')
s = drop_line(s, 'gDesign = svg.append("g");')
s = once(s, r'getElementById\("loading"\)\.textContent = "[^"]*"',
         'getElementById("loading").textContent = "The map did not load. It needs a recent browser (Chrome, Firefox, Safari or Edge)."',
         what="loading message")
s = lit(s, 'key: "cane_agro", mode: "quantile", year: null, from: 1899, to: 1950, millYear: null, likTop: 0.1, likKm: 5, sel: null',
        'key: "bg_pop", mode: "quantile", year: null, from: 1899, to: 1950, millYear: null, sel: null')   # open on the people
if not SHOW_CENTRALES:
    s = lit(s, '<label class="toggle"><input type="checkbox" id="t-mills" checked> Sugar mills</label>',
            '<label class="toggle" style="display:none"><input type="checkbox" id="t-mills"> Sugar mills</label>')
    s = lit(s, '<span class="millyear">', '<span class="millyear" style="display:none">')
# plain words: no "best fit", no fit statistics, a plain note on the census figures
n_best = s.count("best: true, ")
if not n_best:
    sys.exit("no 'best' flags found: the source page changed; stop")
s = s.replace("best: true, ", "")
s = lit(s, '(v.best ? `<span class="badge">best fit</span>` : "") +', "")
s = lit(s, 'v.t + (v.best ? " (best fit)" : "")', "v.t")
for k, new in WARN.items():
    s = set_field(s, k, "warn", new)
groups_on_page = re.findall(r'\n    \["([^"]+)", \[', s[s.index("const GROUPS = ["):])
gsrc = json.loads(re.search(r"const GSRC = (\{.*?\});", s).group(1))
if set(groups_on_page) - set(gsrc):
    sys.exit(f"groups with no sources: {sorted(set(groups_on_page) - set(gsrc))}")
s = drop_line(s, 'const CHECK = "ranked against')
# the data: packed into the page, unpacked in the browser
s = lit(s, "(function () {\n  const A = window.ATLAS;", "(async function () {\n  const A = await window.ATLAS_READY;")
KEY = hashlib.sha256(b"data atlas for Puerto Rico").digest()
raw = zlib.compress(json.dumps(A, ensure_ascii=False, separators=(",", ":")).encode(), 9)
blob = base64.b64encode(bytes(b ^ KEY[i % len(KEY)] for i, b in enumerate(raw))).decode()
s = lit(s, '<script src="data/atlas_data.js"></script>',
        '<script id="atlas-pack" type="application/octet-stream">' + blob + '</script>\n<script>\n'
        'window.ATLAS_READY = (async () => {\n'
        '  try {\n'
        '    const k = [' + ",".join(str(b) for b in KEY) + '], b = atob(document.getElementById("atlas-pack").textContent.trim());\n'
        '    const u = new Uint8Array(b.length);\n'
        '    for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i) ^ k[i % k.length];\n'
        '    return JSON.parse(await new Response(new Blob([u]).stream().pipeThrough(new DecompressionStream("deflate"))).text());\n'
        '  } catch (e) { return null; }\n'
        '})();\n</script>')
atlas_page = s

# ── the centrales page (not written while SHOW_CENTRALES is off) ───────────────────
C = json.loads(load_js(SRC / "data/centrales.js", "CENTRALES"))
for c in C["centrales"]:
    (c.get("loc") or {}).pop("sens", None)
C = clean_all(C)
s = (SRC / "centrales.html").read_text()
s = once(s, r'<p class="sub">.*?</p>',
         '<p class="sub">Every sugar central in Puerto Rico, 1899–1960: when each became a central (and the hacienda before it), '
         'when it ground and how much, and where it stood, checked against the maps of its time. The founding years are audited '
         'against every source; each one\'s reason is in the register below.</p>', flags=re.S, what="sub")
s = once(s, r'<div class="meta">.*?</div>',
         '<div class="meta"><span id="built"></span><br><a href="./">← Data atlas</a><br>' + BACK + '</div>', flags=re.S, what="meta")
s = lit(s, " What opened and closed, census by census, is in the next section.", "")
s = once(s, r"The treatment is a central within 4 km of a place.s land, so each point has to be right\. ", "", what="lead")
s = once(s, r'<p class="note">From <code>mills_1_sources.*?</p>',
         '<p class="note">From the USGS topographic sheets of 1935–1969, Google Maps, Wikidata and the USGS place names. '
         'The 1940s sheets\' georeferencing is good to about 0.1 km. Google\'s places are made by users: its "Central Igualdad" '
         'is 1.85 km from the mill the 1941 sheet draws at our point.</p>', flags=re.S, what="where note")
s = once(s, r'\n\s*<section class="sheet rel" id="s-waves">.*?</section>', "", flags=re.S, what="waves section")
s = once(s, r'\n\s*<section class="sheet rel" id="s-use">.*?</section>', "", flags=re.S, what="designs section")
s = once(s, r'<p class="note">Built by .*?</p>',
         '<p class="note">Sources: the sugar manuals and trade lists of 1899–1960 (the annual crop of each central), Ferreras '
         '(1902), Héctor Ruiz\'s notes, the USGS topographic sheets of 1935–1969, Google Maps and Wikidata. Built by Jeancarlo '
         'Vélez Lebrón (University of Toronto). ' + BACK + '.</p>', flags=re.S, what="built note")
s = drop_line(s, '<script src="data/waves.js"></script>')
s = once(s, r"\n\s*// ── openings and closings, census by census.*?(\n\s*\(function lifelines\(\))", r"\1", flags=re.S, what="waves code")
s = once(s, r"\n\s*// ── for the designs ──.*?(\n\s*// ── the register ──)", r"\1", flags=re.S, what="designs code")
s = drop_line(s, 'const use = m => [ev(m) ? "linked"')
s = lit(s, "<th>Useful for</th>", "")
s = lit(s, "<td>${use(m)}</td>", "")
s = drop_line(s, 'attr("d", pa(circ(4)))')
s = drop_line(s, "const top4 = pj(")
s = drop_line(s, '.text("4 km");')
s = lit(s, ", and 4 km around it`", "`")
s = lit(s, "the dashed ring is 4 km from the point, ", "")
s = once(s, r' \+\n\s*\(\(l\.sens \|\| \[\]\)\.length \?.*?by its radius\.</p>` : ""\);', ";", flags=re.S, what="4 km table")
s = once(s, r", the places found online and how far each is from the point, and the barrio groups whose treatment would change.*?counts them\)\.</p>",
         ", and the places found online and how far each is from the point.</p>", flags=re.S, what="lead on the groups")
s = once(s, r"// ── how sure each point is: [^\n]*", "// ── how sure each point is ──", what="audit comment")
s = lit(s, '<th class="n">Could cross 4 km</th>', "")
s = drop_line(s, "const maxFlip = m =>")
s = lit(s, " || maxFlip(b) - maxFlip(a)", "")
s = lit(s, '`<td class="n">${maxFlip(m) || ""}</td><td><a href', "`<td><a href")
s = lit(s, 'text("the censuses of the linked sample, 1910–1950")', 'text("the censuses of 1910–1950")')
s = drop_line(s, "const linked = M.filter(m => ev(m));")
centrales_page = s

# ── write ───────────────────────────────────────────────────────────────────────────
if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir(parents=True)
(OUT / "index.html").write_text(atlas_page)
scan = {"index.html": atlas_page.replace(blob, "(blob)"), "(the packed data)": json.dumps(A, ensure_ascii=False)}
if SHOW_CENTRALES:   # its data would need packing too before it goes up
    (OUT / "data").mkdir()
    (OUT / "centrales.html").write_text(centrales_page)
    (OUT / "data/centrales.js").write_text("window.CENTRALES = " + json.dumps(C, ensure_ascii=False, separators=(",", ":")) + ";\n")
    shutil.copytree(SRC / "usgs", OUT / "usgs")
    scan.update({"centrales.html": centrales_page, "data/centrales.js": json.dumps(C, ensure_ascii=False)})

# ── what could still give the design away ───────────────────────────────────────────
WORDS = (r"(?i:treat|\bdose|\btwin|selection|likely|fitted|design|4 km|\breach|analysis/|mills_\d|sugar_15km|sugar_in\b|matched|"
         r"access panel|location model|cohort|\blinked\b|useful for|claude\.ai|artifact|\bcontrol\b|draft|_sources|3_checks|ring test|"
         r"gemini|best fit|correlat|rank \.)|R/\d|\b\w+\.(?:csv|R|py|md)\b")
hits = 0
for name, text in scan.items():
    for m in re.finditer(WORDS, text):
        hits += 1
        if hits <= 60:
            print(f"  {name}: ...{text[max(0, m.start() - 70):m.end() + 50]!r}...")
print(f"written to {OUT}: {', '.join(p.name for p in OUT.iterdir())}; page {len(atlas_page) / 1e6:.1f} MB; words to check: {hits}")
