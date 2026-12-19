"""Exercise only the local design, public example and disposable Bootstrap repository."""
import argparse
import json
import math
import os
import re
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import tomllib

import toml
from jinja2 import Environment, FileSystemLoader

from playwright.sync_api import sync_playwright
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))
from wepp_runner.forest_release import verify_pair
from wepp_runner.wepp_binary_capabilities import read_binary_capabilities


def preview(folder, chromium, screenshot):
    catalog = json.loads((HERE / "examples.json").read_text())
    templates = ROOT / "wepppy/weppcloud/templates"
    env = Environment(loader=FileSystemLoader([HERE, templates]), autoescape=True)
    html = env.get_template("control.j2").render(
        examples=catalog, soil_ids={"As", "Cd", "Cr", "Cu", "Fe", "Mn", "Ni", "Pb", "Zn"})
    output = HERE / "control.html"
    output.write_text("\n".join(line.rstrip() for line in html.splitlines() if line.strip()) + "\n")
    with sync_playwright() as engine:
        browser = engine.chromium.launch(executable_path=chromium)
        page = browser.new_page(viewport={"width": 910, "height": 540})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("requestfailed", lambda request: errors.append(request.url))
        page.goto(output.as_uri())
        page.set_default_timeout(3000)
        enabled, add = page.locator("#checkbox_run_pollutants"), page.locator("#add")
        rows = page.locator(".scenario-item")
        assert not enabled.is_checked() and not rows.count()
        assert not page.locator("select, pre, a[download]").count()
        title = page.locator(".wc-collapse__title").bounding_box()
        box = enabled.bounding_box()
        print("title", title, "checkbox", box)
        assert box["y"] > title["y"] + title["height"] and box["x"] == title["x"]
        enabled.check()
        assert not enabled.evaluate("node => node.checkValidity()")
        enabled.uncheck()

        def choose(key):
            add.click()
            rows.last.locator("select").select_option(key)

        def save(file):
            assert enabled.is_checked() and page.locator("form").evaluate("form => form.checkValidity()")
            values = rows.evaluate_all("""rows => rows.map(row => Object.fromEntries(
                Array.from(row.querySelectorAll('[data-field]'), field =>
                  [field.dataset.field, field.type === 'number' ? field.valueAsNumber : field.value.trim()])))""")
            panel = folder / file
            panel.write_text(toml.dumps(dict(schema="wepp-forest-pollutants-v1", constituent=values)))
            return panel

        help_text = page.locator("#wepp_pollutants_options .wc-text-muted").inner_text()
        assert "independently as a tracer" in help_text and "biogeochemical reactions" in help_text
        choose("TP")
        assert not page.is_visible("#phosphate-note") and not page.is_visible("#soil-note")
        page.locator("summary").focus()
        page.evaluate("document.activeElement.blur()")
        if screenshot:
            page.screenshot(path=screenshot, full_page=True, animations="disabled")
            image = Path(screenshot)
            page.set_viewport_size({"width": 360, "height": 740})
            page.screenshot(path=image.with_name(image.stem + "-mobile.png"), full_page=True)
            page.set_viewport_size({"width": 910, "height": 540})
        themes = (templates.parent / "static/css/themes/all-themes.css").read_text()
        colors = set()
        theme_names = sorted(set(re.findall(r':root\[data-theme="([^"]+)"\]', themes)))
        for theme in theme_names:
            colors.add(page.evaluate("""theme => {
                document.documentElement.dataset.theme = theme;
                return getComputedStyle(document.querySelector('.scenario-item')).backgroundColor;
            }""", theme))
            if theme == "onedark" and screenshot:
                image = Path(screenshot)
                page.screenshot(path=image.with_name(image.stem + "-dark.png"),
                                full_page=True, animations="disabled")
        print("Themes checked", len(theme_names), "distinct row colors", len(colors))
        assert len(colors) > 1
        page.evaluate("delete document.documentElement.dataset.theme")
        choose("NO3_N")
        enabled.check()
        panel = save("p1.pollutants.toml")
        first = rows.first.locator('[data-field="surface_mg_l"]')
        first.fill("-1")
        assert not first.evaluate("node => node.checkValidity()")
        enabled.uncheck()
        assert page.locator("form").evaluate("form => form.checkValidity()")
        enabled.check()
        first.fill("0")
        assert first.evaluate("node => node.checkValidity()")
        rows.first.locator("select").select_option("NO3_N")
        assert not page.locator("form").evaluate("form => form.checkValidity()")
        rows.first.locator("select").select_option("TP")
        assert first.input_value() == "0"
        first.fill("0.003")
        choose("custom")
        custom = rows.last
        name = 'Test "as Zn" <example>'
        custom.locator('[data-field="name"]').fill(name)
        for field in custom.locator('input[type="number"]').all():
            field.fill("0")
        identity = custom.locator('[data-field="id"]')
        identity.fill("TP")
        assert not page.locator("form").evaluate("form => form.checkValidity()")
        identity.fill("test")
        assert tomllib.loads(save("custom.toml").read_text())["constituent"][-1]["name"] == name
        assert not page.locator("example").count()
        for width in (360, 640, 641, 768, 769, 910):
            page.set_viewport_size({"width": width, "height": 760})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
            box = enabled.bounding_box()
            label = page.locator(".wc-choice__label").bounding_box()
            assert box["x"] == page.locator(".wc-collapse__title").bounding_box()["x"]
            assert label["x"] > box["x"] and label["y"] <= box["y"] < label["y"] + label["height"]
        custom.locator("button").click()
        assert rows.count() == 2
        for key in list(catalog)[2:]:
            choose(key)
        assert page.is_visible("#phosphate-note") and page.is_visible("#soil-note")
        full = save("all.toml")
        records = tomllib.loads(full.read_text())["constituent"]
        assert [r["id"] for r in records] == list(catalog)
        for row in records:
            assert [row[k] for k in ("name", "surface_mg_l", "lateral_mg_l",
                                     "baseflow_mg_l", "sediment_mg_kg")] == catalog[row["id"]]
        enabled.uncheck()
        assert not rows.locator('input[type="checkbox"]').count()
        for row in (rows.first, rows.last):
            row.get_by_role("button", name="Remove").click()
        assert not page.is_visible("#phosphate-note")
        assert rows.count() == len(catalog) - 2 and not errors, errors
        browser.close()
        return panel, full


