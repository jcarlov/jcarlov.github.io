---
layout: page
permalink: /atlas/
title: atlas
heading: data atlas for Puerto Rico
description: The printed record of Puerto Rico's towns, 1899–1960, digitized.
nav: true
nav_order: 4
tabs: true
---

I have digitized the printed record of Puerto Rico's towns from 1899 to 1960, reading the scanned pages with vision-language models and checking every table against its own printed totals:

- **The censuses, 1899–1960**: people, literacy, work, farms, crops and cattle, by municipio, and people by barrio. The originals are the U.S. Census Bureau's [decennial publications](https://www.census.gov/programs-surveys/decennial-census/decade/decennial-publications.html), the War Department's _Report on the Census of Porto Rico, 1899_, and the _Census of Puerto Rico: 1935_.
- **The Governor's annual reports, 1901–1942**: the Treasurer's land assessments by crop, the Bureau of Labor's wages and strikes, the courts and the towns' finances. The originals are on [HathiTrust](https://catalog.hathitrust.org/Search/Home?lookfor=annual+report+of+the+governor+of+porto+rico&type=title).
- **The elections, 1902–1960**: votes by party and registered voters. The originals are in [_El Archivo de las Elecciones en Puerto Rico_](https://electionspuertorico.org/archivo/) and, for 1902–1908, the Governor's reports.

The map sets them beside the land itself (terrain, rivers, climate and soils, from public sources named in the map) for the island's 898 barrios. How I digitized it all, following [Noah Dasanaike's method](https://noahdasanaike.github.io/posts/digitizing-census.html): [a short note](/blog/2026/digitizing-puerto-rico/).

**[Open the map →](/assets/atlas/)** Or start from a topic:

{% tabs atlas %}

{% tab atlas censuses %}

- [People by barrio, 1899–1960](/assets/atlas/#bg_pop) and [its growth](/assets/atlas/#bg_growth)
- [People by municipio](/assets/atlas/#pop_total), [in the town](/assets/atlas/#town_pop) and [in places of 2,500+](/assets/atlas/#urban_pop_2500)
- [People 10+ who can write](/assets/atlas/#literate_10plus) and [households](/assets/atlas/#households)
- [The labor force](/assets/atlas/#labor_force), [working on cane farms](/assets/atlas/#employed_cane_farms) and [in sugar mills](/assets/atlas/#employed_sugar_mills)
- [Farms of 10+ cuerdas](/assets/atlas/#farms_10plus), [tenant-run farms](/assets/atlas/#tenant_farms) and [land in farms](/assets/atlas/#land_in_farms_cuerdas)
- [Cane land](/assets/atlas/#cane_cuerdas), [coffee land](/assets/atlas/#coffee_cuerdas), [tobacco land](/assets/atlas/#tobacco_cuerdas) and [cattle](/assets/atlas/#cattle)

{% endtab %}

{% tab atlas reports %}

- The Treasurer's [cane land](/assets/atlas/#gov_acres_cane), [coffee land](/assets/atlas/#gov_acres_coffee) and [pasture](/assets/atlas/#gov_acres_pasture), 1901–1936
- [The value of an acre of cane land](/assets/atlas/#gov_vpa_cane) and [of coffee land](/assets/atlas/#gov_vpa_coffee)
- [Corporations' property](/assets/atlas/#gov_valuation_corporations) and [rural buildings and machinery](/assets/atlas/#gov_mills_capital)
- The Bureau of Labor's [cane-field wage](/assets/atlas/#gov_wage_cane_field), [carpenter's wage](/assets/atlas/#gov_wage_carpenter) and [strikes](/assets/atlas/#gov_strikes), 1915–1942
- [Prisoners by home town](/assets/atlas/#gov_prisoners) and [criminal cases](/assets/atlas/#gov_criminal_cases)
- The towns' [receipts](/assets/atlas/#gov_muni_receipts) and [spending](/assets/atlas/#gov_muni_expenditures)

{% endtab %}

{% tab atlas elections %}

- [Votes cast](/assets/atlas/#votes_total) and [registered voters](/assets/atlas/#registered)
- [Labour: the Free Federation and the Socialists](/assets/atlas/#votes_socialist)
- [Unionists and Liberals](/assets/atlas/#votes_union_liberal), [Republicans](/assets/atlas/#votes_republican), [the Popular Democrats](/assets/atlas/#votes_ppd) and [Independence](/assets/atlas/#votes_independence)

{% endtab %}

{% tab atlas land %}

- [Elevation](/assets/atlas/#elev_mean), [slope](/assets/atlas/#slope_mean) and [flat land](/assets/atlas/#pct_flat)
- [Rivers](/assets/atlas/#dist_river_km), [rainfall](/assets/atlas/#precip_mm) and [temperature](/assets/atlas/#temp_mean_c)
- [Soils](/assets/atlas/#land_class_1_3) and [where cane](/assets/atlas/#cane_agro) and [coffee could grow](/assets/atlas/#coffee_soil_cwt_ac)
- The crop lands of 1899: [cane](/assets/atlas/#cane_grass_1899) and [coffee](/assets/atlas/#coffee_1899)
- [Distance to an 1899 port](/assets/atlas/#dist_port_km) and [to a town of 5,000+](/assets/atlas/#dist_city_km)

{% endtab %}

{% endtabs %}

The data behind the map are not public yet. If you would like to use them, please [contact me](mailto:j.velezlebron@mail.utoronto.ca). Corrections are welcome too.

**How to cite.** If you use or refer to these maps, please cite: Vélez Lebrón, Jeancarlo (2026). _Data atlas for Puerto Rico, 1899–1960_. <https://jcarlov.github.io/atlas/>
