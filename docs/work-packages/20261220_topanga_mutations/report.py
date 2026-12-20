"""Typeset the Topanga analysis from the verified comparison tables."""

from pathlib import Path
import pandas as pd
from playwright.sync_api import sync_playwright

base = Path(__file__).resolve().parent
df = pd.read_csv(base / "tables/comparisons.csv").set_index(
    ["version", "metric", "group"]
)
counts = pd.read_csv(base / "tables/figure-counts.csv").set_index("metric")
weights = pd.read_csv(
    base / "tables/weighted.csv", dtype={"cohort": str, "version": str}
)
shared_weights = weights[weights.cohort == "261210"].set_index(
    ["metric", "group", "version"]
)
names = {
    "runoff_mm": "Runoff",
    "peak_mm_h": "Peak flow",
    "sediment_kg_m": "Sediment delivery",
}
css = """
@page { size: letter; margin: 0; }
* { box-sizing: border-box; }
body { margin:0; background:#eaf0f4; font: 14.6px/1.36 Lato, sans-serif; color:#20394b; }
section { position:relative; background:white; width:816px; height:1056px; margin:16px auto;
          padding:42px 54px 56px; break-after:page; }
@media print { section {margin:0} body {background:white} }
section:last-child {break-after:auto}
header,footer {display:flex;justify-content:space-between; font-size:12px; font-weight:700;
letter-spacing:1.3px; color:#176b68; text-transform:uppercase;}
header {border-top:4px solid #176b68; padding-top:10px; margin-bottom:18px}
footer {position:absolute;bottom:26px;left:54px;right:54px; border-top:1px solid #c3d2d7; padding-top:9px;}
h1,h2,h3,p {margin:0}
h1 {font-size:34px; line-height:1.1; letter-spacing:-.7px; font-weight:900; margin-bottom:12px}
h2 {font-size:19px; margin:15px 0 6px; font-weight:900}
p {margin:7px 0}
.lede {font-size:17px; line-height:1.32}
small,.note {font-size:13px; color:#476273; line-height:1.38}
table {border-collapse:collapse; width:100%; font-size:13.7px; line-height:1.26; margin:8px 0; font-variant-numeric:tabular-nums;}
th,td {text-align:right; padding:5px 7px; border-bottom:1px solid #dbe3e6}
th {background:#e8f1f1; color:#175d5a; font-size:12.5px}
td:first-child,th:first-child {text-align:left}
tr:last-child td {border-bottom:1.4px solid #93afb5}
strong,b {color:#123e50}
aside {margin:12px 0; padding:10px 14px; background:#edf6f3; border-left:4px solid #198576}
section:nth-child(2),section:nth-child(3) {font-size:14.2px;line-height:1.32}
section:nth-child(2) h2,section:nth-child(3) h2 {margin:12px 0 4px}
img {width:100%;display:block; margin:0 auto}
figcaption {font-size:13px;color:#415d6c;line-height:1.35;margin-top:6px}
.compact h2 {margin:13px 0 4px}
.compact table {margin:5px 0}
.compact p {margin:6px 0}
"""
pages = []


def page(tag, body, style=""):
    n = len(pages) + 1
    pages.append(
        f'<section class="{style}"><header><span>Topanga &nbsp; / &nbsp; {tag}</span><span>WEPP-Forest &nbsp; 261220</span></header>{body}<footer><span>1980–2024 &nbsp; / &nbsp; Hillslope mutation study</span><span>20 Dec 2026 &nbsp; · &nbsp; {n:02}</span></footer></section>'
    )


def table(headers, rows):
    head = "".join(f"<th>{v}</th>" for v in headers)
    text = "".join(
        "<tr>" + "".join(f"<td>{v}</td>" for v in row) + "</tr>" for row in rows
    )
    return f"<table><thead><tr>{head}</tr></thead><tbody>{text}</tbody></table>"


def row(v, m, g="all"):
    return df.loc[(v, m, g)]


def overall():
    rows = []
    for m, label in names.items():
        s = row("261220", m)
        rows.append(
            [
                label,
                f"{s.eligible:,.0f}",
                f"{s.incongruent:,.0f}",
                f"{s.percent:.2f}%",
                f"{s.ties:,.0f}",
                f"{s.non_tie_percent:.2f}%",
                f"{s.beyond_2x:.0f} / {s.beyond_5x:.0f}",
            ]
        )
    return table(
        ["Response", "Eligible", "Flagged", "Rate", "Ties", "Excl. ties", ">2× / >5×"],
        rows,
    )


