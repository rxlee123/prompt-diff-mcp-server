"""Minimal stdio JSON-RPC MCP server."""
import json,sys
from . import __version__
from .tools import diff_prompt_templates,check_schema_compat,validate_structured_output,audit_prompt_guardrails
TOOLS=[
 {"name":"diff_prompt_templates","description":"Compare prompt placeholders, safety constraints, markdown sections, and approximate token/character counts.","inputSchema":{"type":"object","description":"Base and candidate prompt templates.","properties":{"base":{"type":"string","description":"Original prompt template."},"candidate":{"type":"string","description":"Updated prompt template."}},"required":["base","candidate"]}},
 {"name":"check_schema_compat","description":"Find JSON Schema backward-compatibility breaks including removed fields, new required fields, narrowed enums/types/bounds, and tightened additionalProperties.","inputSchema":{"type":"object","description":"Original and proposed JSON schemas.","properties":{"base":{"type":"object","description":"Original schema."},"candidate":{"type":"object","description":"Proposed schema."}},"required":["base","candidate"]}},
 {"name":"validate_structured_output","description":"Validate a JSON value against a practical JSON Schema subset and return field-level error paths.","inputSchema":{"type":"object","description":"Value and schema to validate.","properties":{"payload":{"description":"JSON value to validate."},"schema":{"type":"object","description":"Practical JSON Schema subset."}},"required":["payload","schema"]}},
 {"name":"audit_prompt_guardrails","description":"Audit system/user prompts for injection boundaries, likely leaked secrets, unbounded output, refusal and fallback clauses.","inputSchema":{"type":"object","description":"Prompts to audit for safety guardrails.","properties":{"system_prompt":{"type":"string","description":"System prompt to audit."},"user_prompt":{"type":"string","description":"Optional user prompt to audit."}},"required":["system_prompt"]}}
]
for tool in TOOLS:
    tool["annotations"] = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}

def call(name,a):
 return {"diff_prompt_templates":lambda:diff_prompt_templates(a["base"],a["candidate"]),"check_schema_compat":lambda:check_schema_compat(a["base"],a["candidate"]),"validate_structured_output":lambda:validate_structured_output(a["payload"],a["schema"]),"audit_prompt_guardrails":lambda:audit_prompt_guardrails(a["system_prompt"],a.get("user_prompt",""))}[name]()
def handle(req):
 m=req.get("method"); i=req.get("id")
 if m.startswith("notifications/") or i is None:return None
 if m=="initialize": r={"protocolVersion":"2025-06-18","capabilities":{"tools":{"listChanged":False}},"serverInfo":{"name":"prompt-diff-mcp-server","version":__version__}}
 elif m=="ping":r={}
 elif m=="tools/list":r={"tools":TOOLS}
 elif m=="tools/call":
  try:
   val=call(req["params"]["name"],req["params"].get("arguments",{}));r={"content":[{"type":"text","text":json.dumps(val,sort_keys=True)}],"structuredContent":val,"isError":False}
  except (KeyError,TypeError,ValueError,re.error) as e:r={"content":[{"type":"text","text":str(e)}],"isError":True}
 else:return {"jsonrpc":"2.0","id":i,"error":{"code":-32601,"message":"Method not found"}}
 return {"jsonrpc":"2.0","id":i,"result":r}
def main():
 for line in sys.stdin:
  try:
   req=json.loads(line); response=handle(req)
   if response is not None:print(json.dumps(response,separators=(",",":")),flush=True)
  except Exception: print('{"jsonrpc":"2.0","id":null,"error":{"code":-32700,"message":"Parse error"}}',flush=True)
if __name__=="__main__":main()
