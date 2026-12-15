"""Run native Capstone contract adapter regression from pinned source."""
from pathlib import Path
from types import SimpleNamespace
import hashlib
import json
from logix.contract_runner import run_all
from logix.harness import load_parts
from starter.contracts import check_contract, contract_matrix

ROOT = Path(__file__).resolve().parent

def main():
    manifest = json.loads((ROOT / "source_manifest.json").read_text(encoding="utf8"))
    for name, meta in manifest["files"].items():
        blob = (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
        assert hashlib.sha256(blob).hexdigest() == meta["sha256"], name
    cases = json.loads((ROOT / "contract_cases.json").read_text(encoding="utf8"))
    parts = load_parts("stretch.my_product")
    before_parts = {**parts, "receipt": SimpleNamespace(parse=parts["receipt"].parse_before)}
    def measure(selected):
        rows = []
        for r in run_all(cases, selected):
            violations = check_contract(r["boundary"], r["output"], r["case"])
            rows.append({"id": r["id"], "boundary": r["boundary"], "kind": r["kind"],
                         "violations": violations, "error": r["error"], "output": r["output"]})
        return {**contract_matrix(rows), "cases": rows}
    before, after = measure(before_parts), measure(parts)
    result = {"source_commit": manifest["commit"], "baseline": before, "current": after,
              "matrix": after["matrix"], "all_pass": after["all_pass"], "failing": after["failing"]}
    out = ROOT.parent / "results" / "stretch_contracts.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8")
    for name, stage in (("before", before), ("after", after)):
        print(name, sum(not c["violations"] for c in stage["cases"]), "/", len(cases), stage["failing"])
        for c in stage["cases"]:
            if c["violations"]:
                print(c["id"], c["violations"], c["error"])
    assert before["failing"] and after["all_pass"]
if __name__ == "__main__":
    main()
