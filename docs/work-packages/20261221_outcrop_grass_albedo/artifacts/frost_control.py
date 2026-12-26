"""Check the conditional PMET pathway at the Lake Tahoe contact."""

from run_study import clone, d, run

side = "neighbor"
for value in ("0.05", "0.35"):
    src = d / "hills" / f"1652136-{side}-pm-{value}"
    t = clone(src, f"1652136-{side}-frost-{value}")
    sol = t / "hill.sol"
    text = sol.read_text()
    assert text.count("\n1 0\n") == 1
    sol.write_text(text.replace("\n1 0\n", "\n1 1\n"))
    if run(t):
        raise RuntimeError(t)
