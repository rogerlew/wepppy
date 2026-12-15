"""Public, run-independent tools available from Interfaces."""

from flask import Blueprint, abort, current_app, jsonify, render_template, request

from wepppy.markdown_render import render_markdown

utilities_bp = Blueprint("utilities", __name__)
TOOLS = {
    "qr-code": "QR Code Generator",
    "jwt-decoder": "JWT Decoder",
    "shapefile-converter": "Shapefile Converter",
    "md-to-html": "MD to HTML",
    "channel-critical-shear": "Variable Channel Critical Shear Calculator",
}
MAX_BYTES = 1_048_576
MAX_REQUEST_BYTES = MAX_BYTES + 4096


def error(message, status):
    return jsonify(error={"message": message}), status


def bound_markdown_request():
    """Reject oversized and non-JSON envelopes before Flask-WTF reads request.form."""
    if request.endpoint != "utilities.convert" or request.method != "POST":
        return None
    request.max_content_length = MAX_REQUEST_BYTES
    if request.content_length is None:
        return error("Send a bounded JSON request.", 411)
    if request.content_length > MAX_REQUEST_BYTES:
        return error("The JSON request exceeds the input limit.", 413)
    if not request.is_json:
        return error("Send a JSON object with a markdown string.", 400)
    return None


@utilities_bp.app_context_processor
def utility_navigation():
    return {"public_utilities": TOOLS}


@utilities_bp.get("/utilities/<tool>/")
def page(tool):
    if tool not in TOOLS:
        abort(404)
    return render_template(
        f"utilities/{tool}.htm",
        tool=tool,
        title=TOOLS[tool],
        service_mount=current_app.config.get("SHAPE_CONVERTER_PUBLIC_MOUNT", "/utils/shape-converter/"),
    )


@utilities_bp.after_request
def protect_conversion_response(response):
    # Blueprint after_request also covers application-level CSRF rejection.
    if request.endpoint == "utilities.convert":
        response.headers["Cache-Control"] = "no-store"
    return response


@utilities_bp.post("/utilities/md-to-html/convert")
def convert():
    try:
        payload = request.get_json(silent=True)
    except RecursionError:
        payload = None
    if not isinstance(payload, dict) or not isinstance(payload.get("markdown"), str):
        return error("Send a JSON object with a markdown string.", 400)
    source = payload["markdown"]
    try:
        size = len(source.encode("utf-8"))
    except UnicodeEncodeError:
        return error("Markdown must contain valid Unicode text.", 400)
    if size > MAX_BYTES:
        return error("Markdown exceeds 1 MiB. Shorten the input.", 413)
    html = render_markdown(source)
    if len(html.encode("utf-8")) > MAX_BYTES:
        return error("Rendered HTML exceeds 1 MiB. Shorten the input.", 413)
    return jsonify(html=html)
