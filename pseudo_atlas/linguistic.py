"""Deterministic natural-language pseudocode from the parser and shared catalog.

No inference of business purpose, runtime dispatch or semantic equivalence.
Expressions remain traceable native snippets, with verified source spans.
"""
from __future__ import annotations

import io
import tokenize

from .operations import CATALOG, resolve_operation
from .parser_config import REGISTRY
from .comment_layout import extract_comments,source_without_comments,ordered_layout
from .python_converter import digest

BLOCKS = {"Module","translation_unit","program","compound_statement","statement_block",
          "else_clause","finally_clause","expression_statement","Expr"}
BRANCHED = {"MODULE","FUNCTION","ASYNC_FUNCTION","CLASS","STRUCT","NAMESPACE",
            "INTERFACE","ENUM","TEMPLATE","LAMBDA","FOR","FOR_RANGE","FOR_ITERATION",
            "ASYNC_FOR","WHILE","DO_WHILE","TRY","TRY_GROUP","EXCEPTION_HANDLER",
            "SWITCH","CASE","MATCH","WITH","ASYNC_WITH","PREPROCESSOR_CONDITION"}
MAX_SNIPPET = 240
PROJECTION_SCHEMA_VERSION = 3


def project_pseudocode(record: dict, source: str, *, max_snippet: int = MAX_SNIPPET) -> dict:
    """Project scoped, explicit descriptions; store full structure separately."""
    if not 1 <= max_snippet <= 100_000:
        raise ValueError("max_snippet must be between 1 and 100000")
    if record.get("status") != "PARSED":
        return {"status": "UNAVAILABLE", "reason": record.get("status"), "instructions": []}
    language = record["language"]
    python = language == "python"
    bindings = CATALOG["linguistic_projection"]["field_bindings"][language]
    templates = CATALOG["operations"]
    spans = record["source_map"]
    comments,comment_status=extract_comments(record,source)
    source_lines=source_without_comments(source,comments)
    unknowns = []
    truncated = set()
    def text_of(n, limit=max_snippet):
        if n is None:
            return None
        if isinstance(n, str):
            return n
        if isinstance(n, list):
            items = [v for child in n if (v := text_of(child,limit)) is not None]
            return ", ".join(items) if items else None
        if not isinstance(n, dict):
            return str(n)
        loc = spans.get(n.get("node_id"))
        if not loc:
            return None
        a,b,c,d=loc
        if a==c:
            raw=source_lines[a-1][b:d]
        else:
            raw=b"\n".join([source_lines[a-1][b:]]+source_lines[a:c-1]+[source_lines[c-1][:d]])
        val=raw.decode("utf-8").strip()
        if len(val) > limit:
            nid = n["node_id"]
            if nid not in truncated:
                unknowns.append({"node_id": nid, "syntax": n["syntax"],
                                 "missing_slots": ["source_excerpt_truncated"]})
                truncated.add(nid)
            return val[:limit]+"… [see source]"
        return val
    def named(n):
        if python:
            return [v for k,v in n.items() if k not in ("node_id","op","syntax")
                    and isinstance(v,dict) and "node_id" in v]
        return [i["node"] for i in n.get("children",[]) if i["node"].get("named") and i["node"]["op"] not in {"COMMENT","ERROR"}]
    def native(n,k):
        if k=="@first_named":
            return next(iter(named(n)),None)
        if k.startswith("@"):
            return [c for c in named(n) if c["syntax"]==k[1:]]
        if python:
            return n.get(k)
        return next((i["node"] for i in n.get("children",[]) if i["field"]==k),None)
    def bound(n,role):
        for name in bindings.get(role,[]):
            v=native(n,name)
            if v is not None and v != []:
                return v
        return None
    def signature(n):
        if python:
            # Preserve the exact declaration header without evaluating it.
            loc=spans.get(n["node_id"])
            if loc:
                first,col,last,endcol=loc
                raw=(source_lines[first-1][col:endcol] if first==last else
                     b"\n".join([source_lines[first-1][col:]]+source_lines[first:last-1]+[source_lines[last-1][:endcol]]))
                chunk=raw.decode("utf-8")
                rows=chunk.splitlines(keepends=True)
                nesting=0
                try:
                    for tok in tokenize.generate_tokens(io.StringIO(chunk).readline):
                        if tok.type==tokenize.OP:
                            if tok.string in ("(","[","{"): nesting+=1
                            elif tok.string in (")","]","}"): nesting-=1
                            elif tok.string==":" and nesting==0:
                                i,j=tok.start
                                header=("".join(rows[:i-1])+rows[i-1][:j]).strip()
                                if header.startswith("async def "):
                                    return header[len("async def "):]
                                if header.startswith("def "):
                                    return header[len("def "):]
                                if header.startswith("class "):
                                    return header[len("class "):]
                                break
                except (tokenize.TokenError, IndentationError):
                    pass
            return None
        if REGISTRY["adapters"][language]["signature_style"] == "cpp":
            return " ".join(x for k in ("type","declarator") if (x:=text_of(native(n,k)))) or None
        if REGISTRY["adapters"][language]["signature_style"] != "name_parameters":
            return None
        name=text_of(native(n,"name")) or "[anonymous]"
        parms=text_of(native(n,"parameters"))
        ret=text_of(native(n,"return_type"))
        return name+(parms or "([unknown parameters])")+(ret or "")
    def iteration(n):
        if python:
            return "each "+(text_of(n.get("target")) or "[unknown target]")+" in "+(text_of(n.get("iter")) or "[unknown iterable]")
        fields=[text_of(native(n,k)) for k in ("initializer","condition","update","left","right","declarator","value")]
        return "; ".join(x for x in fields if x) or None
    def slot(n, name):
        if name=="source":
            return text_of(n)
        if name=="syntax":
            return n["syntax"]
        if name=="signature":
            return signature(n)
        if name=="iteration":
            return iteration(n)
        if name=="arguments" and python and n["syntax"]=="Call":
            full=text_of(n, 10000)
            callee=text_of(n.get("func"),10000)
            if full and callee and full.startswith(callee):
                return full[len(callee):].strip()
            return None
        if name=="target" and python:
            return text_of(bound(n,name))
        val=bound(n,name)
        if name=="value" and val is None and n.get("op")=="RETURN":
            return "without a value"
        s=text_of(val)
        if (name == "condition" and not python and isinstance(val, dict)
                and val["syntax"] in {"condition_clause", "parenthesized_expression"}
                and s and s.startswith("(") and s.endswith(")")):
            # Strip only a parser-confirmed wrapper.
            s=s[1:-1].strip()
        return s
    def native_op(n):
        if python:
            return resolve_operation("python", n["syntax"])
        return n.get("op","NATIVE_SYNTAX")
    def render(value):
        if value is None:
            return []
        if isinstance(value, list):
            out=[]
            for n in value: out+=render(n)
            return out
        if not isinstance(value,dict) or "node_id" not in value:
            return []
        n=value
        syntax=n["syntax"]; op=native_op(n)
        if syntax in BLOCKS and op!="MODULE":
            if python:
                return render(n.get("value",n.get("body",[])))
            return render(named(n))
        if op in ("TOKEN","COMMENT"):
            return []
        spec=templates.get(op,templates["NATIVE_SYNTAX"])
        t=spec["linguistic_template"]
        vals={}
        missing=[]
        for field in t["slots"]:
            val=slot(n,field)
            if val is None:
                val="[unknown: "+field+"]"
                missing.append(field)
            vals[field]=val
        if missing or op in ("NATIVE_SYNTAX","ERROR"):
            unknowns.append({"node_id":n["node_id"],"syntax":syntax,"missing_slots":missing})
        item={"node_id":n["node_id"],"op":op,"category":spec["category"],
              "text":t["text"].format(**vals),"branches":[]}
        if python and syntax in {"FunctionDef", "AsyncFunctionDef", "ClassDef"}:
            if syntax == "ClassDef":
                header = signature(n)
                if header is None:
                    unknowns.append({"node_id": n["node_id"], "syntax": syntax,
                                     "missing_slots": ["class_header"]})
                else:
                    item["text"] = f"Define the class {header}."
            decorators = n.get("decorator_list", [])
            if decorators:
                values = [text_of(d) for d in decorators]
                if any(v is None for v in values):
                    unknowns.append({"node_id": n["node_id"], "syntax": syntax,
                                     "missing_slots": ["decorators"]})
                else:
                    item["decorators"] = {"evaluation_order": values,
                                          "application_order": list(reversed(values))}
        elif not python and op in {"CLASS", "STRUCT", "INTERFACE"}:
            heritage = [text_of(c) for c in named(n) if c["syntax"] in
                        {"base_class_clause", "class_heritage", "extends_type_clause"}]
            if heritage:
                if any(v is None for v in heritage):
                    unknowns.append({"node_id":n["node_id"],"syntax":syntax,
                                     "missing_slots":["class_heritage"]})
                else:
                    item["native_heritage"] = heritage
        if op=="MODULE":
            children=n.get("body",[]) if python else named(n)
            item["branches"].append({"branch":"body","instructions":render(children)})
        elif op=="IF":
            item["branches"].append({"branch":"then","instructions":render(bound(n,"then"))})
            alt=bound(n,"else")
            if alt is not None and alt!=[]:
                item["branches"].append({"branch":"else","instructions":render(alt)})
        elif op in BRANCHED:
            body=bound(n,"body")
            if body is not None and body!=[]:
                item["branches"].append({"branch":"body","instructions":render(body)})
            elif op in {"FUNCTION","ASYNC_FUNCTION","FOR","FOR_RANGE","FOR_ITERATION","ASYNC_FOR","WHILE","DO_WHILE","TRY","TRY_GROUP","MATCH","SWITCH","CASE","PREPROCESSOR_CONDITION"}:
                unknowns.append({"node_id":n["node_id"],"syntax":syntax,"missing_slots":["body"]}); item["native_source_excerpt"]=text_of(n)
            for role in ("handlers","else","finally"):
                branch=bound(n,role)
                if branch is not None and branch!=[]:
                    item["branches"].append({"branch":role,"instructions":render(branch)})
        elif op=="NATIVE_SYNTAX":
            # Preserve the exact source pointer and native snippet rather than invent semantics.
            item["native_source_excerpt"]=text_of(n)
        return [item]
    instructions=render(record["structure"])
    for issue in unknowns:
        issue["source_span"] = spans.get(issue["node_id"])
    return {"status":"PARTIAL" if unknowns or comment_status!="EXTRACTED" else "RENDERED_STRUCTURAL_PSEUDOCODE",
            "language":"en","template_version":CATALOG["linguistic_projection"]["version"],
            "record_version_id":record["version_id"],"instructions":instructions,
            "projection_schema_version":PROJECTION_SCHEMA_VERSION,
            "max_snippet":max_snippet,
            "projection_id":digest([record["version_id"],PROJECTION_SCHEMA_VERSION,CATALOG["linguistic_projection"]["version"],max_snippet]),
            "unknowns":unknowns,
            "comment_status":comment_status,
            "source_order":ordered_layout(instructions,spans,comments)}
