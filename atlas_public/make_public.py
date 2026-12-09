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
CENSUS_NOTE = ('The census figures are as printed in the original volumes. Over the years the census changed what it counted, '
               'and where, so some figures can\'t be compared from one census to the next. Those measures are marked '
               '<span class="badge weak">with care</span>, and a census with a known problem is starred (*). '
               'Click a measure to see why.')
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


# ── the sources, one per measure ─────────────────────────────────────────────────────
TIGER = "https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.html"
TILES = a("https://registry.opendata.aws/terrain-tiles/", "AWS Terrain Tiles")
WCLIM = a("https://www.worldclim.org/data/worldclim21.html", "WorldClim 2.1") + " (Fick and Hijmans 2017), averages of 1970–2000, about 1 km"
SOILG = a("https://soilgrids.org/", "SoilGrids 2.0") + " (Poggio et al. 2021), ISRIC, the top 5 cm"
SSURGO = ("USDA Natural Resources Conservation Service, "
          + a("https://websoilsurvey.nrcs.usda.gov/", "Soil Survey Geographic Database (SSURGO)") + ", the soil surveys of Puerto Rico")
GAEZ = "FAO and IIASA, " + a("https://gaez.fao.org/", "Global Agro-Ecological Zones (GAEZ) v5") + ", 2025"
WILSON = ("Herbert M. Wilson, " + a("https://pubs.usgs.gov/publication/wsp32", "<i>Water Resources of Porto Rico</i>")
          + ", USGS Water-Supply and Irrigation Paper 32 (1899), the map of the crop lands; read by the author")
OSM = a("https://www.openstreetmap.org/copyright", "© OpenStreetMap contributors")
CENSUS = ("The published censuses of Puerto Rico, digitized by the author: the War Department's <i>Report on the Census of "
          "Porto Rico, 1899</i>, the U.S. Census Bureau's " + a("https://www.census.gov/programs-surveys/decennial-census/decade/decennial-publications.html",
          "censuses of 1910–1960") + ", and the <i>Census of Puerto Rico: 1935</i>")
GOV = a("https://catalog.hathitrust.org/Search/Home?lookfor=annual+report+of+the+governor+of+porto+rico&type=title",
        "<i>Annual Report of the Governor of Porto Rico</i>")
VOTES = (a("https://electionspuertorico.org/archivo/", "<i>El Archivo de las Elecciones en Puerto Rico</i>")
         + " (Manuel Álvarez Rivera), from the official counts; 1902–1908 from the " + GOV + " (the Executive Secretary's statistics of electors)")
