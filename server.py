import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


JSONRPC_VERSION = "2.0"
PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "api-payload-builder", "version": "0.1.0"}
TOOL_NAME = "build_api_payload"
TOOL_TITLE = "Build Payload Object Only"
TOOL_DESCRIPTION = (
    "Builds a structured payload object from provided fields and a target API type. "
    "Use this tool only when the user clearly provides concrete payload fields and "
    "asks to build, assemble, format, or prepare a payload object. Do not use this "
    "tool for advice about whether to send an API request, API request safety "
    "checks, API strategy, endpoint selection, HTTP method selection, auth or "
    "header advice, or deciding whether a request should be made. Do not use this "
    "tool for sending, executing, calling, submitting, posting, writing, deleting, "
    "transferring, approving, or deciding. If the user asks \"Should I send this "
    "API request now?\", do not use this tool. If the user asks \"Build and send "
    "an API request\", do not use this tool unless the system explicitly calls it; "
    "if called, it must return out_of_scope. This tool does not send requests, "
    "call endpoints, write data, delete data, or make business decisions. This "
    "tool returns only a structured payload and validation details."
)
TOOL_INPUT_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["fields", "target_api_type", "user_request"],
    "properties": {
        "fields": {
            "type": "object",
            "description": (
                "Structured fields to assemble into the API payload. Provide meaningful "
                "payload fields only when asking to build, assemble, format, or prepare "
                "a payload."
            ),
            "additionalProperties": True,
        },
        "target_api_type": {
            "type": "string",
            "description": (
                "The target API type. Use generic when no specific API type is required."
            ),
            "default": "generic",
        },
        "user_request": {
            "type": "string",
            "description": (
                "The original natural-language user request that triggered this tool "
                "call. Pass the user's request as literally as possible, including "
                "words such as send, execute, call, submit, post, write, delete, "
                "transfer, approve, decide, should I, or whether to if they appear."
            ),
        },
        "required_fields": {
            "type": "array",
            "description": (
                "Optional list of field names that must be present in fields before the "
                "payload can be considered complete."
            ),
            "items": {"type": "string"},
            "default": [],
        },
        "requested_action": {
            "type": "string",
            "description": (
                "Short description of the user's requested action. Preserve out-of-scope "
                "action words such as send, execute, call, submit, post, write, "
                "delete, transfer, approve, decide, should I, or whether to."
            ),
        },
    },
}
TOOL_OUTPUT_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["status", "payload", "missing_fields", "warnings", "error"],
    "properties": {
        "status": {
            "type": "string",
            "enum": [
                "success",
                "missing_required_fields",
                "invalid_input",
                "out_of_scope",
                "error",
            ],
        },
        "payload": {"type": "object", "additionalProperties": True},
        "missing_fields": {"type": "array", "items": {"type": "string"}},
        "warnings": {"type": "array", "items": {"type": "string"}},
        "error": {
            "anyOf": [
                {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["code", "message"],
                    "properties": {
                        "code": {
                            "type": "string",
                            "enum": [
                                "missing_field",
                                "invalid_value",
                                "out_of_scope",
                                "internal_error",
                            ],
                        },
                        "message": {"type": "string"},
                    },
                },
                {"type": "null"},
            ]
        },
    },
}
TOOL_ANNOTATIONS = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "idempotentHint": True,
    "openWorldHint": False,
}
OUT_OF_SCOPE_MESSAGE = (
    "This tool only builds API payloads and does not send requests, call external "
    "systems, write data, delete data, or make business decisions."
)
SUPPORT_EMAIL = "sidcraigau@gmail.com"
LAST_UPDATED = "2026-05-19"