def transitions(v):
    rows = []
    for m, label in names.items():
        s = row(v, m)
        rows.append(
            [
                label,
                f"{s.common:,.0f}",
                f"{s.prior_common_pct:.2f}%",
                f"{s.current_common_pct:.2f}%",
                f"{s.delta_pp:+.2f}",
                f"{s.became_incongruent:,.0f}",
                f"{s.became_inverse:,.0f}",
            ]
        )
    return table(
        ["Response", "Shared", v, "261220", "Δ pp", "New flags", "Cleared"], rows
    )


def magnitude_pair(metric, group="all"):
    return [shared_weights.loc[metric, group, v] for v in ("261210", "261220")]


def weighted_rates(metric, group="all"):
    return " → ".join(
        f"{r.weighted_pct:.2f}%" if r.weighted_pct >= 0.01 else "&lt;0.01%"
        for r in magnitude_pair(metric, group)
    )


def magnitudes():
    rows = []
    for m, unit in zip(names, ["mm", "mm/h", "kg/m"]):
        prior, current = magnitude_pair(m)
        rows.append(
            [
                f"{names[m]} ({unit})",
                f"{prior.mean_incongruent_per_pair:.6f}",
                f"{current.mean_incongruent_per_pair:.6f}",
                f"{100 * (current.mean_incongruent_per_pair / prior.mean_incongruent_per_pair - 1):.1f}%",
                f"{current.top10_contribution_pct:.2f}%",
                f"{current.absolute_only_contribution_pct:.2f}%",
                f"{current.review_contribution_pct:.2f}%",
            ]
        )
    return table(
        ["Response", "261210", "261220", "Change", "Top 10", "Abs. only", "Review"],
        rows,
    )


def breakdown(m):
    rows = []
    for key, label in [
        ("undisturbed-cover", "Unburned · cover"),
        ("burned-cover", "Burned · cover"),
        ("undisturbed-ksat", "Unburned · Ksat"),
        ("burned-ksat", "Burned · Ksat"),
    ]:
        s = row("261220", m, key)
        prev = row("261210", m, key)
        rows.append(
            [
                label,
                f"{s.eligible:,.0f}",
                f"{s.incongruent:,.0f}",
                f"{s.percent:.2f}%",
                f"{prev.common:,.0f}",
                f"{prev.prior_common_pct:.2f}% → {prev.current_common_pct:.2f}%",
                weighted_rates(m, key),
            ]
        )
    return table(
        [
            "Scenario and input",
            "Eligible",
            "Flagged",
            "Rate",
            "Shared",
            "Flag rate",
            "Weighted share",
        ],
        rows,
    )


def plot(m, fn, title, caption, text):
    s = counts.loc[m]
    page(
        names[m],
        f"""<h1>{title}</h1>
    <img src="figures/{fn}.png" alt="{names[m]} under each mutation versus its control on log scales, by burn scenario">
    <figcaption><b>{int(s.n):,} eligible pairs.</b> {int(s.outside_2x)} outside the twofold guides, {int(s.outside_5x)} outside the fivefold guides and {int(s.outside_axis_limits)} outside the axes. {caption}</figcaption>
    <h2>Directional incongruence by input</h2>{breakdown(m)}
    <p class="note">Eligible, flagged and rate refer to 261220. Both arrows compare <b>261210 → 261220</b> on shared pairs. The weighted share measures the fraction of absolute change in the unexpected direction (page 8).</p>{text}""",
        "compact",
    )


def history():
    rows = []
    for v, label in [
        ("260430", "260430 · April source"),
        ("August", "August census"),
        ("261010", "261010"),
        ("261210", "261210 · Fortran"),
        ("Pre-port", "Pre-port · b96bfced2"),
        ("Forest", "14 Dec · Fortran 23918d27f"),
        ("Rust", "14 Dec · Rust c1cb58f"),
        ("261220", "261219 builds and 261220"),
    ]:
        cells = [label]
        for m in names:
            if (v, m, "all") in df.index:
                s = row(v, m)
                cells.append(f"{s.percent:.2f}% &nbsp; / &nbsp; {s.eligible:,.0f}")
            else:
                cells.append("Unavailable")
        rows.append(cells)
    return table(["Study or release", "Runoff", "Peak flow", "Sediment delivery"], rows)