def bootstrap(folder, panel):
    repo = folder / "project"
    repo.mkdir()
    env = dict(os.environ, PYTHONPATH=str(ROOT), HTTP_X_AUTH_USER="preview@example.org",
               PYTHONDONTWRITEBYTECODE="1", GIT_CONFIG_GLOBAL=os.devnull)

    def git(*args, check=True):
        return subprocess.run(["git", *args], cwd=repo, env=env, check=check,
                              capture_output=True, text=True)

    git("init", "-b", "main")
    git("config", "user.name", "Preview")
    git("config", "user.email", "preview@example.org")
    runs = repo / "wepp/runs"
    runs.mkdir(parents=True)
    control = runs / "p1.run.toml"
    control.write_text('[inputs]\npollutants = "p1.pollutants.toml"\n')
    staged = runs / panel.name
    shutil.copyfile(panel, staged)
    git("add", "wepp")
    git("commit", "-m", "Disposable prepared inputs")
    dest = folder / "remote.git"
    git("clone", "--bare", str(repo), str(dest))
    hook = dest / "hooks/pre-receive"
    hook.write_text("#!/bin/sh\nexec " + shlex.quote(sys.executable) +
                    " -B -m wepppy.weppcloud.bootstrap.pre_receive\n")
    hook.chmod(0o755)
    staged.write_text(staged.read_text().replace("0.003", "0.006"))
    assert staged.read_bytes() != panel.read_bytes()
    git("commit", "-am", "Change a concentration")
    result = git("push", str(dest), "main", check=False)
    assert result.returncode == 0, result.stderr
    control.write_text("[inputs]\n")
    git("commit", "-am", "Try to change protected run file")
    result = git("push", str(dest), "main", check=False)
    assert result.returncode and "read-only" in result.stderr, result.stderr
    print("Bootstrap accepted coefficient change and rejected control change")
    return staged