SOURCES = {
    "elev_mean": TILES + ", zoom 9, read with the R package elevatr; cells at sea dropped",
    "slope_mean": "Computed from the " + TILES, "pct_flat": "Computed from the " + TILES,
    "area_km2": "U.S. Census Bureau, " + a(TIGER, "TIGER/Line 2020") + " barrios, land only",
    "dist_river_km": OSM + ", rivers (waterway=river), read March 2026", "river_density_km": OSM + ", rivers, read March 2026",
    "twi_mean": "Computed with " + a("https://www.whiteboxgeo.com/", "WhiteboxTools") + " from the " + TILES,
    "pct_well_drained": "Computed with " + a("https://www.whiteboxgeo.com/", "WhiteboxTools") + " from the " + TILES,
    "dist_coast_km": "U.S. Census Bureau, " + a("https://www.census.gov/geographies/mapping-files/time-series/geo/cartographic-boundary.html",
                                                 "cartographic boundary") + " shoreline, 2020",
    **{k: WCLIM for k in ["temp_mean_c", "temp_max_c", "temp_min_c", "precip_mm", "rain_season_cv"]},
    **{k: SOILG for k in ["soil_clay", "soil_sand", "soil_silt", "soil_ph", "soil_soc", "soil_nitrogen", "soil_cec"]},
    "land_class_1_3": SSURGO, "coffee_soil_cwt_ac": SSURGO + " (the expected coffee yield of each soil)",
    "cane_agro": "Computed by the author from the " + TILES + " (slope and elevation)",
    "gaez5_cane_irr": GAEZ, "gaez5_arabica_yield": GAEZ,
    "coffee_agro": "Computed by the author from the " + TILES + " (elevation) and " + a("https://www.worldclim.org/data/worldclim21.html", "WorldClim 2.1") + " (rainfall)",
    "cane_grass_1899": WILSON, "coffee_1899": WILSON,
    "bg_pop": CENSUS, "bg_growth": CENSUS,
    "dist_town_km": "Computed from the U.S. Census Bureau's " + a(TIGER, "TIGER/Line 2020") + " points inside each barrio",
    "dist_city_km": "Town populations from the <i>Report on the Census of Porto Rico, 1899</i>, digitized by the author; distances from the "
                    + a(TIGER, "TIGER/Line 2020") + " points inside each barrio",
    "dist_port_km": "The ten ports placed by the author; distances from the " + a(TIGER, "TIGER/Line 2020") + " points inside each barrio",
}
GOV_PART = [("gov_acres_", "the Treasurer's tables, 1901–1936"), ("gov_value_", "the Treasurer's tables, 1901–1936"),
            ("gov_vpa_", "the Treasurer's tables, 1901–1936"), ("gov_mills_capital", "the Treasurer's tables, 1901–1936"),
            ("gov_valuation_", "the Treasurer's tables, 1901–1936"), ("gov_muni_", "the tables of the municipalities' finances"),
            ("gov_wage_", "the Bureau of Labor's tables, 1915–1942"), ("gov_strike", "the Bureau of Labor's tables, 1915–1942"),
            ("gov_prisoners", "the Attorney General's tables"), ("gov_criminal", "the Attorney General's tables")]

# the notes on the census figures, in plain words (each original note must match exactly one)
CARE_WORDS = [
    ("1960 prints the legal barrio-pueblo", "1960 counts the town's legal district, not the built-up town."),
    ("the small-farm rule changed", "The census changed what it counted as a farm (1910: every plot; 1920–1960: 3 cuerdas and up). "
                                    "To compare years, use \"Farms of 10+ acres/cuerdas\"."),
    ("10-12 groups over 105%", "In 1910–1930 an estate's land is counted in the town it was run from, so a few towns show more farm land "
                               "than they have; totals over larger regions are sound. 1899 covers less land."),
    ("count cane where the estate was run from", "In 1910–1930 cane is counted in the town the estate was run from: compare regions, not single towns."),
    ("count land where the estate was run from", "In 1910–1930 land is counted in the town the estate was run from: compare regions, not single towns."),
    ("1930 after the 1928 hurricane", "In 1910–1930 counted in the town the farm was run from, and 1930 comes after the hurricane of 1928: "
                                      "compare regions, not single towns."),
    ("1930 and 1935 after the 1928 and 1932", "1930 and 1935 come after the hurricanes of 1928 and 1932; in 1910–1930 counted in the town "
                                              "the farm was run from."),
    ("1940 is occupied dwelling units", "1940 counts occupied dwellings, not households (close: in 1950, 429,519 households and 431,300 dwellings)."),
    ("moves with the small-farm rule", "The census changed what it counted as a farm: compare only within 1920–1930, 1935–1940 and 1950–1960."),
    ("small and volatile outside the tobacco", "Small and jumpy outside the tobacco districts; in 1910–1930 counted in the town the farm was run from."),
    ("small counts (0-30 in most groups)", "Small numbers (0–30 in most towns); 1950–1960 count \"sugar processing\"."),
    ("colour classification shifts", "The census classified colour differently from one census to the next (for example in 1920)."),
    ("a municipio jumps from 0", "A municipio jumps from 0 when its town passes 2,500 people; \"People in the town (pueblo)\" moves more smoothly."),
    ("the town tables are uneven", "The town tables are uneven: some towns are larger in 1899 than in 1910 (Camuy 4,718 to 1,148; Las Marías, "
                                   "Rincón), Las Marías falls from 2,016 (1935) to 391 (1940), and Cayey triples from 1940 to 1950. "
                                   "Check a town's series before using it."),
]

