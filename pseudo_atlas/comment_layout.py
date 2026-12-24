"""Lossless source-comment projection alongside structural pseudocode.

Comment content is source data, never an instruction or inferred behavior.
Coordinates are 1-based lines and zero-based UTF-8 byte columns.
"""
from __future__ import annotations

import io
import re
import tokenize
from .python_converter import digest

MARKER = re.compile(r"^\s*(WHY|INVARIANT|BOUNDARY|WORKAROUND|REF|TODO|FIXME):")

def extract_comments(record, source):
    lines = source.split("\n")
    found = []
    def add(raw, span):
        if raw.startswith("/*") and raw.endswith("*/"):
            body, delimiter = raw[2:-2], "/* */"
        elif raw.startswith("//"):
            body, delimiter = raw[2:], "//"
        elif raw.startswith("#"):
            body, delimiter = raw[1:], "#"
        else:
            body, delimiter = raw, "UNKNOWN"
        match = MARKER.match(body)
        found.append({"kind":"COMMENT", "comment_id":digest([record["version_id"],"comment",span]),
                      "source_span":span, "text":body, "raw":raw, "delimiter":delimiter,
                      "marker":match.group(1) if match else None, "provenance":"SOURCE_COMMENT",
                      "reference_status":"UNRESOLVED" if match and match.group(1) == "REF" else None})
    if record["language"] == "python":
        try:
            for tok in tokenize.generate_tokens(io.StringIO(source).readline):
                if tok.type == tokenize.COMMENT:
                    a,b=tok.start; c,d=tok.end
                    span=[a,len(lines[a-1][:b].encode("utf-8")),c,len(lines[c-1][:d].encode("utf-8"))]
                    add(tok.string,span)
        except (tokenize.TokenError,IndentationError,SyntaxError):
            return found,"PARTIAL"
    else:
        def walk(n):
            if n["op"] == "COMMENT":
                # The approved grammar already identified a real comment node.
                add(n["text"],record["source_map"][n["node_id"]])
            for child in n.get("children",[]):
                walk(child["node"])
        walk(record["structure"])
    found.sort(key=lambda c:(c["source_span"][0],c["source_span"][1]))
    return found,"PARTIAL" if any(c["delimiter"] == "UNKNOWN" for c in found) else "EXTRACTED"

def source_without_comments(source, comments):
    """Mask comment bytes, preserving UTF-8 byte columns and newlines.

    The untouched comment text is emitted once in the layout. Masking prevents
    source-fragment slots from duplicating it or presenting it as behavior.
    """
    lines=[bytearray(line) for line in source.encode("utf-8").split(b"\n")]
    for item in comments:
        a,b,c,d=item["source_span"]
        for line in range(a,c+1):
            row=lines[line-1]
            start=b if line==a else 0
            end=d if line==c else len(row)
            for i in range(start,end):
                if row[i] != 13: # Preserve CR in CRLF.
                    row[i]=32
    return [bytes(line) for line in lines]

def ordered_layout(instructions, spans, comments):
    """A chronological sequence of references to pseudocode and raw comments.

    Each instruction text lives in the original structural tree. BEGIN/END
    events give exact source boundaries, independently of display indentation.
    A comment between two instructions remains in that position; an implicit
    semantic owner is never guessed from adjacency.
    """
    events=[]
    ordinal=0
    def visit(items, depth, parent=None, branch=None):
        nonlocal ordinal
        for item in items:
            nid=item["node_id"]
            span=spans.get(nid)
            if span:
                a,b,c,d=span
                start,end=(a,b),(c,d)
                serial=ordinal;ordinal+=1
                # Close preceding nodes before opening adjacent ones.
                events.append((start,1,depth,serial,{"kind":"BEGIN","node_id":nid,
                    "source_span":span,"depth":depth,"parent_node_id":parent,"branch":branch}))
                if end>start:
                    events.append((end,0,-depth,serial,{"kind":"END","node_id":nid,"depth":depth}))
            for child in item["branches"]:
                visit(child["instructions"],depth+1,nid,child["branch"])
    visit(instructions,0)
    for serial,c in enumerate(comments):
        span=c["source_span"]
        events.append((tuple(span[:2]),2,0,serial,dict(c)))
    ordered=[]
    active={}
    for _,_,_,_,event in sorted(events,key=lambda e:e[:4]):
        kind=event["kind"]
        if kind=="BEGIN":
            span=event["source_span"]
            if tuple(span[2:])>tuple(span[:2]):
                active[event["node_id"]]=(tuple(span[2:]),event["depth"])
        elif kind=="END":
            active.pop(event["node_id"],None)
        else:
            end=tuple(event["source_span"][2:])
            containing=[(depth,nid) for nid,(limit,depth) in active.items() if end<=limit]
            deepest=max(containing) if containing else None
            event["containing_node_id"]=deepest[1] if deepest else None
            event["depth"]=deepest[0]+1 if deepest else 0
        ordered.append(event)
    return ordered
