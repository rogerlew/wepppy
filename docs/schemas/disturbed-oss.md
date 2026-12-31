# Disturbed OSS · local Builder qualification

31 December 2026 · Implemented for local qualification · No installed release

This is a fixed project recipe for the isolated validation application. It
uses the existing authenticated Builder description, validation and creation
routes. Normal applications have no qualification inventory. Omit the recipe
there. Do not register a loose legacy preset, allow arbitrary overrides or
accept candidate binaries through the ordinary registry. The operator
supplies the pinned R11 inventory and supported daily providers to the
qualification application outside project storage. Verify the actual
generator, both model roles, native survey builder, mapping and catalog.
Expose only supported pairs. Isolate missing or invalid dependencies, show
a reason in the qualification UI, and keep ordinary Builder usable.

The optional description key `disturbed_oss` identifies the recipe revision
and allowed providers and reconstructions. The closed alternative selections
object has exactly `preset` ("disturbed-oss"), `revision`, `provider`
("Daymet", "gridMET" or "PRISM") and `observed_reconstruction`
("daily" or "hourly"). Default the UI to normal Builder and default an
explicit OSS selection to Daily. Explain the hourly ERA5-Land air requirement
and preserve provider humidity for both. Hide unrelated controls while
selected. Require review after a change. Never silently downgrade or send
a stale selection as an ordinary project. Preserve standard authorization,
registry revision, field errors, reader and writer gates, actor reservation
and cleanup. Recheck the recipe before reservation. Its revision binds the
config sources, mapping, inventory and supported choices. Review and
creation fingerprint include recipe identity, provider and reconstruction.

Publish an ordinary flattened Builder config.cfg and manifest with the
effective pins, fixed CONUS WBT multiple-OFE Disturbed settings, versioned
disturbed-oss-v1 mapping, Forest soil producer and the paired CLIGEN
generator with observed Parquet. Use the normal fixed config token.
Preserve the selected source and reconstruction through copying and
reopening. No refresh, mutation or execution via a historical adapter.
Readmitted reruns require matching project selections and runtime identity.

Use prepared survey, management and daily source frames under the R9
contracts. Keep audit records and effective YAML, the per-OFE soils.parquet
database and climate and outlet summaries together in the verified project
generation. Expose readback and export through the paired project API.
A historical report remains identifiable when the recipe is withdrawn.
Never export fractional soils as a lossy historical profile. Fail before
publication on unclassified material or unsupported full-rock operation.
No automatic change of canopy, outcrop threshold, unverified substitute,
new weather source, queue, network request during model execution or
modification to ordinary projects, reports or database layouts.

## Fixed recipe exception and errors

Only this four-field alternative is exempt from the ordinary client axis
list in project-owned config §7.2.2 and the rq-engine agent contract. Keep
the version 2 description and request envelope, registry revision and
creation idempotency key. Resolve the station database on the server to
`cligen-stations-2015` (`2015_stations.db`), and show it in review. Use a
fixed configuration from shared defaults and the versioned recipe. Store
the resulting provider and paired identity in the flattened file and
manifest. Do not construct a fictitious combination of deployed binaries
or advertise a normal registry capability graph for it. Only the paired
adapter can consume the R11 candidates with interval-recharge HBP 3.0.

The optional descriptor contains revision and choices keyed by provider
with arrays of allowed reconstructions, or an unavailable reason. Unknown,
unsupported, missing or changed recipe fields yield the existing validation
response (400, field code invalid_selection), including stale recipe revision.
The existing stale registry conflict remains 409. Disabled writers or readers
block creation with 503. A reviewed choice is never inferred from a stale
client or an incoming URL. No dependency failure may disable normal creation.

## Qualification boundaries

Use source_kind builder and source_preset null. Retain the normal automatic
preview and summary. There is no separate manual review step. A fixed recipe
has a stored allowlist limited to the selected source, with no editable
model graph. The [executable](wepp-executable-selection-contract.md) and
[native](forest-native-contract.md) exceptions preclude switching binaries
including on withdrawal. Keep ordinary run adapters read-only for this
recipe. An isolated app binds the native catalog, map, library, both model
roles, sidecars and generator to trusted pins and checks live support at
discovery and creation. Bind provider, reconstruction and revision to the
config and manifest. Recheck them against the worker's trusted inputs at
submission, entry and publication. Refuse stale state without fallback.
Existing authorized project file access and archive boundaries apply.
No new download endpoint or public execution API is authorized.

## Project records

Authorized Browse and canonical project ZIP must preserve forest-source/
and forest-inputs/ including current, each receipt digest directory with
source, soils, weather, model and receipt.json, and attempts/ records.
Publish a working attempt before execution. Retain a safe diagnostic and
terminal state on failure or cancellation even when partial scratch files
are removed. Never treat an attempt as a completed simulation. Test an
actual rejected soil, a malformed or withdrawn project with the actual
reader and rendered include, and restored file digests.

## Forest R11 validation

Keep the same closed recipe, routes, ownership and publication contract
on an isolated instance of the full application on Forest. The approved
operator stages prepared inputs and dispatches an admitted job on the
existing private default RQ queue. Check the live project owner before
submission and at worker entry. The worker independently loads the pinned
inventory. No client sets a path, inventory, catalog, queue or worker option.
Ordinary deployments remain unregistered. Withdrawal removes the descriptor
and prevents new work while preserving existing project files.

Use the [continental producer](forest-rs-soil-producer-contract.md#continental-inventory)
and retain the source tables for each contributing map unit. Missing or
malformed survey responses fail. A completed survey with missing property
values uses the documented, auditable substitutes. The R10 image remains
paired with the old recipe. Treat changed inventory as a new review identity.

### Private Forest refresh after Blackwood

The [qualification inventory](../../wepppy/forest_r11.json) pairs both Forest
roles at `39382397` under `r13-local` with CLIGEN-RS `98ef98d6`. CLIGEN keeps
its 6.0.1 label. Check the commit, executable and sidecar hashes to identify
the corrected generator. The soil catalog and mapping are unchanged.

Use a fresh project with Builder revision
`71e614bb8bedbc917a3faef19b0a24b67bec8b444c84aa88c96b670d74025baf`.
Daily v2 and hourly v3 retain the existing humidity inputs. Both modes passed
the private queue checks. For rollback drain the private queue and restore
WEPPpy `d84c01172` with its R12 image across all four roles. The Forest-RS
package `20261229_rock_outcrop/r13_refresh` records the exact image and checks.

### Historical private Forest refresh after Cedar

The [qualification inventory](../../wepppy/forest_r11.json) paired both
Forest roles at `5c7f9717` under `r12-local`. It retains the R11 catalog,
reader, soil builder, climate generator and mapping. The R12 Builder revision
was `c0eb1f9c1ac2c76d1eb40d040ec575fed13aee483294906b76576a3274cf0348`.
Use a fresh project for this recipe. Keep the R11 application at `5c60cd34e`
and its matching image together for rollback. Drain the private queue before
switching all four roles. A saved receipt stays accessible through authorized
Browse. Recompute or read a live model report only with its matching recipe.
See the Forest-RS work package `20261229_rock_outcrop/r12_refresh` for the
Cedar replay and recovery procedure.