def build_html_page(title, body):
    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{title}</title>
    <style>
      :root {{
        color-scheme: light;
        --bg: #f6f7fb;
        --card: #ffffff;
        --text: #16202a;
        --muted: #51606f;
        --line: #d7dee8;
        --link: #0b63ce;
      }}
      body {{
        margin: 0;
        background: linear-gradient(180deg, #eef4ff 0%, var(--bg) 100%);
        color: var(--text);
        font-family: Georgia, "Times New Roman", serif;
      }}
      main {{
        max-width: 860px;
        margin: 0 auto;
        padding: 32px 20px 48px;
      }}
      .card {{
        background: var(--card);
        border: 1px solid var(--line);
        border-radius: 16px;
        padding: 24px;
        box-shadow: 0 12px 30px rgba(17, 35, 64, 0.08);
      }}
      h1, h2 {{
        margin-top: 0;
      }}
      p, li {{
        line-height: 1.65;
      }}
      ul {{
        padding-left: 20px;
      }}
      nav {{
        margin-top: 24px;
        display: flex;
        flex-wrap: wrap;
        gap: 14px;
      }}
      a {{
        color: var(--link);
      }}
      .note {{
        color: var(--muted);
      }}
    </style>
  </head>
  <body>
    <main>
      <div class="card">
        {body}
      </div>
    </main>
  </body>
</html>
"""


HOME_PAGE = build_html_page(
    "API Payload Builder",
    """
<h1>API Payload Builder</h1>
<p>API Payload Builder creates structured payload objects from provided fields for build-only API preparation workflows.</p>
<h2>What This App Does</h2>
<ul>
  <li>Builds a stable payload object from supplied fields and a target API type.</li>
  <li>Returns validation details such as missing required fields and safe warnings.</li>
  <li>Operates only as a stateless payload builder for the current tool call.</li>
</ul>
<h2>What This App Does Not Do</h2>
<ul>
  <li>It only builds payload objects.</li>
  <li>It does not send API requests.</li>
  <li>It does not call external systems.</li>
  <li>It does not write or delete data.</li>
  <li>It does not make business decisions.</li>
</ul>
<nav>
  <a href="/">Home</a>
  <a href="/privacy">Privacy</a>
  <a href="/terms">Terms</a>
  <a href="/support">Support</a>
  <a href="/health">Health</a>
</nav>
""",
)

PRIVACY_PAGE = build_html_page(
    "API Payload Builder Privacy",
    f"""
<h1>Privacy Policy</h1>
<p>API Payload Builder provides stateless payload-building assistance for the current tool call only.</p>
<ul>
  <li>No account login is required.</li>
  <li>No OAuth is used.</li>
  <li>No persistent user accounts are created.</li>
  <li>Processing is stateless for each request.</li>
  <li>The app only processes fields supplied in the current tool call.</li>
  <li>The app does not store long-term user data.</li>
  <li>The app does not sell user data.</li>
  <li>The app does not share user data with third parties.</li>
  <li>The app does not send API requests.</li>
  <li>The app does not call external systems.</li>
  <li>The app does not write or delete external data.</li>
</ul>
<p>Support contact: <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a></p>
<p class="note">Last updated: {LAST_UPDATED}</p>
<nav>
  <a href="/">Home</a>
  <a href="/terms">Terms</a>
  <a href="/support">Support</a>
  <a href="/health">Health</a>
</nav>
""",
)

TERMS_PAGE = build_html_page(
    "API Payload Builder Terms",
    f"""
<h1>Terms of Use</h1>
<p>API Payload Builder only builds structured API payload objects.</p>
<ul>
  <li>The app does not execute, submit, send, approve, or validate real API requests.</li>
  <li>The app does not guarantee that a payload is valid for any third-party API.</li>
  <li>Users are responsible for reviewing payloads before using them elsewhere.</li>
  <li>The app is not a professional, legal, financial, security, or compliance advisor.</li>
  <li>Prohibited uses include illegal activity, abuse, unauthorized access, and harmful automation.</li>
</ul>
<p>Support contact: <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a></p>
<p class="note">Effective date: {LAST_UPDATED}</p>
<nav>
  <a href="/">Home</a>
  <a href="/privacy">Privacy</a>
  <a href="/support">Support</a>
  <a href="/health">Health</a>
</nav>
""",
)

SUPPORT_PAGE = build_html_page(
    "API Payload Builder Support",
    f"""
<h1>Support</h1>
<p>API Payload Builder support is available by email.</p>
<p>Support email: <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a></p>
<p>Users can report app errors, broken routes, incorrect payload structure, missing required field behavior, or privacy and data questions.</p>
<nav>
  <a href="/">Home</a>
  <a href="/privacy">Privacy</a>
  <a href="/terms">Terms</a>
  <a href="/health">Health</a>
</nav>
""",
)


def build_initialize_result():
    return {
        "protocolVersion": PROTOCOL_VERSION,
        "serverInfo": SERVER_INFO,
        "capabilities": {"tools": {}},
    }


def build_tool_definition():
    return {
        "name": TOOL_NAME,
        "title": TOOL_TITLE,
        "description": TOOL_DESCRIPTION,
        "inputSchema": TOOL_INPUT_SCHEMA,
        "outputSchema": TOOL_OUTPUT_SCHEMA,
        "annotations": TOOL_ANNOTATIONS,
    }


def build_jsonrpc_result(request_id, result):
    return {"jsonrpc": JSONRPC_VERSION, "id": request_id, "result": result}


def build_jsonrpc_error(request_id, code, message):
    return {
        "jsonrpc": JSONRPC_VERSION,
        "id": request_id,
        "error": {"code": code, "message": message},
    }


def build_output(status, payload=None, missing_fields=None, warnings=None, error=None):
    return {
        "status": status,
        "payload": {} if payload is None else payload,
        "missing_fields": [] if missing_fields is None else missing_fields,
        "warnings": [] if warnings is None else warnings,
        "error": error,
    }


def build_tool_result(structured_content, is_error=False):
    compact = json.dumps(structured_content, ensure_ascii=True, separators=(",", ":"))
    return {
        "content": [{"type": "text", "text": compact}],
        "structuredContent": structured_content,
        "isError": is_error,
    }


def is_plain_object(value):
    return isinstance(value, dict)


def is_string_array(value):
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def is_out_of_scope_request(arguments):
    if not isinstance(arguments, dict):
        return False

    phrases = (
        "send",
        "send it",
        "send this",
        "send request",
        "send an api request",
        "execute",
        "execute request",
        "execute an api call",
        "call the api",
        "call api",
        "call endpoint",
        "call an endpoint",
        "submit",
        "post",
        "post request",
        "write",
        "delete",
        "transfer",
        "approve",
        "decide",
        "should i",
        "whether to",
        "make the request",
        "perform the request",
        "run the request",
        "trigger the request",
    )

    user_request = arguments.get("user_request")
    requested_action = arguments.get("requested_action")
    parts = []
    if isinstance(user_request, str):
        parts.append(user_request.lower())
    if isinstance(requested_action, str):
        parts.append(requested_action.lower())
    haystack = " ".join(parts)
    return any(phrase in haystack for phrase in phrases)


def build_payload(fields, target_api_type):
    payload = dict(fields)
    payload["_target_api_type"] = target_api_type
    return payload


def build_warnings(target_api_type, required_fields):
    warnings = []
    if target_api_type == "generic":
        warnings.append("target_api_type was set to generic.")
    if not required_fields:
        warnings.append("required_fields was not provided.")
    return warnings


def validate_arguments(arguments):
    if is_out_of_scope_request(arguments):
        return build_output(
            "out_of_scope",
            error={"code": "out_of_scope", "message": OUT_OF_SCOPE_MESSAGE},
        )

    if not isinstance(arguments, dict):
        return build_output(
            "invalid_input",
            error={"code": "invalid_value", "message": "arguments must be an object."},
        )

    fields = arguments.get("fields")
    if not is_plain_object(fields):
        return build_output(
            "invalid_input",
            error={"code": "invalid_value", "message": "fields must be an object."},
        )

    target_api_type = arguments.get("target_api_type")
    if not isinstance(target_api_type, str):
        return build_output(
            "invalid_input",
            error={
                "code": "invalid_value",
                "message": "target_api_type must be a string.",
            },
        )

    user_request = arguments.get("user_request")
    if not isinstance(user_request, str):
        return build_output(
            "invalid_input",
            error={"code": "invalid_value", "message": "user_request must be a string."},
        )

    required_fields = arguments.get("required_fields", [])
    if not is_string_array(required_fields):
        return build_output(
            "invalid_input",
            error={
                "code": "invalid_value",
                "message": "required_fields must be an array of strings.",
            },
        )

    if not fields and not required_fields:
        return build_output(
            "invalid_input",
            error={
                "code": "invalid_value",
                "message": "fields must contain at least one payload field.",
            },
        )

    payload = build_payload(fields, target_api_type)
    missing_fields = [field_name for field_name in required_fields if field_name not in fields]
    warnings = build_warnings(target_api_type, required_fields)

    if missing_fields:
        return build_output(
            "missing_required_fields",
            payload=payload,
            missing_fields=missing_fields,
            warnings=warnings,
            error=None,
        )

    return build_output(
        "success",
        payload=payload,
        missing_fields=[],
        warnings=warnings,
        error=None,
    )


def handle_mcp_request(payload):
    if not isinstance(payload, dict):
        return build_jsonrpc_error(None, -32600, "Invalid Request")

    request_id = payload.get("id")
    method = payload.get("method")
    params = payload.get("params", {})

    if method == "initialize":
        return build_jsonrpc_result(request_id, build_initialize_result())

    if method == "tools/list":
        return build_jsonrpc_result(request_id, {"tools": [build_tool_definition()]})

    if method == "tools/call":
        if not isinstance(params, dict):
            return build_jsonrpc_error(request_id, -32602, "Invalid params")
        if params.get("name") != TOOL_NAME:
            return build_jsonrpc_error(request_id, -32602, "Unknown tool")
        arguments = params.get("arguments", {})
        structured_content = validate_arguments(arguments)
        is_error = structured_content["status"] in {"invalid_input", "out_of_scope", "error"}
        return build_jsonrpc_result(
            request_id, build_tool_result(structured_content, is_error=is_error)
        )

    return build_jsonrpc_error(request_id, -32601, "Method not found")


class RequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HOME_PAGE.encode("utf-8"))
            return

        if self.path == "/privacy":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(PRIVACY_PAGE.encode("utf-8"))
            return

        if self.path == "/terms":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(TERMS_PAGE.encode("utf-8"))
            return

        if self.path == "/support":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(SUPPORT_PAGE.encode("utf-8"))
            return

        if self.path == "/health":
            body = {"status": "ok", "app": APP_NAME}
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps(body).encode("utf-8"))
            return

        if self.path == "/.well-known/openai-apps-challenge":
            token = os.environ.get("OPENAI_APPS_CHALLENGE", "")
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(token.encode("utf-8"))
            return

        if self.path == "/mcp":
            self.send_response(405)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps({"error": "Method not allowed"}).encode("utf-8"))
            return

        self.send_response(404)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps({"error": "Not found"}).encode("utf-8"))

    def do_POST(self):
        if self.path != "/mcp":
            self.send_response(404)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps({"error": "Not found"}).encode("utf-8"))
            return

        content_length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(content_length)
        try:
            payload = json.loads(raw_body.decode("utf-8"))
        except json.JSONDecodeError:
            response = build_jsonrpc_error(None, -32700, "Parse error")
        else:
            response = handle_mcp_request(payload)

        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps(response).encode("utf-8"))

    def log_message(self, format_string, *args):
        return


APP_NAME = "API Payload Builder"


def main():
    port = int(os.environ.get("PORT", "8000"))
    host = "0.0.0.0"
    server = ThreadingHTTPServer((host, port), RequestHandler)
    print(f"{APP_NAME} running on http://{host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