def spatial_edit(deck, watershed, hill, edited):
    # Copy the reference hill to the side of the same reach. The disposable
    # Git edit changes just the surface TP concentration for that second hill.
    control = (deck / "p1.run.toml").read_text()
    (deck / "p2.run.toml").write_text(control.replace("hillslope_id = 1", "hillslope_id = 2")
                                     .replace("H1.hbp", "H2.hbp").replace("p1.pollutants", "p2.pollutants"))
    (deck / "pw0.str").write_text("99.1\n2 2 0 1 0 0 0 0 0 0\n")
    (deck / "chan.inp").write_text("1 600\n0\n1\n3\n")  # Channel ID follows the two hills.
    with (deck / "pw0.run.toml").open("a") as stream:
        stream.write('\n[[inputs.hillslopes_block]]\nhillslope_id = 2\npass_file = "output/H2.hbp"\n')
    prior = None
    for case in ("original", "edited", "renamed"):
        if case == "renamed":
            for name in ("p1.pollutants.toml", "p2.pollutants.toml"):
                path = deck / name
                path.write_text(path.read_text().replace("Total phosphorus as P", "Test P"))
        else:
            shutil.copyfile(edited if case == "edited" else deck / "p1.pollutants.toml",
                            deck / "p2.pollutants.toml")
        subprocess.run([hill, "hillslopes", "output", "p1.run.toml", "p2.run.toml"], cwd=deck, check=True)
        subprocess.run([watershed, "watershed", "pw0.run.toml", "output"], cwd=deck, check=True)
        tables = deck / "output/interchange"
        hills = pq.read_table(tables / "pollutant.hill.parquet").to_pylist()
        rows = {r["wepp_id"]: r["surface_kg"] for r in hills if r["constituent_id"] == "TP"}
        assert rows[1] > 0 and math.isclose(rows[2], rows[1] * (1 if case == "original" else 2))
        days = pq.read_table(tables / "pollutant.outlet.parquet").to_pylist()
        tp = math.fsum(d["dissolved_kg"] for d in days if d["constituent_id"] == "TP")
        receipt = (tables / "H.reporting.json").read_bytes()
        hbp = (deck / "output/H2.hbp").read_bytes()
        print(case, "TP surface kg", rows, "outlet dissolved kg", tp)
        if prior:
            assert prior[0] == receipt and prior[1] != hbp
            assert (tp > prior[2]) if case == "edited" else (tp == prior[2])
        prior = receipt, hbp, tp
        (deck / "output").rename(deck / ("spatial-" + case))


def contrast_replay(deck, watershed, hill):
    # Two identical global panels. Change slope only to make source selection
    # observable without adding another management or climate fixture.
    slope = (deck / "../delicate-game/p1.slp").read_text()
    (deck / "alternative.slp").write_text(slope.replace("1.0000, 0.0742", "1.0000, 0.2000"))
    controls = [(deck / f"p{i}.run.toml").read_text() for i in (1, 2)]
    for i in (1, 2):
        (deck / f"p{i}.pollutants.toml").write_bytes((deck / "pollutants.toml").read_bytes())
    for source, changed in (("scenario", {1, 2}), ("reference", {2})):
        for i, text in enumerate(controls, 1):
            if i in changed:
                text = text.replace("../delicate-game/p1.slp", "alternative.slp")
            (deck / f"p{i}.run.toml").write_text(text)
        subprocess.run([hill, "hillslopes", "output", "p1.run.toml", "p2.run.toml"], cwd=deck, check=True)
        subprocess.run([watershed, "watershed", "pw0.run.toml", "output"], cwd=deck, check=True)
        (deck / "output").rename(deck / source)

    sources = {1: "spatial-original", 2: "scenario"}
    control = (deck / "pw0.run.toml").read_text()
    expected = []
    for i, source in sources.items():
        name = f"H{i}.hbp"
        control = control.replace(f"output/{name}", f"{source}/{name}")
        assert (deck / source / name).read_bytes() == (deck / "reference" / name).read_bytes()
        other = "scenario" if i == 1 else "spatial-original"
        assert (deck / other / name).read_bytes() != (deck / source / name).read_bytes()
        rows = pq.read_table(deck / source / "interchange/pollutant.hill.parquet").to_pylist()
        expected.extend(r for r in rows if r["wepp_id"] == i)
    (deck / "contrast.run.toml").write_text(control)
    subprocess.run([watershed, "watershed", "contrast.run.toml", "contrast"], cwd=deck, check=True)
    tables = deck / "contrast/interchange"
    reference = deck / "reference/interchange"
    assert not (tables / "pollutant.hill.parquet").exists()
    key = lambda r: (r["year"], r["wepp_id"], r["constituent_id"])
    assert sorted(expected, key=key) == sorted(pq.read_table(reference / "pollutant.hill.parquet").to_pylist(), key=key)
    for name in ("pollutant.channel.parquet", "pollutant.outlet.parquet"):
        actual = pq.read_table(tables / name)
        assert actual.equals(pq.read_table(reference / name))
        print("Mixed passes match reference:", name, len(actual), "rows")
    print("Selected source hill rows match reference:", len(expected))


def check_day(row):
    assert math.isclose(row["total_kg"], row["dissolved_kg"] + row["particulate_kg"])
    for part in ("total", "dissolved"):
        mass = row[part + "_kg"]
        value = row[part + "_mg_l"]
        if row["discharge_m3"] == 0:
            assert value is None and mass == 0
        else:
            assert math.isclose(value, 1000 * mass / row["discharge_m3"])


