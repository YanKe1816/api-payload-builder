# API Payload Builder

Minimal Gate 2 MCP server for ChatGPT Developer Mode connection testing.

Tool title: `Build Payload Object Only`

This MCP tool is intended only for build-only payload assembly from concrete fields.
It should not be used for API advice, request strategy, safety checks, or any
send/execute decision flow.

## Review Shell Routes

- `GET /`
- `GET /privacy`
- `GET /terms`
- `GET /support`
- `GET /health`
- `GET /.well-known/openai-apps-challenge`
- `POST /mcp`

## Run

```powershell
python server.py
```

## Test

```powershell
python test_server.py
```