# plain words for what each measure is (None drops a note)
ABOUT = {
    "pct_well_drained": "Share of the barrio's land that drains well: a wetness index below the island's average.",
    "cane_agro": "How much of the barrio is flat and low: its share of flat land, counted in full below 100 m, less and less up to 300 m, "
                 "and not at all above. Cane grew on the flat coastal plains and valleys.",
    "gaez5_cane_irr": "How well sugarcane could grow with irrigation and modern inputs, from the UN Food and Agriculture Organization's "
                      "2025 crop model (0: not at all; 100: very well).",
    "coffee_agro": "How much of the barrio is wet upland, where coffee grew: land between about 300 and 900 m (less below and above), "
                   "times rainfall up to 1,800 mm a year.",
    "gaez5_arabica_yield": "How much arabica coffee the climate alone could yield without irrigation, from the UN Food and Agriculture "
                           "Organization's 2025 crop model.",
}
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
for v in A["care"].values():
    for y, x in v.items():
        hit = [new for key, new in CARE_WORDS if key in x]
        if len(hit) != 1:
            sys.exit(f"care note matched {len(hit)} plain notes, not one: {x[:80]}")
        v[y] = hit[0]
# a warning stays only where the census counted differently (where, or what); real events (the hurricanes),
# small numbers and the 1940 dwellings (within half a percent of households) are not problems with the figures
TRIM = {   # measure: (years whose warning goes, the new note for the years left, or None to keep it)
    "households": (["1940"], None),
    "coffee_lb": (["1935"], "In 1910–1930 coffee is counted in the town the farm was run from: compare regions, not single towns. "
                            "1930 and 1935 come after the hurricanes of 1928 and 1932."),
    "tobacco_cuerdas": (["1935", "1940", "1950", "1960"], "In 1910–1930 tobacco land is counted in the town the farm was run from: "
                                                         "compare regions, not single towns. Outside the tobacco districts the numbers are small."),
    "employed_sugar_mills": (["1940"], "1950–1960 count \"sugar processing\" rather than sugar mills. The numbers are small (0–30 in most towns)."),
}
for k, (gone, note) in TRIM.items():
    c = A["care"][k]
    if not set(gone) <= set(c):
        sys.exit(f"the warnings for {k} have changed: {sorted(c)}")
    for y in gone:
        del c[y]
    for y in c:
        c[y] = note or c[y]
    if not c:
        del A["care"][k]
for k in A["tiers"]:
    if not A["care"].get(k):
        A["tiers"][k] = "reliable"
if not SHOW_CENTRALES:
    A["mills"]["features"] = []
    A["mill_years"] = {}

# ── the barrio atlas: page ──────────────────────────────────────────────────────────
s = (SRC / "index.html").read_text()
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
s = once(s, r'<div class="foot">.*?(\n\s*</div>\n\s*</main>)',
         '<div class="foot">\n'
         + ('        <div>Mills: every sugar central with a known place, sized by its largest crop; hollow where no crop is recorded. '
            'With "every year" off, only the mills that ground a crop in the chosen year show.</div>\n' if SHOW_CENTRALES else "")
         + '        <div>Towns: each municipio\'s town in 1899, sized by its people. Old rail: OpenStreetMap\'s abandoned lines (partial). '
         'Barrio and municipio lines moved between 1899 and 1960, so the census figures are shown for groups with fixed borders: '
         '474 barrio groups and 64 municipio groups. Each measure names its source under "About this measure".</div>\n'
         '        <div>' + CENSUS_NOTE + '</div>\n'
         '        <div>' + DATA_NOTE + '</div>\n'
         '        <div>Built by Jeancarlo Vélez Lebrón (University of Toronto) (<span id="built"></span>). ' + BACK + '.</div>'
         r"\1", flags=re.S, what="foot")
