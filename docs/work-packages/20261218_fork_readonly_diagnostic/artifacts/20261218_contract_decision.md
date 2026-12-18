# FORK-EROFS-01 decision, December 18, 2026

Base d2a4e4ba616e9815b6015a472effd7a3308a2ebb. The operator requested the
recommended fixes and specifically asked for the actual read-only directory
to be clear, including /geodata/weppcloud_runs. This bounded incident change
covers explanation and safe diagnostic availability. No authority assumed for
changing queues, routing, mounts, identities, access, storage policy, model
behavior, persistence schemas, deployment or retry. No automatic migration.

## Intended changes and scope

- docs/schemas/rq-response-contract.md, Read-only fork storage. In
  wepppy/rq/project_rq.py classify EROFS entering source or destination catalog
  guards or source project config guard. Use existing error, error_id and
  status channel. Persist only controlled text and re-raise the failure.
- docs/ui-docs/contracts/fork-console-contract.md, Read-only fork storage.
  In wepppy/weppcloud/static/js/fork_console.js use the existing controlBase
  controlled-error card, preserving it after polling and clearing on resubmit.
- docs/schemas/safe-traceback-contract.md, Source ownership and lifetime.
  In wepppy/observability/safe_traceback.py recognize the optional Discord
  package file bound to the null device. Apply at the shared reader so all
  owned profiles including web, default, batch, catalog and fork workers
  agree. No generic empty-file exemption.

The shared assumptions were that all worker paths were writable and that
a disabled credential was absent. The first is false on the legacy mount,
including for archives and restores. The latter operations require distinct
recovery advice and remain outside this fork message change. All consumers of
the shared disabled-token reader receive its fix. Preserve all original
exceptions, trigger and outcome handling, lock order and response shapes.
Security risk is high. Never interpolate exception text, filenames, run IDs,
custom configuration or secret values into the controlled message. Only
static canonical storage labels may be public. Existing sanitization applies
to tracebacks and publications.

## Evidence required

Exercise actual read-only access and controlled job readback, legacy and
primary storage, distinct lock roots, destination and unknown directories,
other errno values, writable success with existing options, generic failure
and resubmission. Absent, disabled, populated, empty regular and malformed
secret sources must respectively skip, skip, redact, fail closed and fail
closed. Preserve sanitization of other credentials with Discord disabled.
Use real DOM polling and confirm messages cannot render markup. See the
package and tracker for live evidence and review dispositions.

## Independent review disposition

On December 18 at 17:20 UTC the correctness reviewer approved the scope with
one medium finding. Ordinary jobstatus omits the controlled failure. Accepted.
Include wepppy/rq/job_info.py for this failed fork root only. Verify matching
error, empty details and ID across jobinfo and jobstatus, null exc_info, and
normal live sanitization. The security reviewer approved with no blockers.
Accept the requested opened-device identity check, hostile path, regular empty
file, non-Discord null device and populated token tests. Both reviews retain
existing routing, access and deployment boundaries.
Correctness reviewer confirmed the revised checkpoint at 17:21 UTC.