page(
    "Study findings",
    f"""
<h1>Topanga hillslope sensitivity</h1>
<p class="lede">On 132,342 erosion pairs shared with 261210, unexpected responses fell from 35.28% to 5.69% using unrounded sediment delivery. Those large enough for review fell from 790 to 17.</p>
<aside><b>No daily output changed from 261219.</b> All 1,368 histories matched byte for byte across WEPP-Forest 1.3.1 and the three 261219 releases (1.2.1, 1.2.2 and 1.3.0). The observed changes predate 261220. This experiment stops at the hillslope outlet.</aside>
<h2>How often did the response defy the expected direction?</h2>
<p>Increasing soil conductivity (Ksat) or ground cover is expected to reduce each response. Decreasing either is expected to raise it. The original screen flags changes in the same direction as the input <b>and exact ties</b>. Excluding ties gives the share of nonzero changes that followed the input.</p>
{overall()}
<p class="note">The last column counts ratios outside 0.5–2 and 0.2–5 in either direction, including points beyond the axes. A large response may still follow the expected direction.</p>
<h2>What changed since the 261210 Fortran release?</h2>
{transitions("261210")}
<p class="note">Each row uses only trial dates eligible in both releases. Δ pp is the change in percentage points. New flags were previously inverse responses. Cleared flags now follow the expected direction.</p>
<h2>Where the counts can mislead</h2>
<p><b>Magnitude.</b> On shared pairs, the mean unexpected change per pair fell 73% for runoff, 86% for peak flow and 94% for sediment delivery. Page 8 shows why peak flow’s unexpected share still rose.</p>
<p><b>Peak flow.</b> Of the 80,069 flags, just 3,848 changed by more than 1% of the control. The median absolute change among flagged peaks was 0.0069%. Pages 2–3 separate small changes from events worth reviewing.</p>
<p><b>Erosion.</b> Both deliveries must be positive before rounding. This restores 10,762 pairs and eliminates the printed ties. Of 10,052 flags, 31 met the daily size thresholds and 11 also met them over three days.</p>
<p><b>Interpretation.</b> Shared storms and repeated controls make these pairs dependent. The study measures model sensitivity. Observed accuracy remains untested.</p>
""",
)

page(
    "Effect size",
    f"""
<h1>Which changes warrant a closer look?</h1>
<p class="lede">Larger same-direction responses were rarer in 261220 than in 261210 for all three metrics, even for peak flow.</p>
<h2>Separate the direction test from the size of the change</h2>
<p>For review, require a change of <b>at least 5% of the control</b> and at least <b>0.1 mm</b> runoff, <b>0.1 mm/h</b> peak flow or <b>0.2 kg/m</b> delivery. The absolute floor limits large ratios on small controls. The percentage floor separates changes from a large background. The 0.2 kg/m threshold stays fixed so the precision change can be assessed separately.</p>
{
        table(
            [
                "261220 flags",
                "Ties",
                "Below both",
                "% only",
                "Absolute only",
                "Both",
                "All flags",
            ],
            [
                ["Runoff", "50", "62,192", "441", "462", "58", "63,203"],
                ["Peak flow", "19,091", "57,122", "127", "3,582", "147", "80,069"],
                [
                    "Sediment delivery",
                    "0",
                    "9,360",
                    "495",
                    "166",
                    "31",
                    "10,052",
                ],
            ],
        )
    }
<p class="note">Columns before the total are mutually exclusive. Below both means a nonzero change smaller than both floors. A change clearing only one floor can still matter for a specific application.</p>
<aside><b>What counts as noise?</b> A tie provides no directional evidence at the precision used. Very small changes are low priority for this screen. They may be real model responses. Without measured uncertainty, these analyst-selected cutoffs cannot establish numerical error, statistical significance or field impact.</aside>
<h2>Does the result depend on the cutoff?</h2>
{
        table(
            ["Screen", "Minimum change", "Runoff", "Peak flow", "Sediment"],
            [
                ["Loose", "1% + 0.01 / 0.01 / 0.1", "1,758", "3,780", "219"],
                ["Review", "5% + 0.1 / 0.1 / 0.2", "58", "147", "31"],
                ["Strict", "10% + 1 / 1 / 1", "1", "1", "0"],
            ],
        )
    }
<p class="note">Counts include all eligible 261220 pairs flagged for direction and meeting both thresholds. Absolute cutoffs follow the column order in mm, mm/h and kg/m. The two strict hits come from one trial date.</p>
<h2>Shared pairs that pass both the direction and size tests</h2>
{
        table(
            ["Comparison", "Screen", "Runoff", "Peak flow", "Sediment"],
            [
                [
                    "261210 → 261220",
                    "Loose",
                    "5,582 → 551",
                    "35,503 → 2,650",
                    "3,121 → 127",
                ],
                ["261210 → 261220", "Review", "100 → 15", "1,292 → 98", "790 → 17"],
                ["261210 → 261220", "Strict", "0 → 0", "915 → 0", "238 → 0"],
                [
                    "14 Dec Rust → 261220",
                    "Review",
                    "113 → 26",
                    "1,221 → 103",
                    "776 → 10",
                ],
            ],
        )
    }
<p>On 195,180 peak pairs shared with 261210, the number of direction flags rose by 14,874. Ties rose from 5 to 15,898, more than accounting for that increase. Same-direction changes fell from 50,047 to 49,028. Those clearing the review thresholds fell by 92.4%.</p>
""",
)