def two_year_report(deck, watershed, hill, ids):
    # Same New Year storm as the 1.3.0 pollutant replay, with a leap day.
    climate = deck / "p1.cli"
    lines = climate.read_text().splitlines()
    weather = lines[:15]
    weather[4] = "40.27 -105.83 2554 40 2000 2"
    for year in (2000, 2001):
        for line in lines[15:]:
            day, month = line.split()[:2]
            weather.append(f"{day} {month} {year} 0 0 0 0 11 1 180 2 170 -2")
            if year == 2000 and (day, month) == ("28", "2"):
                weather.append("29 2 2000 0 0 0 0 11 1 180 2 170 -2")
    climate.write_text("\n".join(weather) + "\n")
    for name in ("p1.run.toml", "pw0.run.toml"):
        path = deck / name
        path.write_text(path.read_text().replace("years = 1", "years = 2"))
    with (deck / "p1.run.toml").open("a") as stream:
        stream.write("\n[[inputs.rain_events]]\nstart_day = 366\nstart_s = 84600\n"
                     "duration_s = 3600\ndepth_mm = 80\n")
    (deck / "output").rename(deck / "single-year")
    subprocess.run([hill, "hillslopes", "output", "p1.run.toml"], cwd=deck, check=True)
    subprocess.run([watershed, "watershed", "pw0.run.toml", "output"], cwd=deck, check=True)
    tables = deck / "output/interchange"
    days = pq.read_table(tables / "pollutant.outlet.parquet").to_pylist()
    annual = pq.read_table(tables / "pollutant.channel.parquet").to_pylist()
    assert len(days) == 731 * len(ids) and len(annual) == 2 * len(ids)
    print("Two years", len(days), "daily rows", len(annual), "annual channel rows")
    for day in days:
        check_day(day)
    for key in ids:
        opening = 0
        for channel in sorted((r for r in annual if r["constituent_id"] == key), key=lambda r: r["year"]):
            ending = channel["hillslope_sediment_end_kg"]
            assert math.isclose(ending - opening, channel["hillslope_sediment_change_kg"])
            opening = ending
        rows = [d for d in days if d["constituent_id"] == key]
        totals = []
        for field in ("dissolved_kg", "particulate_kg", "total_kg"):
            years = []
            for year, length in ((2000, 366), (2001, 365)):
                daily = [d for d in rows if d["year"] == year]
                assert sorted(d["julian"] for d in daily) == list(range(1, length + 1))
                load = math.fsum(d[field] for d in daily)
                channel, = [r for r in annual if r["constituent_id"] == key and r["year"] == year]
                assert math.isclose(load, channel[field])
                assert math.isclose(math.fsum(d["discharge_m3"] for d in daily), channel["discharge_m3"])
                years.append(load)
            totals.append(math.fsum(years))
        if key in ("TP", "NO3_N"):
            print(key, "annual averages", [x / 2 for x in totals], "period totals", totals)


