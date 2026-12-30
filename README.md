# Lake Profiles

[Open Lake Profiles](https://coolcode.ca/lakeprofiles/). Compare real depth profiles across Halifax Regional Municipality.

<!-- coolcode:guide -->
Try Chocolate Lake on August 18, 2022 and August 16, 2024. The temperatures differed by 0.2°C at the surface and 12.2°C at 11 metres. Move the slider between the samples, try another lake or choose **Inspect both visits** to see the instruments and download the original readings.
Choose Lake Banook, compare April 18 and August 14, 2023 at 10 metres, and switch between oxygen and temperature. Tap a sample on the chart or use Shallower and Deeper to move through recorded depths. The dashed line follows your selection. Open Readings and instruments to see the highlighted source rows, including repeated samples. A missing reading stays unavailable. Use Compare sources to check both visits against the DataStream edition.
Try the Rainbow Lake challenge. Pick brook trout, rainbow trout or a tie, then remove Viel to see how including an unofficial lake name changes the result. Open the stocking records to check each yearling count.
The separate stocking directory searches Ontario and Manitoba waterbodies by name and region. Arrow Lake in Manitoba has a recorded 2026 stocking of 100,000 walleye fry. Stocking events do not measure current fish populations or establish fishing regulations.
<!-- /coolcode:guide -->

## What does the surface hide?

[Start 11 metres down at Chocolate Lake](https://coolcode.ca/lakeprofiles/?dive=chocolate&metres=11#dive). Tap any row, use the depth slider or choose **Surface** and **Biggest gap**. Each bar starts at zero beside the depth label and grows outwards. The two columns use the same scale. The text above each drawing compares a reading with the surface on **that day**. The highlighted sentence compares the two dates at **the same depth**.

| Halifax station | Visits | Measurement | At the surface | At the selected depth |
| --- | --- | --- | --- | --- |
| [Chocolate Lake](https://coolcode.ca/lakeprofiles/?dive=chocolate&metres=11#dive) (CHO_SD) | 2022-08-18 and 2024-08-16 | Temperature (°C) | 23.9 and 23.7 | 23.5 and 11.3 at 11 m |
| [Sandy Lake, Glen Arbour](https://coolcode.ca/lakeprofiles/?dive=sandy&metres=5#dive) (SAN-GA_SD) | 2023-08-14 and 2024-08-20 | Dissolved oxygen (mg/L) | 8.07 and 8.04 | 0.22 and 6.98 at 5 m |
| [McCabe Lake](https://coolcode.ca/lakeprofiles/?dive=mccabe&metres=4.5#dive) (MCC_SD) | 2022-08-18 and 2023-08-08 | Temperature (°C) | 22.6 and 22.6 | 22.6 and 18.6 at 4.5 m |
| [First Chain Lake](https://coolcode.ca/lakeprofiles/?dive=chain&metres=11.5#dive) (FIRCH_SD) | 2022-08-26 and 2023-08-21 | Dissolved oxygen (mg/L) | 8.44 and 8.4 | 1.03 and 8.23 at 11.5 m |

These visits were selected for similar surface readings and differences below. Only depths with a single numeric value per date in the chosen measurement enter the comparison. Each row is an observed pair, so the spacing can represent unequal steps down the profile. **Biggest gap** selects the shallowest of any tied maximum absolute differences. The station explorer retains missing values and repeats. These samples cannot establish a cause, a long-term trend or conditions across the entire lake.

The data comes from Halifax Regional Municipality’s [LakeWatchers results, layer 43](https://services2.arcgis.com/11XBiaBYA9Ep0yNJ/arcgis/rest/services/LakeWatchers_OD_View/FeatureServer/43) under the [HRM Open Data Licence](https://data-hrm.hub.arcgis.com/pages/open-data-licence). The same program’s [DataStream edition](https://doi.org/10.25976/85pw-zj92) agrees on all four Chocolate Lake temperatures above. Both publications report the same monitoring program. Open **Where do these readings come from?** to see the corresponding live rows. This external link sends only the chosen public station, visits and depths as filters to HRM’s ArcGIS service. The first pair uses municipal records 8141, 8163, 19568 and 19579 in the verified release. The link uses station, dates and depths so it can still work if IDs change.

To add a comparison, edit `dives` in `web/dive-model.mjs`. Choose a unique link ID, station code, two ISO dates, metric and shared starting depth. The app calculates the rows from the bundled municipal snapshot. A missing target or unpaired surface reading removes that comparison without altering the station explorer. Review the examples and tests if the source changes. Run the checks below, including `python3 tests/browser_smoke.py` after the build with Chromium and the Playwright dependency from `tests/browser-requirements.txt`. A successful push to main publishes the static site through GitHub Pages.

## Which trout did Ontario stock more of?

[Make a guess](https://coolcode.ca/lakeprofiles/#rainbow=ontario&view=play) or [see the records behind the answer](https://coolcode.ca/lakeprofiles/#rainbow=ontario&view=answer). The three Ontario waterbodies listed as Rainbow Lake include one unofficial name. From 2017 through 2025, Bridgland recorded 3,000 rainbow trout yearlings and Hunter recorded 2,300 brook trout yearlings. Include the three releases of 350 brook trout yearlings in Viel, and brook trout take the lead by 350. Tap Viel to leave it out and rainbow trout lead by 700.

Each of eight rounds compares **numbers of yearlings released** for two trout species. The bars share a zero baseline and keep their scale when you change the lakes. Open the record list for years, counts and links to the full histories. **Copy round link** preserves your selection in the URL fragment. Guesses remain in the browser. The Halifax measurements cover different lakes and use a separate source.

The offline build reads the exact lake names in `web/rainbow.json` and the [Ontario stocking](https://data.ontario.ca/dataset/fish-stocking) snapshot in `web/data/stocking.json` under the Open Government Licence – Ontario. `scripts/rainbow.py` includes the explicit ` (Unofficial Name)` suffix, keeps distinct waterbody identifiers, and selects dated Brook Trout and Rainbow Trout records with life stage Yearlings in the configured inclusive window. Missing years do not prove no stocking occurred. When refreshing, check the recorded counts and names against the linked histories and review the regression tests before publishing. The small comparison dataset is embedded in the page so the game does not wait for the full stocking directory.

## Finding a stocking record

The [stocking directory](https://coolcode.ca/lakeprofiles/stocking/) groups waterbodies by province and initial. Search by name, region or provincial identifier. Either “Red Bark Lake” or “Redbark Lake” finds both Ontario records, with the original spelling and location for each. For example, choose Ontario and search for Head Lake, then switch between Thunder Bay District and Brigstocke. If a name occurs twice in the same area, check the identifier in the link. The static directory works without JavaScript.

The record pages link to other histories in the same reported area or with a species in common. The links use alphabetical neighbours within each group. They do not establish proximity, fish abundance or present conditions.

## Refresh stocking histories

Run `python3 scripts/refresh_stocking.py` to collect and validate the Ontario and Manitoba public services. Review `web/data/stocking.json`, run the normal checks and publish. Each waterbody uses the province's identifier to distinguish lakes with the same name. This manual snapshot is separate from the weekly Halifax profile refresh.

[Browse water profiles by lake and station](https://coolcode.ca/lakeprofiles/stations/). The offline Pages build writes a dated HTML result for each qualifying record and lists it in the project sitemap. New records are published with the next successful data build.

Every selection has a permanent link that restores both visits, the station, the metric and the measured depth.

## Sources and interpretation

<p>Data from the <a href="https://services2.arcgis.com/11XBiaBYA9Ep0yNJ/arcgis/rest/services/LakeWatchers_OD_View/FeatureServer/43">HRM LakeWatchers monitoring results</a> and station layer. Every municipal deep-water station with measured oxygen or temperature on at least two dates qualifies. The collector reads lake and basin names from the municipality’s station-code dictionary. Depths are shown as metres below the surface. Every marker is a recorded reading at one depth on one visit. A blank represents an unreported measurement. Repeated readings remain visible in the table. These profiles describe sampled water at the station. They do not establish swimming conditions.</p><p>Compare editions and coverage in <a href="https://doi.org/10.25976/85pw-zj92">HRM LakeWatchers on DataStream</a>. The snapshot uses the municipal ArcGIS source and can cover different dates. <a href="https://data-hrm.hub.arcgis.com/pages/open-data-licence">HRM Open Data Licence</a>.</p>

## Maintaining the tool

The published app reads its bundled JSON without contacting the municipality. A scheduled GitHub Action runs the collector, validates the result, and rebuilds Pages when the snapshot changes. Run `python3 scripts/refresh.py`, `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests`, then `python3 scripts/build.py`. Browser checks run against the built site at its repository subpath. The collector writes atomically after verifying complete ArcGIS ID batches.

<!-- schedule-reliability -->
## Schedule reliability

GitHub Actions schedules refreshes through [api-refresh.yml](.github/workflows/api-refresh.yml) and [refresh.yml](.github/workflows/refresh.yml). GitHub can disable public schedules after 60 days of inactivity. The weekly [schedule guard](.github/workflows/schedule-guard.yml) asks GitHub to keep the listed workflows and the guard itself enabled. It can restore workflows disabled for inactivity, respects manual disables and never collects data.

The [CoolCode VPS watchdog](https://github.com/jsdyer/jsdyer.github.io/tree/main/services/refresh-watchdog) checks the central registry every five minutes. With GitHub App access, it can request an overdue run through GitHub Actions after a grace period. A dispatch alone does not confirm publication. Compare the [run history](https://github.com/jsdyer/lakeprofiles/actions) with the published timestamps in the [target list](https://github.com/jsdyer/jsdyer.github.io/blob/main/services/refresh-watchdog/targets.json).
<!-- /schedule-reliability -->

## Comparing two LakeWatchers publications

[Compare measurements](https://coolcode.ca/lakeprofiles/#datastream) for Lake Banook (BAN_SD) and Chocolate Lake (CHO_SD). Halifax Regional Municipality. 2026. “HRM LakeWatchers” (dataset). 3.0.0. DataStream. [DOI 10.25976/85pw-zj92](https://doi.org/10.25976/85pw-zj92). [HRM Open Data Licence](https://data-hrm.hub.arcgis.com/pages/open-data-licence). The card shows the verified edition’s citation and retrieval date.

The collector queries [DataStream](https://github.com/datastreamapp/api-docs) for the dataset metadata, station identifiers and only those two stations’ dissolved oxygen and water temperature measurements. It uses their metric units, the absolute depth in metres below the surface and the reported sampling day. It excludes missing values, detection flags and unreported depths. Each measurement has one counterpart at most, even when readings repeat. The display identifies unmatched groups, including dates present in only one release. Both sources cover the same municipal program. The municipal profiles alone supply chart data, downloads and lake totals.

The two sites each had over 100 values per metric in the reviewed edition. The collector rejects counts below that floor, unknown units, licence changes and missing stations. Confirm any source revisions before changing those checks.

## Daily API checks

Add the server-side `DATASTREAM_API_KEY` repository secret in Settings → Secrets and variables → Actions. Run **Refresh API sample** on main. The same collector runs daily. Only the collection step receives this key. Run `python3 scripts/api.py` in a private environment to reproduce a check. The offline site build requires no credentials.

An unsuccessful check preserves the last successful sample. The workflow records a public status in `api-health.json`, requests a Pages rebuild and fails its final step. Review the last successful check independently of the latest attempt. After correcting access, rerun the workflow. Secret values and upstream error bodies stay out of the status and samples.
