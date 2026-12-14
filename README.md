# Prompt Diff MCP Server

<img src="assets/logo-400.png" alt="Prompt Diff MCP Server logo" width="96" height="96">

**Official MCP Registry:** `io.github.rxlee123/prompt-diff-mcp-server`

Four offline, zero-runtime-dependency tools for prompt regression checks and structured-output contracts. Python 3.10+, MIT, stdio JSON-RPC.

## Glama listing

[![rxlee123/prompt-diff-mcp-server MCP server](https://glama.ai/mcp/servers/rxlee123/prompt-diff-mcp-server/badges/score.svg)](https://glama.ai/mcp/servers/rxlee123/prompt-diff-mcp-server)

Deploy or inspect the server from its Glama listing, or try it without installing anything in the [MCP Inspector](https://glama.ai/mcp/inspector).

## Tools
- `diff_prompt_templates`: placeholder additions/removals, removed constraint lines, Markdown section changes, character counts and whitespace-token estimates.
- `check_schema_compat`: breaking JSON Schema changes (removed properties, newly required fields, narrowed enum/type/bounds, additionalProperties tightening).
- `validate_structured_output`: field-path validation for required/type/enum/numeric and string bounds/pattern/items/additionalProperties.
- `audit_prompt_guardrails`: flags absent untrusted-input boundary, likely credential patterns, unbounded output asks, missing refusal or uncertainty fallback clauses.

All operations are local, deterministic and network-free. This practical JSON Schema subset does not implement `$ref`, combinators, formats, or every draft nuance; guardrail scans are heuristic, not security guarantees.

## Install and run
```sh
python3 -m pip install .
prompt-diff
# or
 docker build -t prompt-diff .
docker run --rm -i prompt-diff
```
Configure with an MCP client using stdio:
```json
{"mcpServers":{"prompt-diff":{"command":"docker","args":["run","--rm","-i","ghcr.io/rxlee123/prompt-diff-mcp-server:1.0.2"]}}}
```
A local Python config may use `{"command":"python3","args":["-m","prompt_diff_mcp_server"]}` with `PYTHONPATH` set to `src`. The server accepts newline-delimited JSON-RPC. Tool arguments are inline; no file access is performed.

## Verify
```sh
python3 -m unittest discover -s tests -v
```

## Distribution and related products
- Check MCP input schemas in the [Structured Output Schema Checker](https://rxlee123.github.io/tools/structured-output-schema-checker.html) or locally with [`json_schema_compat_lint.py`](https://gist.github.com/rxlee123/b2b9a0dd19c0bb231c006f6e4efb915e).
- [LLM Prompt Diff & Regression Checker](https://rxlee123.github.io/tools/prompt-diff-checker.html) — compare prompts offline in your browser for free, without an MCP client.
- [Prompt Diff interactive sandbox](https://rxlee123.github.io/tools/prompt-diff-sandbox.html)
- [Prompt Diff Core](https://github.com/rxlee123/prompt-diff-core)
- [PromptDiff Pro Kit — $19](https://rxlee3.gumroad.com/l/xeobr): compare saved runs by case ID and review changes in an offline HTML scorecard.
- [7-in-1 All-Access Suite — $49](https://rxlee3.gumroad.com/l/memccg): PromptDiff, AgentTrace and everything in the [5-in-1 Suite — $39](https://rxlee3.gumroad.com/l/qklfjg).
- Official Registry metadata: [`server.json`](server.json)

Topics: `mcp`, `mcp-server`, `model-context-protocol`, `prompt-engineering`, `prompt-diff`, `json-schema`, `regression-testing`, `guardrails`.