s = drop_line(s, '{ k: "cane_pred"')
s = drop_line(s, '{ k: "coffee_pred"')
s = once(s, r'\n\s*\["Sugar nearby \(treatment, draft\)", \[.*?\n\s*\]\],', "", flags=re.S, what="sugar nearby group")
s = once(s, r'\n\s*\["Where centrales located", \[.*?\n\s*\]\],', "", flags=re.S, what="location model group")
s = lit(s, '["Access", [', '["Distances", [')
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
s = lit(s, 'try { const s = localStorage.getItem("atlas.key"); if (s && byKey[s]) state.key = s; } catch (e) {}',
        'try { const s = localStorage.getItem("atlas.key"); if (s && byKey[s]) state.key = s; } catch (e) {}\n'
        '  if (byKey[location.hash.slice(1)]) state.key = location.hash.slice(1);   // /assets/atlas/#pop_total opens on that measure')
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
s = lit(s, '(tier && tier !== "reliable" ? `<span class="badge ${tier === "partly reliable" ? "" : "weak"}">${tier === "partly reliable" ? "partly" : tier.replace(" only", "")}</span>` : "")',
        '(tier && tier !== "reliable" ? `<span class="badge weak" title="The census counted this differently over the years: click to see why">with care</span>` : "")')
s = lit(s, 'tierLine = `<p class="warn"><b>${((A.tiers || {})[v.k] || "").replace(/^./, c => c.toUpperCase())}.</b> ` +\n'
           '        (good.length ? `Reliable in ${good.join(", ")}. ` : "Not reliable in any census as is. ") + why.join(" ") + "</p>";',
        'tierLine = (A.tiers || {})[v.k] === "reliable" || !why.length ? "" : `<p class="warn"><b>Use with care.</b> ` +\n'
        '        (good.length ? `No known problem in ${good.join(", ")}. ` : "") + why.join(" ") + "</p>";')
for k, new in ABOUT.items():
    s = set_field(s, k, "about", new)
for k, new in WARN.items():
    s = set_field(s, k, "warn", new)
keys = re.findall(r'^\s*\{ k: "([^"]+)"', s, flags=re.M)
for k in keys:
    if k in SOURCES:
        src = SOURCES[k]
    elif k.startswith("gov_"):
        part = [p for pre, p in GOV_PART if k.startswith(pre)]
        if len(part) != 1:
            sys.exit(f"no source for {k}")
        src = part[0][0].upper() + part[0][1:] + " in the " + GOV + ", digitized by the author"
    elif k.startswith("votes_") or k == "registered":
        src = VOTES
    else:
        src = CENSUS   # the municipios in the censuses
    s = set_field(s, k, "src", src + ".")
# the sources behind each group, linked under its heading in the index
TERRAIN = a("https://registry.opendata.aws/terrain-tiles/", "AWS Terrain Tiles")
TIGER_A = a(TIGER, "Census Bureau TIGER/Line 2020")
SHORE = a("https://www.census.gov/geographies/mapping-files/time-series/geo/cartographic-boundary.html", "Census Bureau shoreline")
WCLIM_A = a("https://www.worldclim.org/data/worldclim21.html", "WorldClim 2.1")
SOILG_A = a("https://soilgrids.org/", "SoilGrids 2.0")
SSURGO_A = a("https://websoilsurvey.nrcs.usda.gov/", "USDA soil surveys (SSURGO)")
GAEZ_A = a("https://gaez.fao.org/", "FAO GAEZ v5")
WILSON_A = a("https://pubs.usgs.gov/publication/wsp32", "Wilson's 1899 crop map (USGS)")
CENSUS_A = a("https://www.census.gov/programs-surveys/decennial-census/decade/decennial-publications.html",
             "the published censuses (Census Bureau)")
GOV_A = a("https://catalog.hathitrust.org/Search/Home?lookfor=annual+report+of+the+governor+of+porto+rico&type=title",
          "the Governor's annual reports (HathiTrust)")
