# WEPP-Forest channel sediment dropout and remobilization

**TB-20261215-CHANNEL-SEDIMENT · Review draft 0.1 · 15 December 2026**

The brief follows a sediment pulse through the Blackwood Creek channel network.
It compares daily WEPP with the revised exchange model, examines Yalin transport
capacity and separates streamflow calibration, sediment event performance and
mass conservation. The last page reserves the release instructions for a
qualified build. See the [release and review checklist](publication-review.md).

## Build the draft

From this directory with TeX Live and Poppler installed, run the following commands.

```bash
mkdir -p build
pdflatex -no-shell-escape -halt-on-error -interaction=nonstopmode -output-directory=build main.tex
pdflatex -no-shell-escape -halt-on-error -interaction=nonstopmode -output-directory=build main.tex
pdftotext -layout build/main.pdf build/main.txt
```

The PDF is `build/main.pdf`. All six vector figures are included here.
The draft requires no model executable, external run directory or network access to compile.

## Check the evidence

Use a local checkout of [WEPP-Forest](https://github.com/wepp-in-the-woods/wepp-forest-rs)
that contains the commit in the [draft manifest](publication-manifest.json).
The verification script reads Git objects at that revision, independent of the working tree.

```bash
python3 verify.py /path/to/wepp-forest-rs
```

The [figure script](figures.py) optionally rebuilds the charts with NumPy, pandas and
Matplotlib. Run `python3 figures.py /path/to/wepp-forest-rs` before building to regenerate
them. The [daily discharge extract](hydrographs.csv) retains three periods from the
calibration study's routed daily means in cubic meters per second. The columns give
USGS station 10336660, original forcing and precipitation multiplied by 1.15.
The plotting script checks means against the pinned water audit for the complete
comparison windows in the extract. The other figures use retained tables and equation 2.

The [authoring guide](../AUTHORING.md) describes the approval and publication process.
The release section is provisional. This draft changes no model parameters or public files.
