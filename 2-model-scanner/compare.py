"""Give the same pickles to this scanner, picklescan and ModelScan. Nothing is loaded.

FOLDER holds .pkl files, for example those kept by survey.py --keep.

python compare.py picklescan FOLDER   prints JSON; needs: pip install picklescan
python compare.py modelscan FOLDER    prints JSON; needs: pip install modelscan (Python 3.12 or older)
python compare.py own FOLDER          prints JSON
"""
import json
import pathlib
import sys


def own(folder):
    import scanner
    return {p.name: min((f[0] for f in scanner.scan_pickle(open(p, "rb"))), key=scanner.ORDER.index)
            for p in sorted(folder.glob("*.pkl"))}


def with_picklescan(folder):
    import io
    from picklescan.scanner import scan_pickle_bytes
    result = {}
    for path in sorted(folder.glob("*.pkl")):
        found = scan_pickle_bytes(io.BytesIO(path.read_bytes()), path.name)
        levels = {g.safety.value for g in found.globals}
        result[path.name] = "DANGEROUS" if "dangerous" in levels else "REVIEW" if "suspicious" in levels else \
            "NOT CHECKED" if found.scan_err else "OK"
    return result


def with_modelscan(folder):
    from modelscan.modelscan import ModelScan
    result = {}
    for path in sorted(folder.glob("*.pkl")):
        found = ModelScan().scan(str(path))
        levels = {i["severity"] for i in found["issues"]}
        result[path.name] = "DANGEROUS" if levels & {"CRITICAL", "HIGH"} else "REVIEW" if levels else \
            "NOT CHECKED" if found["errors"] or not found["summary"]["scanned"]["total_scanned"] else "OK"
    return result


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("own", "picklescan", "modelscan"):
        sys.exit(__doc__)
    where = pathlib.Path(sys.argv[2])
    print(json.dumps({"own": own, "picklescan": with_picklescan, "modelscan": with_modelscan}[sys.argv[1]](where)))