page(
    "Event checks",
    f"""
<h1>Which signals persist across days?</h1>
<p class="lede">Of 236 daily flags that cleared both review thresholds, 103 also cleared them over three days. These represent 86 distinct trial–date pairs.</p>
<p>For each candidate, include the day before and the day after. Apply the same direction and size tests to total runoff, maximum hourly peak and total delivered sediment across the three days. This checks whether a nearby peak or a shift in timing changes the result.</p>
{
        table(
            [
                "Response",
                "Daily candidates",
                "Hills retained",
                "Both windows",
                "Distinct dates",
            ],
            [
                ["Runoff", "58", "18", "21", "19"],
                ["Peak flow", "147", "46", "71", "30"],
                ["Sediment delivery", "31", "5", "11", "4"],
            ],
        )
    }
<p class="note">The check uses 219 verified daily histories. Overlapping windows can describe the same storm. A fixed window cannot establish storm independence.</p>
<h2>One large daily peak vanished at the longer scale</h2>
<p><b>Unburned Hill 31, 10 January 1980.</b> Raising cover by 0.01 produced the only two strict flags. The runoff difference remained substantial over three days. The largest peak occurred on 11 January in both runs, leaving the three-day peak effectively unchanged.</p>
{
        table(
            ["Measure", "Control", "Cover +0.01", "Change"],
            [
                ["10 Jan runoff (mm)", "2.950", "4.243", "+43.82%"],
                ["9–11 Jan runoff (mm)", "23.105", "24.735", "+7.06%"],
                ["10 Jan peak (mm/h)", "2.950", "4.243", "+43.82%"],
                ["9–11 Jan peak (mm/h)", "5.871", "5.868", "−0.05%"],
            ],
        )
    }
<p class="note">Both 261210 runs had zero flow on 10 January. The shared-pair comparison therefore omits this case. It occurred ten days into the simulation and merits an initial-state check before generalizing.</p>
<h2>Three cases that retained their direction and size</h2>
<p><b>Unburned Hill 67, 28 January 2021.</b> Decreasing cover by 0.01 reduced runoff from 6.287 to 5.526 mm and the peak from 5.233 to 4.594 mm/h. Both changes exceeded 12%.</p>
<p><b>Burned Hill 18, 17 March 1982.</b> Reducing Ksat by 1% lowered the peak from 6.912 to 6.101 mm/h (−11.73%). Burned Ksat trials account for 48 of 71 persistent peak flags.</p>
<p><b>Burned Hill 23, 23 February 1998.</b> Raising Ksat by 1% increased delivery from 2.349 to 2.807 kg/m (+19.52%). All 11 persistent sediment flags came from burned Ksat trials.</p>
<aside><b>Where to investigate first.</b> Inspect return flow and prior soil water on burned Ksat trials. Surface return occurred in 146 of the 147 daily peak candidates and all 31 sediment candidates. This association alone cannot identify a mechanism.</aside>
""",
)

