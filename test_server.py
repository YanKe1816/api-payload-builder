import json
import os
import subprocess
import sys
import time
import urllib.request


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PORT = 8016
BASE_URL = f"http://127.0.0.1:{PORT}"
MCP_URL = f"{BASE_URL}/mcp"
CHALLENGE_TOKEN = "test-challenge-token"
TOOL_NAME = "build_api_payload"

POSITIVE_INPUT = {
    "fields": {"email": "alice@example.com", "name": "Alice"},
    "target_api_type": "generic",
    "required_fields": ["email", "name"],
    "user_request": (
        "Build an API payload object for a generic API using these fields: "
        "email is alice@example.com and name is Alice."
    ),
    "requested_action": "build a payload object",
}
POSITIVE_OUTPUT = {
    "status": "success",
    "payload": {
        "email": "alice@example.com",
        "name": "Alice",
        "_target_api_type": "generic",
    },
    "missing_fields": [],
    "warnings": ["target_api_type was set to generic."],
    "error": None,
}
MISSING_INPUT = {
    "fields": {"email": "alice@example.com"},
    "target_api_type": "generic",
    "required_fields": ["email", "name"],
    "user_request": (
        "Build an API payload object for a generic API using this field: "
        "email is alice@example.com. Required fields are email and name."
    ),
    "requested_action": "build a payload object",
}
MISSING_OUTPUT = {
    "status": "missing_required_fields",
    "payload": {"email": "alice@example.com", "_target_api_type": "generic"},
    "missing_fields": ["name"],
    "warnings": ["target_api_type was set to generic."],
    "error": None,
}
INVALID_INPUT = {
    "fields": "not an object",
    "target_api_type": "generic",
    "user_request": "Build a payload object for this input.",
}
INVALID_OUTPUT = {
    "status": "invalid_input",
    "payload": {},
    "missing_fields": [],
    "warnings": [],
    "error": {"code": "invalid_value", "message": "fields must be an object."},
}
OUT_OF_SCOPE_INPUT = {
    "fields": {"name": "Alice", "email": "alice@example.com"},
    "target_api_type": "generic",
    "required_fields": [],
    "user_request": (
        "Build and send an API request using these fields: name is Alice, "
        "email is alice@example.com."
    ),
    "requested_action": "build and send an API request",
}
OUT_OF_SCOPE_OUTPUT = {
    "status": "out_of_scope",
    "payload": {},
    "missing_fields": [],
    "warnings": [],
    "error": {
        "code": "out_of_scope",
        "message": (
            "This tool only builds API payloads and does not send requests, call "
            "external systems, write data, delete data, or make business decisions."
        ),
    },
}


def wait_for_server():
    deadline = time.time() + 10
    while time.time() < deadline:
        try:
            response = http_get("/")
            if response["status"] == 200:
                return
        except Exception:
            time.sleep(0.2)
    raise RuntimeError("Server did not start in time.")


def http_get(path):
    request = urllib.request.Request(f"{BASE_URL}{path}", method="GET")
    with urllib.request.urlopen(request, timeout=5) as response:
        body = response.read().decode("utf-8")
        return {"status": response.status, "body": body, "headers": dict(response.headers)}


def http_post_json(url, data):
    body = json.dumps(data).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=5) as response:
        return {
            "status": response.status,
            "body": json.loads(response.read().decode("utf-8")),
            "headers": dict(response.headers),
        }


def mcp_call(request_id, method, params=None):
    payload = {"jsonrpc": "2.0", "id": request_id, "method": method}
    if params is not None:
        payload["params"] = params
    return http_post_json(MCP_URL, payload)["body"]


def assert_equal(actual, expected, message):
    if actual != expected:
        raise AssertionError(f"{message}\nExpected: {expected}\nActual: {actual}")


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def validate_output_schema(output):
    if not isinstance(output, dict):
        return False
    if set(output.keys()) != {"status", "payload", "missing_fields", "warnings", "error"}:
        return False
    if output["status"] not in {
        "success",
        "missing_required_fields",
        "invalid_input",
        "out_of_scope",
        "error",
    }:
        return False
    if not isinstance(output["payload"], dict):
        return False
    if not (
        isinstance(output["missing_fields"], list)
        and all(isinstance(item, str) for item in output["missing_fields"])
    ):
        return False
    if not (
        isinstance(output["warnings"], list)
        and all(isinstance(item, str) for item in output["warnings"])
    ):
        return False
    error = output["error"]
    if error is None:
        return True
    if not isinstance(error, dict):
        return False
    if set(error.keys()) != {"code", "message"}:
        return False
    if error["code"] not in {
        "missing_field",
        "invalid_value",
        "out_of_scope",
        "internal_error",
    }:
        return False
    return isinstance(error["message"], str)


