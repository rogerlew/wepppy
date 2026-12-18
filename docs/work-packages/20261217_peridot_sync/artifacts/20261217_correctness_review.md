# Peridot release verification

## Scope and result

The old runbook copied three binaries and skipped the July connectivity executable. The new installer rebuilds every path the runner uses. The test compares those paths, versions and SHA-256 hashes and rejects a stale source, changed lock, missing binary and damaged executable. The locked Rust Bieger regression passed at [Peridot main](peridot-integration.json). The new producer workflow [detected the missing manifest](https://github.com/wepp-in-the-woods/peridot/actions/runs/50193437914/attempts/1) on WEPPpy master before integration.

WEPPpy acc3d59b99287a3a35136c7c8da7202f1e796abb passed the exact public main and clean source checks. WEPPcloud, RQ engine and the regular, batch and fork/archive workers verified the [release manifest](../../../../wepppy/topo/peridot/release.json). The [WEPPcloud](weppcloud.json) and [worker](rq-worker.json) smoke tests ran all four executables on disposable inputs and agreed. The amiss-polyhedron outlet area was 2,084,400 m² and the slope file reported 1.7 m. All 17 subfields reached channels, with 145 direct outlet cells.

## Limits and recovery

The broader topology run stopped after 142 passes and four skips at test_segmented_multiple_ofe_preserves_exact_endpoint_when_preceding_point_rounds_to_it. The unmodified b6a961009 checkout reproduced the same 0.1 versus 0.7 slope error without invoking Peridot. The full suite could not start because the browser dependency tree differed from the lock, the GeoParquet parser or its provenance was missing, and comrak was unavailable. No changes to those components or model equations are part of this release.

Restore the prior WEPPpy binary set as a unit if needed. No historical projects were regenerated. Production rollout remains separate.
