"""Gera tipos e operações do contrato DRF com o ambiente da API."""

import json
import sys
from pathlib import Path
import yaml

root = Path(__file__).resolve().parents[2]
spec = yaml.safe_load(
    (root / "contracts/openapi/openapi.yaml").read_text(encoding="utf8")
)


def ts(s):
    if "$ref" in s:
        name = s["$ref"].split("/")[-1]
    elif "allOf" in s:
        name = " & ".join(map(ts, s["allOf"]))
    elif "enum" in s:
        name = " | ".join(map(json.dumps, s["enum"]))
    elif "properties" in s:
        parts = [
            k + ("" if k in s.get("required", []) else "?") + ": " + ts(v)
            for k, v in s["properties"].items()
        ]
        name = "{ " + "; ".join(parts) + " }"
    elif s.get("type") == "array":
        name = "Array<" + ts(s["items"]) + ">"
    elif s.get("type") == "object":
        name = "Record<string, " + ts(s.get("additionalProperties", {})) + ">"
    else:
        name = {
            "number": "number",
            "integer": "number",
            "string": "string",
            "boolean": "boolean",
        }.get(s.get("type"), "unknown")
    return name + (" | null" if s.get("nullable") else "")


def body(op):
    return op.get("content", {}).get("application/json", {}).get("schema")


lines = ["// Gerado por packages/client/generate.py. Edite o contrato de origem."]
for key, schema in spec["components"]["schemas"].items():
    lines.append(f"export type {key} = {ts(schema)};")
lines.append("""
export class ApiError extends globalThis.Error {
  constructor(public status:number,public code:string,message:string){super(message)}
}
async function send<T>(method:string,path:string,body?:unknown,key?:string):Promise<T>{
  const headers:Record<string,string>={Accept:"application/json"};
  if(method!=="GET"){
    headers["X-CSRFToken"]=(await send<CsrfResponse>("GET","/api/v1/auth/csrf")).csrf_token;
    headers["Content-Type"]="application/json";
  }
  if(key) headers["Idempotency-Key"]=key;
  const res=await fetch(path,{method,credentials:"same-origin",cache:"no-store",headers,body:JSON.stringify(body)});
  if(res.status===204)return undefined as T;
  const data=await res.json().catch(()=>null);
  if(!res.ok||!data) throw new ApiError(res.status,data?.code??"network",data?.message??"Serviço indisponível. Tente novamente.");
  return data as T;
}
function suffix(query:Record<string,string|number|undefined>){
  const params=new URLSearchParams();
  for(const [key,value] of Object.entries(query)) if(value!==undefined) params.set(key,String(value));
  return params.size?"?"+params.toString():"";
}
export const api = {""")
for path, methods in spec["paths"].items():
    for method, op in methods.items():
        params, query = [], []
        url = path
        for p in op.get("parameters", []):
            k = p["name"]
            if p["in"] == "path":
                params.append(k + ": " + ts(p["schema"]))
                url = url.replace(
                    "{" + k + "}", "$" + "{encodeURIComponent(" + k + ")}"
                )
            if p["in"] == "query":
                query.append(
                    k + ("" if p.get("required") else "?") + ": " + ts(p["schema"])
                )
        request = body(op.get("requestBody", {}))
        if request:
            params.append("data: " + ts(request))
        if query:
            params.append(
                "query: { "
                + "; ".join(query)
                + " }"
                + (" = {}" if all("?:" in q for q in query) else "")
            )
            url += "$" + "{suffix(query)}"
        key = any(p["name"] == "Idempotency-Key" for p in op.get("parameters", []))
        if key:
            params.append("key:string")
        success = next(v for k, v in op["responses"].items() if k.startswith("2"))
        result = body(success)
        call = f'send<{ts(result) if result else "void"}>("{method.upper()}", \x60{url}\x60'
        if request:
            call += ",data"
        if key:
            call += ",key"
        if "image/svg+xml" in success.get("content", {}):
            call = "\x60" + url + "\x60"
        else:
            call += ")"
        lines.append(f"  {op['operationId']}: ({', '.join(params)}) => {call},")
lines.append("};\n")
content = "\n".join(lines)
for path in [root / "packages/client/index.ts", root / "apps/web/src/lib/api.ts"]:
    if "--check" in sys.argv:
        if path.read_text(encoding="utf8") != content:
            raise SystemExit(f"Cliente desatualizado em {path}")
    else:
        path.write_text(content, encoding="utf8", newline="\n")