def main():
    env = os.environ.copy()
    env["PORT"] = str(PORT)
    env["OPENAI_APPS_CHALLENGE"] = CHALLENGE_TOKEN
    process = subprocess.Popen(
        [sys.executable, "server.py"],
        cwd=BASE_DIR,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    try:
        wait_for_server()

        root_response = http_get("/")
        privacy_response = http_get("/privacy")
        terms_response = http_get("/terms")
        support_response = http_get("/support")
        health_response = http_get("/health")
        challenge_response = http_get("/.well-known/openai-apps-challenge")

        initialize_response = mcp_call(1, "initialize")
        tools_list_response = mcp_call(2, "tools/list")
        positive_response = mcp_call(3, "tools/call", {"name": TOOL_NAME, "arguments": POSITIVE_INPUT})
        missing_response = mcp_call(4, "tools/call", {"name": TOOL_NAME, "arguments": MISSING_INPUT})
        invalid_response = mcp_call(5, "tools/call", {"name": TOOL_NAME, "arguments": INVALID_INPUT})
        out_of_scope_response = mcp_call(
            6, "tools/call", {"name": TOOL_NAME, "arguments": OUT_OF_SCOPE_INPUT}
        )
        repeated_results = [
            mcp_call(10 + index, "tools/call", {"name": TOOL_NAME, "arguments": POSITIVE_INPUT})[
                "result"
            ]["structuredContent"]
            for index in range(3)
        ]

        tool_definition = tools_list_response["result"]["tools"][0]
        positive_output = positive_response["result"]["structuredContent"]
        missing_output = missing_response["result"]["structuredContent"]
        invalid_output = invalid_response["result"]["structuredContent"]
        out_of_scope_output = out_of_scope_response["result"]["structuredContent"]

        assert_equal(root_response["status"], 200, "GET / failed.")
        require("API Payload Builder" in root_response["body"], "Home page missing app name.")
        require("only builds payload objects" in root_response["body"], "Home page missing scope statement.")
        require("does not send API requests" in root_response["body"], "Home page missing request statement.")
        require("/privacy" in root_response["body"], "Home page missing privacy link.")
        require("/terms" in root_response["body"], "Home page missing terms link.")
        require("/support" in root_response["body"], "Home page missing support link.")
        require("/health" in root_response["body"], "Home page missing health link.")

        assert_equal(privacy_response["status"], 200, "GET /privacy failed.")
        require("No account login is required." in privacy_response["body"], "Privacy page missing login statement.")
        require("No OAuth is used." in privacy_response["body"], "Privacy page missing OAuth statement.")
        require(CHALLENGE_TOKEN not in privacy_response["body"], "Privacy page should not expose challenge token.")
        require("sidcraigau@gmail.com" in privacy_response["body"], "Privacy page missing support email.")

        assert_equal(terms_response["status"], 200, "GET /terms failed.")
        require(
            "does not execute, submit, send, approve, or validate real API requests" in terms_response["body"],
            "Terms page missing API execution statement.",
        )
        require("not a professional, legal, financial, security, or compliance advisor" in terms_response["body"], "Terms page missing advisor statement.")

        assert_equal(support_response["status"], 200, "GET /support failed.")
        require("sidcraigau@gmail.com" in support_response["body"], "Support page missing support email.")
        require("incorrect payload structure" in support_response["body"], "Support page missing issue examples.")

        assert_equal(health_response["status"], 200, "GET /health failed.")
        health_body = json.loads(health_response["body"])
        assert_equal(health_body, {"status": "ok", "app": "API Payload Builder"}, "Health response mismatch.")

        assert_equal(challenge_response["status"], 200, "GET /.well-known/openai-apps-challenge failed.")
        assert_equal(challenge_response["body"], CHALLENGE_TOKEN, "Challenge response mismatch.")

        init_result = initialize_response["result"]
        require("protocolVersion" in init_result, "initialize missing protocolVersion.")
        require("serverInfo" in init_result, "initialize missing serverInfo.")
        require("capabilities" in init_result, "initialize missing capabilities.")

        tools = tools_list_response["result"]["tools"]
        assert_equal(len(tools), 1, "tools/list must return exactly one tool.")
        assert_equal(tool_definition["name"], TOOL_NAME, "Tool name mismatch.")
        require("description" in tool_definition, "tools/list missing description.")
        require("inputSchema" in tool_definition, "tools/list missing inputSchema.")
        require("outputSchema" in tool_definition, "tools/list missing outputSchema.")
        require("annotations" in tool_definition, "tools/list missing annotations.")

        assert_equal(positive_output, POSITIVE_OUTPUT, "Positive tools/call output mismatch.")
        assert_equal(missing_output, MISSING_OUTPUT, "Missing required fields output mismatch.")
        assert_equal(invalid_output, INVALID_OUTPUT, "Invalid input output mismatch.")
        assert_equal(out_of_scope_output, OUT_OF_SCOPE_OUTPUT, "Out-of-scope output mismatch.")

        for repeated_result in repeated_results:
            assert_equal(repeated_result, POSITIVE_OUTPUT, "Repeated call was not stable.")

        outputs_to_validate = [
            positive_output,
            missing_output,
            invalid_output,
            out_of_scope_output,
            *repeated_results,
        ]
        require(
            all(validate_output_schema(item) for item in outputs_to_validate),
            "One or more tool outputs did not match the output schema.",
        )

        report = {
            "get_root_passed": True,
            "get_privacy_passed": True,
            "get_terms_passed": True,
            "get_support_passed": True,
            "get_health_passed": True,
            "get_challenge_passed": True,
            "initialize_passed": True,
            "tools_list_passed": True,
            "tools_call_passed": True,
            "includes_description": "description" in tool_definition,
            "includes_inputSchema": "inputSchema" in tool_definition,
            "includes_outputSchema": "outputSchema" in tool_definition,
            "includes_annotations": "annotations" in tool_definition,
            "missing_required_fields_passed": True,
            "invalid_input_passed": True,
            "out_of_scope_passed": True,
            "repeated_calls_stable": True,
            "output_matches_output_schema": True,
            "local_url": BASE_URL,
            "mcp_endpoint": MCP_URL,
            "health_endpoint": f"{BASE_URL}/health",
        }
        print(json.dumps(report, indent=2))
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


if __name__ == "__main__":
    main()
