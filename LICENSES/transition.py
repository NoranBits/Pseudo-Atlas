"""Materialize only matured, registered BUSL editions on new license branches."""
import base64, datetime as dt, json, os, re, urllib.error, urllib.parse, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parent
def validate_entry(entry):
    edition = entry["edition"]
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,80}", edition):
        raise ValueError("Invalid edition ID")
    if not re.fullmatch(r"[0-9a-f]{40}", entry["source_commit"]):
        raise ValueError("Exact immutable source commit required")
    date = dt.date.fromisoformat(entry["change_date"])
    if entry["change_license"] != "Apache-2.0":
        raise ValueError("Unsupported change license")
    return date
def validate_license(text, entry):
    if not text.startswith("Business Source License 1.1"):
        raise ValueError("Not a BUSL edition")
    if not re.search(r"^Change Date:\s*"+re.escape(entry["change_date"])+r"\s*$", text, re.M):
        raise ValueError("Change date does not match the actual source license")
    if not re.search(r"^Change License:\s*Apache License, Version 2\.0\s*$",text,re.M):
        raise ValueError("Change license does not match")
def first_party_copyright(text):
    # Read only the copyright attached to Licensed Work, never the copyright
    # of the BUSL license text itself. Refuse to manufacture attribution.
    match = re.search(r"^Licensed Work:[^\r\n]*\r?\n[ \t]+(Copyright \(c\) [^\r\n]+)\r?$", text, re.M)
    if not match:
        raise ValueError("Missing original Licensed Work copyright")
    return match.group(1).strip()

def change_license_text(source_license, apache):
    if "Apache License" not in apache or "Version 2.0" not in apache:
        raise ValueError("Missing canonical Apache 2.0 template")
    # Keep the canonical Apache license text intact. The preceding copyright
    # is the licensor's own attribution, not an additional license term.
    return first_party_copyright(source_license) + "\n\n" + apache

def eligible(entry,today):
    return today >= validate_entry(entry)
class Api:
    def __init__(self,repo,token):
        if not re.fullmatch(r"NoranBits/(Raven-AI-Company|Pseudo-Atlas)",repo):
            raise ValueError("Unexpected repository")
        self.base="https://api.github.com/repos/"+repo
        self.token=token
    def call(self,path,method="GET",payload=None,missing=False):
        req=urllib.request.Request(self.base+path,data=None if payload is None else json.dumps(payload).encode(),
            method=method,headers={"Authorization":"Bearer "+self.token,"Accept":"application/vnd.github+json","Content-Type":"application/json","User-Agent":"Raven-license-transition"})
        try:
            with urllib.request.urlopen(req,timeout=30) as resp:return json.load(resp)
        except urllib.error.HTTPError as error:
            if missing and error.code==404:return None
            raise
    def file(self,path,sha,missing=False):
        r=self.call("/contents/"+urllib.parse.quote(path)+"?ref="+sha,missing=missing)
        if r is None:return None
        return base64.b64decode(r["content"]).decode("utf-8")
def materialize(api,entry,today,apache):
    if not eligible(entry,today):return "NOT_DUE"
    source=entry["source_commit"]
    source_license=api.file("LICENSE",source)
    validate_license(source_license,entry)
    target_license=change_license_text(source_license,apache)
    repo=api.call("")
    # Scheduled GitHub runner is for public repositories only. Do not expose private history.
    if repo.get("private") is not False:return "PRIVATE_DEFERRED"
    head=api.call("/git/ref/heads/"+urllib.parse.quote(repo["default_branch"],safe=""))["object"]["sha"]
    comparison=api.call("/compare/"+source+"..."+head)
    if comparison.get("status") not in ("ahead","identical") or comparison.get("merge_base_commit",{}).get("sha")!=source:
        raise ValueError("Source is not verified in public default-branch history")
    branch="license/"+entry["edition"]+"-apache-2.0"
    existing=api.call("/git/ref/heads/"+branch,missing=True)
    if existing is not None:
        branch_sha=existing["object"]["sha"]
        current=api.call("/git/commits/"+branch_sha)
        current_license=api.file("LICENSE",branch_sha)
        current_notice=api.file("NOTICE",branch_sha,missing=True) or ""
        # Recognize an earlier legitimate transition without rewriting it.
        legacy=(current_license==apache and first_party_copyright(source_license) in current_notice)
        if (current_license==target_license or legacy) and [p["sha"] for p in current["parents"]]==[source]:
            return "ALREADY_DONE"
        raise ValueError("Existing branch differs; never overwrite")
    # Preserve the source tree, including any historical/upstream NOTICE
    # already present. Do not generate any new first-party NOTICE.
    parent=api.call("/git/commits/"+source)
    entries=[{"path":"LICENSE","mode":"100644","type":"blob","content":target_license}]
    readme=api.file("README.md",source,missing=True)
    if readme:
        # Update only the first-party direct license link; never replace dependency licenses.
        revised=readme.replace("[Business Source License 1.1](LICENSE)", "[Apache License 2.0](LICENSE)",1)
        if revised!=readme:
            entries.append({"path":"README.md","mode":"100644","type":"blob","content":revised})
    tree=api.call("/git/trees","POST",{"base_tree":parent["tree"]["sha"],"tree":entries})
    commit=api.call("/git/commits","POST",{"message":"Materialize Apache-2.0 changeover for "+entry["edition"],"tree":tree["sha"],"parents":[source]})
    api.call("/git/refs","POST",{"ref":"refs/heads/"+branch,"sha":commit["sha"]})
    observed=api.call("/git/ref/heads/"+branch)["object"]["sha"]
    if observed!=commit["sha"] or api.file("LICENSE",observed)!=target_license:
        raise ValueError("Readback mismatch")
    return "CREATED "+branch
def main():
    registry=json.loads((ROOT/"RELEASES.json").read_text())
    today=dt.datetime.now(dt.timezone.utc).date()
    apache=(ROOT/"Apache-2.0.txt").read_text()
    api=Api(os.environ["GITHUB_REPOSITORY"],os.environ["GITHUB_TOKEN"])
    for entry in registry["editions"]:
        print(entry["edition"],materialize(api,entry,today,apache))
if __name__=="__main__":main()
