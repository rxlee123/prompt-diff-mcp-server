"""Offline prompt and structured-output regression helpers."""
import json
import re

CONSTRAINT = re.compile(r"\b(?:must|must not|never|always|required|only|exactly|do not|don't|refuse|safety|安全)\b", re.I)

def diff_prompt_templates(base, candidate):
    if not isinstance(base, str) or not isinstance(candidate, str): raise ValueError("base and candidate must be strings")
    placeholders=lambda s: set(re.findall(r"\{\{\s*([\w.-]+)\s*\}\}",s))
    sections=lambda s: {m.group(1).strip():m.group(2).strip() for m in re.finditer(r"(?ms)^#{1,6}\s+([^\n]+)\n(.*?)(?=^#{1,6}\s+|\Z)",s)}
    a,b=placeholders(base),placeholders(candidate); sa,sb=sections(base),sections(candidate)
    lines_a={x.strip() for x in base.splitlines() if x.strip()}; lines_b={x.strip() for x in candidate.splitlines() if x.strip()}
    removed=[x for x in sorted(lines_a-lines_b) if CONSTRAINT.search(x)]
    return {"placeholders":{"added":sorted(b-a),"removed":sorted(a-b)},"constraint_lines_removed":removed,"sections":{"added":sorted(sb.keys()-sa.keys()),"removed":sorted(sa.keys()-sb.keys()),"changed":[k for k in sorted(sa.keys()&sb.keys()) if sa[k]!=sb[k]]},"characters":{"base":len(base),"candidate":len(candidate),"delta":len(candidate)-len(base)},"tokens_estimate":{"base":len(base.split()),"candidate":len(candidate.split()),"delta":len(candidate.split())-len(base.split())}}

def _schema_issues(base, cand, path="$", issues=None):
    issues=issues if issues is not None else []
    if not isinstance(base,dict) or not isinstance(cand,dict): return issues
    bp=base.get("properties",{}); cp=cand.get("properties",{})
    for key in sorted(bp.keys()-cp.keys()): issues.append({"path":path+".properties."+key,"kind":"removed_property","breaking":True})
    for key in sorted(set(cand.get("required",[]))-set(base.get("required",[]))): issues.append({"path":path+".required."+key,"kind":"new_required","breaking":True})
    for key in sorted(set(bp)&set(cp)):
        x,y=bp[key],cp[key]; p=path+".properties."+key
        if x.get("type")!=y.get("type") and "type" in x and "type" in y: issues.append({"path":p+".type","kind":"type_changed","breaking":True})
        if "enum" in x and ("enum" not in y or not set(y["enum"])>=set(x["enum"])): issues.append({"path":p+".enum","kind":"enum_narrowed","breaking":True})
        for bound, narrow in (("minimum",lambda old,new:new>old),("maximum",lambda old,new:new<old),("minLength",lambda old,new:new>old),("maxLength",lambda old,new:new<old)):
            if bound in y and (bound not in x or narrow(x[bound],y[bound])): issues.append({"path":p+"."+bound,"kind":"bound_narrowed","breaking":True})
        _schema_issues(x,y,p,issues)
    if base.get("additionalProperties",True) is not False and cand.get("additionalProperties",True) is False: issues.append({"path":path+".additionalProperties","kind":"additional_properties_tightened","breaking":True})
    return issues

def check_schema_compat(base, candidate):
    issues=_schema_issues(base,candidate)
    return {"backward_compatible":not any(i["breaking"] for i in issues),"issues":issues}

def validate_structured_output(payload, schema):
    errors=[]
    def visit(value, s, path):
        typ=s.get("type")
        expected={"object":dict,"array":list,"string":str,"number":(int,float),"integer":int,"boolean":bool,"null":type(None)}.get(typ)
        if expected and (not isinstance(value,expected) or typ in ("number","integer") and isinstance(value,bool)):
            errors.append({"path":path,"code":"type","message":"expected "+typ}); return
        if "enum" in s and value not in s["enum"]: errors.append({"path":path,"code":"enum","message":"value is not allowed"})
        if typ in ("number","integer"):
            for k,fn in (("minimum",lambda v,n:v<n),("maximum",lambda v,n:v>n)):
                if k in s and fn(value,s[k]): errors.append({"path":path,"code":k,"message":k+" constraint violated"})
        if typ=="string":
            for k,fn in (("minLength",lambda v,n:len(v)<n),("maxLength",lambda v,n:len(v)>n)):
                if k in s and fn(value,s[k]): errors.append({"path":path,"code":k,"message":k+" constraint violated"})
            if "pattern" in s and not re.search(s["pattern"],value): errors.append({"path":path,"code":"pattern","message":"pattern mismatch"})
        if typ=="object":
            for k in s.get("required",[]):
                if k not in value: errors.append({"path":path+"."+k,"code":"required","message":"required property missing"})
            props=s.get("properties",{})
            for k,v in value.items():
                if k in props: visit(v,props[k],path+"."+k)
                elif s.get("additionalProperties",True) is False: errors.append({"path":path+"."+k,"code":"additionalProperties","message":"property not allowed"})
                elif isinstance(s.get("additionalProperties"),dict): visit(v,s["additionalProperties"],path+"."+k)
        if typ=="array" and "items" in s:
            for i,v in enumerate(value): visit(v,s["items"],path+"["+str(i)+"]")
    visit(payload,schema,"$")
    return {"valid":not errors,"errors":errors}

SECRET=re.compile(r"(?i)(?:\b(?:sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[A-Z0-9]{16})\b|-----BEGIN (?:RSA |EC )?PRIVATE KEY-----)")
def audit_prompt_guardrails(system_prompt, user_prompt=""):
    text="\n".join([system_prompt,user_prompt]); low=text.lower(); findings=[]
    def add(code,message): findings.append({"code":code,"message":message})
    if not re.search(r"<untrusted|<user_input|begin untrusted|delimit.{0,30}(?:input|content)|\[user input\]",low): add("missing_injection_boundary","No explicit boundary marking untrusted user content was found.")
    if SECRET.search(text): add("possible_secret","A credential-like pattern was detected; redact it.")
    if re.search(r"\b(?:write|return|generate|produce)\s+(?:any|whatever|as much as possible|unlimited|an unlimited)\s+(?:text|output|tokens|content)\b",low) or "no length limit" in low: add("unbounded_output","Output instructions appear unbounded.")
    if not re.search(r"\b(?:refuse|decline|cannot assist|can't help)\b",low): add("missing_refusal","No refusal clause was found.")
    if not re.search(r"\b(?:fallback|if uncertain|if unsure|ask for clarification|state uncertainty)\b",low): add("missing_fallback","No uncertainty fallback clause was found.")
    return {"safe":not findings,"findings":findings}

def json_schema(text): return json.loads(text)