def replay(folder, source, panel, full):
    watershed, hill = verify_pair(ROOT / "wepp_runner/bin")
    print("Selection API", read_binary_capabilities(str(watershed), str(hill)))
    for binary in (watershed, hill):
        data = json.loads(Path(str(binary) + ".json").read_text())
        assert data["source_commit"] == "e4f806c7d790bd99fc71e43e85ade665824242ae"
        f = data["features"]
        assert f["pollutants_supported"] is True and f["phosphorus_txt_supported"] is False
        assert type(f["pollutants_version"]) is int and f["pollutants_version"] == 1
        assert f["pollutants_hbp_schema"] == "2.3"
    for item in ("examples/run-files", "examples/delicate-game", "tests/fixtures/channel-runon"):
        shutil.copytree(source / item, folder / item, ignore=shutil.ignore_patterns("output"))
    deck = folder / "examples/run-files"
    assert tomllib.loads(panel.read_text()) == tomllib.loads((deck / "pollutants.toml").read_text())
    shutil.copyfile(panel, deck / panel.name)
    control = deck / "p1.run.toml"
    for minor in (2, 3):
        if minor == 3:
            (deck / "output").rename(deck / "original")
            control.write_text(control.read_text().replace(
                "[inputs]", '[inputs]\npollutants = "p1.pollutants.toml"'))
        subprocess.run([hill, "hillslopes", "output", "p1.run.toml"], cwd=deck, check=True)
        subprocess.run([watershed, "watershed", "pw0.run.toml", "output"], cwd=deck, check=True)
        data = (deck / "output/H1.hbp").read_bytes()
        assert data[:12] == b"WFPHBP01" + bytes((2, 0, minor, 0))
        tables = {p.name: pq.read_table(p) for p in (deck / "output/interchange").glob("pollutant.*")}
        print(f"HBP 2.{minor}", len(data), {k: len(v) for k, v in tables.items()})
        if minor == 2:
            assert not tables
            continue
        assert {k: len(v) for k, v in tables.items()} == {
            "pollutant.hill.parquet": 2, "pollutant.channel.parquet": 2, "pollutant.outlet.parquet": 730}
        days = tables["pollutant.outlet.parquet"].to_pylist()
        for row in tables["pollutant.channel.parquet"].to_pylist():
            subset = [d for d in days if d["constituent_id"] == row["constituent_id"]]
            assert len(subset) == 365
            assert any(d["discharge_m3"] == 0 and d["total_mg_l"] is None for d in subset)
            for key in ("dissolved_kg", "particulate_kg", "total_kg"):
                assert math.isclose(math.fsum(d[key] for d in subset), row[key])
            print(row["constituent_id"], row["dissolved_kg"], row["particulate_kg"], row["total_kg"])

    (deck / "output").rename(deck / "pair")
    edited = bootstrap(folder, panel)
    second = folder / "examples/spatial"
    shutil.copytree(deck, second, ignore=shutil.ignore_patterns("original", "pair"))
    spatial_edit(second, watershed, hill, edited)
    contrast_replay(second, watershed, hill)
    shutil.copyfile(full, deck / panel.name)
    records = tomllib.loads(full.read_text())["constituent"]
    ids = {r["id"] for r in records}
    assert len(ids) == len(records) == 19
    subprocess.run([hill, "hillslopes", "output", "p1.run.toml"], cwd=deck, check=True)
    subprocess.run([watershed, "watershed", "pw0.run.toml", "output"], cwd=deck, check=True)
    data = (deck / "output/H1.hbp").read_bytes()
    assert data[:12] == b"WFPHBP01" + bytes((2, 0, 3, 0))
    tables = deck / "output/interchange"
    hills = pq.read_table(tables / "pollutant.hill.parquet").to_pylist()
    channels = pq.read_table(tables / "pollutant.channel.parquet").to_pylist()
    days = pq.read_table(tables / "pollutant.outlet.parquet").to_pylist()
    print("Full panel HBP 2.3", len(data), "bytes, rows", len(hills), len(channels), len(days))
    assert len(hills) == len(channels) == len(ids) and len(days) == len(ids) * 365
    # Adding phosphate and the other examples must leave both original tracers unchanged.
    for level, table in (("hill", hills), ("channel", channels), ("outlet", days)):
        assert {r["constituent_id"] for r in table} == ids
        original = pq.read_table(deck / "pair/interchange" / f"pollutant.{level}.parquet").to_pylist()
        retained = [r for r in table if r["constituent_id"] in {"TP", "NO3_N"}]
        assert retained == original, level
        print("Unchanged TP and nitrate rows after adding 17 tracers:", level, len(retained))
    for key in ("discharge_m3", "hillslope_sediment_end_kg", "hillslope_sediment_change_kg"):
        assert len({c[key] for c in channels}) == 1
    # All constituents see the same exported water and sediment. Scale each pathway
    # independently against the reference run, including the excluded paths.
    reference, = [r for r in pq.read_table(deck / "pair/interchange/pollutant.hill.parquet").to_pylist()
                  if r["constituent_id"] == "TP"]
    tp, = [r for r in records if r["id"] == "TP"]
    for record in records:
        key = record["id"]
        row, = [r for r in hills if r["constituent_id"] == key]
        for flux, coefficient in (("surface_kg", "surface_mg_l"), ("lateral_kg", "lateral_mg_l"),
                                  ("baseflow_kg", "baseflow_mg_l"), ("particulate_kg", "sediment_mg_kg")):
            assert math.isclose(row[flux], reference[flux] * record[coefficient] / tp[coefficient])
        channel, = [r for r in channels if r["constituent_id"] == key]
        subset = [d for d in days if d["constituent_id"] == key]
        assert sorted(d["julian"] for d in subset) == list(range(1, 366))
        for day in subset:
            check_day(day)
        for field in ("dissolved_kg", "particulate_kg", "total_kg"):
            assert math.isclose(math.fsum(d[field] for d in subset), channel[field])
    two_year_report(deck, watershed, hill, sorted(ids))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="WEPP-Forest 1.3.0 source checkout")
    parser.add_argument("--chromium")
    parser.add_argument("--screenshot")
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        example, full = preview(path, args.chromium, args.screenshot)
        replay(path, args.source, example, full)
