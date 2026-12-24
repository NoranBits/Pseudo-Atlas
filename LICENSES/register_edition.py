"""Owner-authorized release preparation and date registration; never publishes."""
import argparse, datetime as dt, json, re, subprocess
from pathlib import Path
from transition import validate_entry, validate_license
ROOT=Path(__file__).resolve().parents[1]
def plus_four(d):
    try:return d.replace(year=d.year+4)
    except ValueError:return d.replace(year=d.year+4,day=28)
def cron_lines(editions):
    dates=sorted({(dt.date.fromisoformat(x["change_date"]).month,dt.date.fromisoformat(x["change_date"]).day) for x in editions})
    return "\n".join(f"    - cron: '17 6 {day} {month} *'" for month,day in dates)
def update_schedule(text,editions):
    return re.sub(r"(?m)(?<=  schedule:\n)(?:    - cron: '[^']+'\n)+",cron_lines(editions)+"\n",text,count=1)
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=("prepare","register"))
    parser.add_argument("--edition",required=True)
    parser.add_argument("--release-date",type=dt.date.fromisoformat,required=True)
    parser.add_argument("--commit")
    args=parser.parse_args()
    date=plus_four(args.release_date).isoformat()
    entry={"edition":args.edition,"source_commit":args.commit or "0"*40,"change_date":date,"change_license":"Apache-2.0"}
    validate_entry(entry)
    if args.mode=="prepare":
        path=ROOT/"LICENSE"; old=path.read_text()
        if not old.startswith("Business Source License 1.1") or "Change License:       Apache License, Version 2.0" not in old:raise ValueError("Unexpected root license")
        new,n=re.subn(r"(?m)^Change Date:\s*\d{4}-\d{2}-\d{2}$","Change Date:          "+date,old,count=1)
        if n!=1:raise ValueError("Change Date missing")
        new,n=re.subn(r"(?m)^Licensed Work:.*?— .*? edition$",
                   lambda m:m.group(0).split("—")[0]+"— "+args.edition+" edition",new,count=1)
        if n!=1:raise ValueError("Licensed Work edition missing")
        path.write_text(new)
        print("Prepared local LICENSE only; review and commit release source before register.")
    else:
        if not args.commit:raise ValueError("Register requires the exact source commit after prepare")
        exact=subprocess.check_output(["git","-C",str(ROOT),"show",args.commit+":LICENSE"],text=True)
        validate_license(exact,entry)
        if "— "+args.edition+" edition" not in exact:raise ValueError("Edition mismatch")
        registry_path=ROOT/"LICENSES/RELEASES.json"
        registry=json.loads(registry_path.read_text())
        previous=next((x for x in registry["editions"] if x["edition"]==args.edition),None)
        if previous is not None:
            if previous!=entry:raise ValueError("Never redate an existing edition")
            print("Already registered");return
        registry["editions"].append(entry)
        workflow_path=ROOT/".github/workflows/license-transition.yml"
        before=workflow_path.read_text(); after=update_schedule(before,registry["editions"])
        if before==after and cron_lines(registry["editions"]) not in before:raise ValueError("Schedule marker missing")
        registry_path.write_text(json.dumps(registry,indent=2)+"\n");workflow_path.write_text(after)
        print("Registered immutable edition; review and commit registry/workflow. No publication performed.")
if __name__=="__main__":main()
