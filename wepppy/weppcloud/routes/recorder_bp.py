from __future__ import annotations

from wepppy.observability.safe_traceback import safe_text
from wepppy.observability.safe_logging import current_profile
from wepppy.observability.secret_profiles import WEB

from wepppy.weppcloud.routes._common import parse_json_payload, RequestPayloadError

from wepppy.request_payload import RequestPayloadError

from typing import Any, Dict, List

from flask import abort
from ._common import (
    Blueprint,
    Response,
    authorize_and_handle_with_exception_factory,
    json,
    jsonify,
    request,
    current_app,
    current_user,
    login_required,
    parse_request_payload,
)
from wepppy.profile_recorder import get_profile_recorder
from wepppy.nodb.core.ron import Ron

recorder_bp = Blueprint("recorder", __name__)


recorder_bp.register_error_handler(RequestPayloadError, lambda exc: (jsonify(exc.envelope()), 400))

def _normalise_events(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    events = payload.get("events")
    if isinstance(events, list):
        return [event for event in events if isinstance(event, dict)]
    return []


@recorder_bp.route("/runs/<runid>/<config>/recorder/events", methods=["POST"])
@authorize_and_handle_with_exception_factory
def recorder_events(runid: str, config: str) -> Response:
    raw_json = None if request.mimetype in {"application/x-www-form-urlencoded", "multipart/form-data"} else parse_json_payload(request)
    payload = (
        raw_json
        if isinstance(raw_json, dict)
        else parse_request_payload(request, trim_strings=False)
    )
    if not isinstance(payload, dict):
        return jsonify({"error": "Expected JSON object payload"}), 400

    if isinstance(payload.get("events"), str):
        try:
            payload["events"] = json.loads(payload["events"])
        except (TypeError, ValueError):
            return jsonify({"error": "events must be a JSON array"}), 400

    events = _normalise_events(payload)
    if not events:
        return jsonify({"error": "events must be a non-empty array"}), 400

    assembler_override = None
    try:
        ron = Ron.getInstanceFromRunID(runid, ignore_lock=True)
        if ron is not None:
            assembler_override = ron.profile_recorder_assembler_enabled
    except Exception:
        # Boundary catch: preserve contract behavior while logging unexpected failures.
        __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/weppcloud/routes/recorder_bp.py:46", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
        assembler_override = None

    automatic = current_app.config.get("PROFILE_RECORDER_ENABLED", True)
    if not automatic and assembler_override is not True:
        # A previously loaded page can still flush batches after capture is disabled.
        return Response(status=204)

    recorder = get_profile_recorder(current_app)
    for event in events:
        if automatic:
            event.setdefault("runId", runid)
        else:
            # Only the authorized URL run opted in to capture.
            event["runId"] = runid
            event.pop("run_id", None)
        event.setdefault("config", config)
        recorder.append_event(event, user=current_user, assembler_override=assembler_override)

    return Response(status=204)


@recorder_bp.route("/runs/<runid>/<config>/recorder/promote", methods=["POST"])
@login_required
@authorize_and_handle_with_exception_factory
def recorder_promote(runid: str, config: str) -> Response:
    if not current_user.has_role("PowerUser"):
        abort(403)

    payload = parse_json_payload(request)
    slug = payload.get("slug")
    capture_id = payload.get("captureId") or "stream"

    recorder = get_profile_recorder(current_app)

    try:
        result = recorder.assembler.promote_draft(
            run_id=runid,
            capture_id=capture_id,
            slug=slug,
        )
    except FileNotFoundError as exc:
        return jsonify({"error": {"message": safe_text(exc, source_profile=current_profile(WEB))}}), 404
    except Exception as exc:
        current_app.logger.exception("Failed to promote recorder draft for %s", runid)
        return jsonify({"error": {"message": safe_text(exc, source_profile=current_profile(WEB))}}), 500

    return jsonify({"profile": result})