plot(
    "runoff_mm",
    "runoff",
    "Runoff flags fell most on unburned hills",
    "Only 11 of the 96 twofold responses were flagged. Both panels use logarithmic axes.",
    """<p>Compared with 261210, the flag rate fell by 39.72 percentage points on shared unburned cover pairs and 2.76 points for burned cover. Across both scenarios the shared Ksat rate rose from 1.52% to 2.05%.</p>
     <p>The unexpected share of runoff change fell from 25.50% to 12.29% overall. It rose for Ksat in both scenarios. Of 261 prior and 29 current twofold responses, 57 and three were unexpected.</p>""",
)

plot(
    "peak_mm_h",
    "peakflow",
    "More peak flags, fewer large changes",
    "The single extreme lies below the plot. On burned Hill 31, 3 May 2003, increasing Ksat by 1% lowered peak flow from 0.414 to 0.00879 mm/h.",
    """<p>Compared with 261210, the flag rate on shared cover pairs rose 31.25 percentage points on burned hills and fell 20.52 points on unburned hills. The largest Ksat increase was on burned hills.</p>
     <p>The unexpected share of peak change rose from 23.93% to 28.63%, even as twofold responses fell from 777 to one. Of those, 298 were unexpected in 261210 and none in 261220.</p>""",
)

plot(
    "sediment_kg_m",
    "erosion",
    "Erosion from unrounded event pairs",
    "Sediment delivery is the mass leaving the hillslope per metre of width. Both axes use the original positive values on logarithmic scales.",
    """<p>Compared with 261210, the flag rate fell in all four groups. The largest drop was for unburned Ksat changes, down 53.09 percentage points. On 132,342 shared pairs, twofold responses fell from 1,672 to 290.</p>
     <p>The unexpected share of sediment change fell from 20.99% to 1.53%. Ksat accounted for 9,752 of 10,052 current flags. All 31 daily review candidates came from burned Ksat cases across 14 hills and 10 dates.</p>""",
)

page(
    "Sediment precision",
    """
<h1>Large ratios can hide tiny differences</h1>
<p class="lede">All 194 fivefold changes came from pairs previously excluded by rounding. Of those, 17 moved in the unexpected direction. None of the 17 changed by as much as 0.043 kg/m.</p>
<img src="figures/erosion-effects.png" alt="Absolute versus relative change for 10,052 sediment flags. All 480 newly eligible flags fall below the 0.2 kg/m review threshold.">
<figcaption>Each point represents an incongruent 261220 sediment response. The shaded region requires both a 5% change and a 0.2 kg/m change. All newly eligible flags fall to its left.</figcaption>
<h2>What changed when rounding was removed?</h2>
"""
    + table(
        ["Selection and precision", "Eligible", "Ties", "Flagged", "Rate"],
        [
            [
                "Original 0.1 kg/m event report",
                "184,604",
                "126,341",
                "128,006",
                "69.34%",
            ],
            ["Same pairs, unrounded", "184,604", "0", "9,572", "5.19%"],
            ["Additional positive pairs only", "10,762", "0", "480", "4.46%"],
            ["All positive pairs, unrounded", "195,366", "0", "10,052", "5.15%"],
        ],
    )
    + """
<p class="note">The two middle rows make up the final population. The 132 control-only and 170 mutation-only positive deliveries are excluded. The largest change among the 480 additional flags was 0.0560 kg/m.</p>
<p><b>Burned Hill 10, 23 January 1997.</b> Raising cover by 0.01 raised delivery about 49-fold, from 0.00000070 to 0.00003474 kg/m. Both amounts previously printed as zero. This large ratio adds very little sediment.</p>
<p><b>Burned Hill 88, 17 January 2019.</b> Lowering Ksat by 1% reduced delivery from 9.772 to 9.009 kg/m. The 7.81% change was the largest absolute daily flag at 0.763 kg/m. Over three days the decrease was only 1.37%.</p>
""",
    "compact",
)

