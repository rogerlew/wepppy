# cligen-rs 6.0.0

The first Rust software release line preserves the pinned CLIGEN 5.32.3
model. The faithful profile reproduces all twelve reference climate files
byte for byte. The reference compiler, flags, math library and source hash
are in the golden fixture harness build provenance.

Use `cligen validate inp.yaml` and `cligen run inp.yaml`. The opt-in
observed_parquet_v1 profile maps a single daily weather series with
explicit calendar, location and humidity choices to text and climate
Parquet v2. Existing PRN and continuous defaults remain unchanged.

Use `cligen capabilities --json` to inspect the exact binary. Compare the
result to the adjacent JSON metadata after verifying independent checksums.
This CLI uses YAML. The WEPPpy legacy launcher and positive K10 burn
variant require a separate integration. No Forest v2 consumption, hourly
reconstruction or production deployment is implied.

Station collections and PRISM normals are external downloads. Existing
data releases keep their original identities. The included Australian
station archive is a test fixture. The optional full local capture replays
are outside this distribution. See LICENSE, NOTICE and CREDITS.md.