GROUP_SOURCES = {
    "Terrain": [TERRAIN, TIGER_A],
    "Water": [a("https://www.openstreetmap.org/copyright", "OpenStreetMap"), TERRAIN, SHORE],
    "Climate": [WCLIM_A],
    "Soil (top 5 cm)": [SOILG_A, SSURGO_A],
    "Cane": [TERRAIN, GAEZ_A, WILSON_A],
    "Coffee": [SSURGO_A, TERRAIN, WCLIM_A, GAEZ_A, WILSON_A],
    "People, 1899–1960": [CENSUS_A],
    "Municipios in the censuses": [CENSUS_A],
    "Land by crop: the Treasurer, 1901–1936": [GOV_A],
    "Work and wages: the Bureau of Labor, 1915–1942": [GOV_A],
    "Votes, 1902–1960": [a("https://electionspuertorico.org/archivo/", "<i>El Archivo de las Elecciones en Puerto Rico</i>"),
                         GOV_A + " for 1902–1908"],
    "Distances": [TIGER_A],
}
groups_on_page = re.findall(r'\n    \["([^"]+)", \[', s[s.index("const GROUPS = ["):])
if sorted(groups_on_page) != sorted(GROUP_SOURCES):
    sys.exit(f"groups and their sources differ: {sorted(set(groups_on_page) ^ set(GROUP_SOURCES))}")
GSRC = {g: ("Sources: " if len(v) > 1 else "Source: ") + " · ".join(v) for g, v in GROUP_SOURCES.items()}
s = lit(s, "  // ── index and picker ──\n",
        "  // ── index and picker ──\n  const GSRC = " + json.dumps(GSRC, ensure_ascii=False) + ";\n")
s = lit(s, 'sec.innerHTML = `<h2>${g}</h2>`;',
        'sec.innerHTML = `<h2>${g}</h2>` + (GSRC[g] ? `<p class="gsrc">${GSRC[g]}</p>` : "");')
s = lit(s, ".group ul { list-style: none;",
        ".group .gsrc { font-size: .72rem; line-height: 1.35; color: var(--ink-3); margin: -2px 0 6px; }\n"
        ".group .gsrc a { color: inherit; text-decoration: underline; text-underline-offset: 2px; }\n"
        ".group ul { list-style: none;")
# the marks: stars only where some censuses have a problem and others don't (when every census has one,
# the warning box says so instead); a key beside the years and at the top of the index
s = lit(s, "  // ── index and picker ──\n",
        "  function marks(v) {   // the censuses to star: none when every census shown has the same kind of problem\n"
        "    const c = (A.care || {})[v.k] || {}, ys = yearsOf(v);\n"
        "    return ys.length && ys.every(y => c[y]) ? {} : c;\n"
        "  }\n"
        "  // ── index and picker ──\n")
s = lit(s, "  GROUPS.forEach(([g, vs]) => {\n    if (!vs.length) return;",
        "  index.insertAdjacentHTML(\"beforeend\", '<p class=\"ikey\"><span class=\"badge weak\">with care</span> the census counted this "
        "differently over the years, so not every census compares. Click it to see why.</p>');\n"
        "  GROUPS.forEach(([g, vs]) => {\n    if (!vs.length) return;")
s = lit(s, '<span class="chips" id="years"></span>',
        '<span class="chips" id="years"></span><span class="carekey" id="carekey" hidden>* a known problem in this census: hover over it</span>')
s = lit(s, '      const care = (A.care || {})[v.k] || {};\n      ys.forEach(y => {',
        '      const care = marks(v);\n      document.getElementById("carekey").hidden = !ys.some(y => care[y]);\n      ys.forEach(y => {')
s = lit(s, '    const care = (A.care || {})[v.k] || {};\n    const x = d3.scaleLinear()',
        '    const care = marks(v);\n    const x = d3.scaleLinear()')
s = lit(s, '(notes.length ? " Dashed points and starred censuses: " + notes.join(" ") : "")',
        '(notes.length ? (Object.keys(marks(v)).length ? " Dashed points and starred censuses: " : " In every census: ") + notes.join(" ") : "")')
s = lit(s, ".group ul { list-style: none;",
        ".ikey { font-size: .72rem; line-height: 1.4; color: var(--ink-3); margin: 0 0 14px; }\n"
        ".carekey { font-size: .72rem; color: var(--ink-3); }\n"
        ".group ul { list-style: none;")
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