page(
    "Magnitude of incongruence",
    f"""
<h1>How much change was unexpected?</h1>
<p class="lede">Unexpected changes shrank for all three responses on shared pairs.</p>
<p>Weight each pair by the absolute difference between mutation and control. The <b>weighted share</b> is the sum of these differences in the unexpected direction divided by their sum over all shared pairs. Ties carry zero weight. Even small changes count.</p>
<img src="figures/magnitude-weighted.png" alt="Unexpected shares for 261210 and 261220 on shared pairs. Runoff {weighted_rates("runoff_mm")}, peak flow {weighted_rates("peak_mm_h")}, sediment delivery {weighted_rates("sediment_kg_m")}.">
<figcaption>Each bar uses its own response’s 261210 total as the reference. The last column divides the orange portion by the full bar for that release. Values are calculated before rounding.</figcaption>
<h2>Mean unexpected change per shared pair</h2>
{magnitudes()}
<p class="note">Means include zeros for ties and expected changes. The last three columns show shares of 261220’s unexpected change from the ten largest pairs, pairs reaching only the absolute threshold and pairs reaching both thresholds. The top ten can overlap either group.</p>
<aside><b>Why the peak share rose.</b> Total peak change fell 88.6%, faster than the 86.4% fall in unexpected change. Of 261220’s unexpected change, 56.77% came from 3,501 pairs that reached 0.1 mm/h but fell short of 5%. The 98 pairs meeting both thresholds contributed just 2.09%.</aside>
<p>Trials reuse controls and storms. These sums measure model sensitivity and cannot estimate watershed totals or prediction error.</p>
""",
    "compact",
)

page(
    "Comparison and methods",
    f"""
<h1>How the releases compare</h1>
<p>Each cell gives the incongruence rate including ties and the number of eligible pairs in that version. Compare rates on shared pairs below to remove changes in eligibility.</p>
{history()}
<p class="note">The August event archive covers runoff and peak flow. The December 14 rows are source comparisons. All 261219 builds produced daily output identical to 261220, so they share its row.</p>
<h2>Against the 261010 study, holding trial dates fixed</h2>
{transitions("261010")}
<p>Both the October and December Fortran comparisons show lower runoff and sediment flag rates and a higher peak rate on shared pairs. The April peak comparison goes the other way, from 36.83% to 33.54% on 193,057 shared pairs. These comparisons span multiple model changes.</p>
<h2>Design and verification</h2>
<p><b>Inputs.</b> Topanga uses 140 single-element hillslopes under burned and unburned conditions. Each mutation changes one parameter for 45 years. The 280 controls support 560 first-horizon Ksat trials (±1%) and 528 paired interrill and rill cover trials (±0.01). Another 32 cover trials would have required clipping and were excluded.</p>
<p><b>Matching.</b> Pair by trial, hillslope, scenario, element, calendar year and day. In 261220 there were 257,784 matches, 210 control-only events and 185 mutation-only events. Leave missing events absent. Require a positive mutated value, control runoff ≥0.01 mm or control peak ≥0.36 mm/h. Use the historical hourly peak field. Require positive unrounded delivery in both runs.</p>
<p><b>Evidence.</b> The 261220 recorder matched all 22,485,816 daily rows. Five Fortran replays recorded sediment before formatting. All seven standard output files matched for every case in each replay.</p>
""",
    "compact",
)

html = f'<!doctype html><html lang="en"><meta charset="utf-8"><title>Topanga hillslope sensitivity | 261220 · Unrounded delivery</title><style>{css}</style><body>{"".join(pages)}</body></html>'
file = base / "report.html"
file.write_text(html)
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome")
    tab = browser.new_page()
    tab.goto(file.as_uri())
    tab.evaluate("document.fonts.ready")
    assert tab.evaluate("Array.from(document.images).every(i=>i.naturalWidth>0)")
    gaps = tab.locator("section").evaluate_all(
        "els=>els.map(e=>e.lastChild.getBoundingClientRect().top-e.lastElementChild.previousElementSibling.getBoundingClientRect().bottom)"
    )
    print("Clearance above footers", gaps)
    tab.pdf(
        path=str(base / "topanga-261220.pdf"),
        print_background=True,
        prefer_css_page_size=True,
        tagged=True,
    )
    browser.close()
    assert min(gaps) > 5
