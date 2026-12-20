"""Replay the last WEPP 261210 hillslope release and check the IRS recorder."""

from study import work, cases, ref, original, stage, ThreadPoolExecutor, os, Path
from replay import forest

binary = Path("/workdir/wepppy/wepp_runner/bin/wepp_261210_hill")


def run(key):
    root = work / "legacy/cases" / key
    stage(ref, root, key, cases[key], original)
    deck = root / "runs" / ("p" + key.parts[1][1:] + ".run")
    obs = forest(work / "legacy/observer", root, deck)
    for name in obs:
        (root / "output" / name).unlink()
    plain = forest(binary, root, deck)
    assert plain == obs, (key, [k for k in obs if obs[k] != plain[k]])
    return "".join(f"{plain[k]}  {key}/{k}\n" for k in sorted(plain))


if __name__ == "__main__":
    with ThreadPoolExecutor(int(os.getenv("JOBS", "16"))) as pool:
        with (work / "legacy.sha256").open("w") as f:
            for n, listing in enumerate(pool.map(run, cases), 1):
                f.write(listing)
                if n % 100 == 0:
                    print(n, flush=True)
