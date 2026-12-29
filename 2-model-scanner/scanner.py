"""Find files in an AI model that can run code when the model is loaded. Nothing is ever loaded or executed.

python scanner.py path/to/folder
python scanner.py hf:owner/model            (reads from Hugging Face, saves nothing to disk)
Options: --report report.md
Exit code: 0 no code found, 1 needs review or incomplete, 2 dangerous
"""
import argparse
import io
import json
import pathlib
import pickle
import re
import struct
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

DANGEROUS, REVIEW, NOT_CHECKED, OK = "DANGEROUS", "REVIEW", "NOT CHECKED", "OK"
ORDER = (DANGEROUS, REVIEW, NOT_CHECKED, OK)

# Exact names that rebuild weights. Everything that is not on this list is reported.
SAFE = {("collections", "OrderedDict"), ("torch._utils", "_rebuild_tensor_v2"), ("torch._utils", "_rebuild_tensor"),
        ("torch._utils", "_rebuild_parameter"), ("torch", "Size"), ("torch", "device"),
        ("numpy", "dtype"), ("numpy", "ndarray"),
        ("numpy.core.multiarray", "_reconstruct"), ("numpy._core.multiarray", "_reconstruct"),
        ("numpy.core.multiarray", "scalar"), ("numpy._core.multiarray", "scalar")}
SAFE |= {("torch", kind + "Storage") for kind in
         "Float Double Half BFloat16 Long Int Short Char Byte Bool ComplexFloat ComplexDouble".split()}
SAFE |= {("torch", kind) for kind in
         "float16 float32 float64 bfloat16 int8 int16 int32 int64 uint8 bool complex64 complex128".split()}
DANGEROUS_MODULES = set("""os posix nt subprocess sys builtins __builtin__ importlib runpy pty socket shutil ctypes
    pickle _pickle code codeop commands webbrowser urllib http requests ftplib smtplib asyncio multiprocessing
    threading operator _operator functools types marshal tempfile pathlib io _io platform pip bdb pdb timeit
    cProfile profile doctest site signal""".split())
HARMLESS_BUILTINS = {"set", "frozenset", "list", "dict", "tuple", "int", "float", "bool", "str", "bytes",
                     "bytearray", "complex", "slice", "range", "object"}

PICKLE_NAMES = (".pkl", ".pickle", ".pt", ".pth", ".bin", ".ckpt", ".joblib", ".dat", ".npy", ".npz", ".pt2")
TEXT_NAMES = (".json", ".txt", ".md", ".model", ".jinja", ".gitattributes", ".gitignore", ".png", ".jpg", ".jpeg",
              ".svg", ".csv", ".yaml", ".yml", ".vocab", ".bpe", "license", "readme")
TORCH_MAGIC = 0x1950A86A20F9469CFC6C
MAX_HEADER = 100_000_000
MAX_REMOTE = 40_000_000  # most bytes read from one remote file


class Stub:
    """Stands in for every imported object, so a pickle can be followed without running anything."""
    def __new__(cls, *args, **kwargs):
        return object.__new__(cls)

    def __init__(self, *args, **kwargs):
        pass

    def __call__(self, *args, **kwargs):
        return Stub()

    def ignore(self, *args, **kwargs):
        pass

    __setitem__ = __setstate__ = append = extend = add = update = ignore


class Tracer(pickle._Unpickler):
    """Python's own pickle reader, with importing replaced by writing the name down."""
    def __init__(self, stream, found):
        super().__init__(stream)
        self.found = found

    def find_class(self, module, name):
        self.found.append((module, name))
        return type("Stub", (Stub,), {})

    def persistent_load(self, pid):
        return Stub()

    def get_extension(self, code):
        self.found.append(("copyreg extension", str(code)))
        self.append(Stub)


def judge(module, name):
    if (module, name) in SAFE:
        return OK
    root = module.split(".")[0]
    if root in ("builtins", "__builtin__") and name in HARMLESS_BUILTINS:
        return OK
    return DANGEROUS if root in DANGEROUS_MODULES else REVIEW


def scan_pickle(stream):
    """Follow every pickle in the stream. Returns [(verdict, reason)]."""
    found, notes, first, count = [], [], None, 0
    start = stream.tell()
    marked = stream.read(1) == b"\x80"
    stream.seek(start)
    while True:
        start = stream.tell()
        if not stream.read(1):
            break
        stream.seek(start)
        before = len(found)
        try:
            value = Tracer(stream, found).load()
        except OSError as error:  # the connection or the reading limit, not the pickle itself
            notes.append((NOT_CHECKED, f"could not be read to the end ({error})"))
            break
        except Exception as error:  # hostile input can fail in any way; what it imported first is already noted
            if count == 0 and not found and not marked:
                return [(NOT_CHECKED, "raw data, not a pickle")]
            if count == 0 or len(found) > before:
                notes.append((REVIEW, f"pickle is damaged or built unusually ({type(error).__name__}), "
                                      "code before the damage would still run"))
            else:
                notes.append((REVIEW, "data after the last pickle could not be read"))
            break
        first = value if count == 0 else first
        count += 1
        if first == TORCH_MAGIC and count == 5:  # old PyTorch layout: five pickles, then raw numbers
            break
    seen = [(judge(m, n), f"loading imports `{m}.{n}`") for m, n in dict.fromkeys(found)]
    return [f for f in seen if f[0] != OK] + notes or [(OK, "pickle, imports only what rebuilds weights")]


def read_member(archive, entry):
    with archive.open(entry) as member:
        member._expected_crc = None  # a wrong checksum must not hide a file: a model loader may not check it
        return member.read(MAX_HEADER)


def scan_zip(stream):
    findings = []
    with zipfile.ZipFile(stream) as archive:
        for entry in archive.infolist():
            name = entry.filename.lower()
            if name.endswith((".pkl", ".pickle")):
                findings += scan_pickle(io.BytesIO(read_member(archive, entry)))
            elif name.endswith(".npy"):
                findings += scan_npy(io.BytesIO(read_member(archive, entry)))
            elif name.endswith("config.json"):
                findings += scan_keras(read_member(archive, entry).decode("utf-8", "replace"))
            elif name.endswith(".py") or "/code/" in name:
                findings.append((REVIEW, f"archive contains code: `{entry.filename}`"))
    bad = [f for f in findings if f[0] != OK]
    return bad or findings[:1] or [(NOT_CHECKED, "archive without a known model layout")]


def scan_npy(stream):
    if stream.read(6) != b"\x93NUMPY":
        return [(REVIEW, "not a valid npy file")]
    major = stream.read(2)[0]
    size = struct.unpack("<H" if major == 1 else "<I", stream.read(2 if major == 1 else 4))[0]
    header = stream.read(min(size, MAX_HEADER)).decode("latin-1")
    if re.search(r"'descr':\s*'\|?O", header) or "'O'" in header or "'|O'" in header:
        return scan_pickle(stream)
    return [(OK, "numpy array of plain numbers")]


def scan_keras(text):
    if re.search(r'"class_name":\s*"(Lambda|TFOpLambda)"', text):
        return [(DANGEROUS, "Keras Lambda layer, which stores Python code inside the model")]
    return [(OK, "configuration, refers to no code")]


def scan_safetensors(stream, size):
    try:
        length = struct.unpack("<Q", stream.read(8))[0]
        if length > min(MAX_HEADER, size - 8):
            raise ValueError
        json.loads(stream.read(length))
    except (ValueError, struct.error):
        return [(REVIEW, "named safetensors but the header is not valid")]
    return [(OK, "safetensors, a format that holds only numbers")]


def scan_config(text):
    try:
        config = json.loads(text)
    except ValueError:
        return [(REVIEW, "not valid JSON")]
    if isinstance(config, dict) and config.get("auto_map"):
        target = json.dumps(config["auto_map"])
        return [(REVIEW, f"asks to run the author's own Python code (`trust_remote_code`): `{target[:160]}`")]
    return scan_keras(text)


def scan_file(name, stream, size):
    """The content decides, the name only helps: renaming a pickle must not hide it."""
    low = name.lower()
    head = stream.read(16)
    stream.seek(0)
    if low.endswith(".safetensors"):
        return scan_safetensors(stream, size)
    if head[:4] == b"PK\x03\x04":
        return scan_zip(stream)
    if head[:6] == b"\x93NUMPY":
        return scan_npy(stream)
    if head[:4] == b"GGUF":
        return [(OK, "GGUF, a format that holds numbers and text (its chat template was not checked)")]
    if head[:1] == b"\x80" and head[1:2] and head[1] <= 5 or low.endswith(PICKLE_NAMES):
        return scan_pickle(stream)
    if low.endswith(".py"):
        return [(REVIEW, "Python code, runs if the model is loaded with `trust_remote_code`")]
    if low.endswith((".exe", ".dll", ".so", ".dylib", ".sh", ".bat", ".ps1")) or head[:2] == b"MZ" \
            or head[:4] == b"\x7fELF":
        return [(REVIEW, "program or script, which a set of weights does not need")]
    if low.endswith("config.json"):
        return scan_config(stream.read(MAX_HEADER).decode("utf-8", "replace"))
    if low.endswith(TEXT_NAMES):
        return [(OK, "text or image")]
    return [(NOT_CHECKED, "format this scanner does not know")]


class HttpFile(io.RawIOBase):
    """A Hugging Face file, read in pieces, so a 5 GB model costs a few hundred kilobytes."""
    def __init__(self, url, size):
        self.url, self.size, self.position = url, size, 0
        self.cache, self.cache_start, self.step = b"", 0, 1 << 16
        self.total = 0

    def readable(self):
        return True

    seekable = readable

    def tell(self):
        return self.position

    def seek(self, offset, whence=0):
        self.position = offset + (0, self.position, self.size)[whence]
        return self.position

    def readinto(self, buffer):
        if self.size is not None and self.position >= self.size:
            return 0
        offset = self.position - self.cache_start
        if not 0 <= offset < len(self.cache):
            # reading on from the last part: fetch larger parts, up to 4 MB, so long files need few requests
            self.step = min(self.step * 4, 1 << 22) if self.cache and offset == len(self.cache) else 1 << 16
            self.cache, self.cache_start, offset = self.fetch(max(self.step, len(buffer))), self.position, 0
        data = self.cache[offset:offset + len(buffer)]
        buffer[:len(data)] = data
        self.position += len(data)
        return len(data)

    def fetch(self, count):
        count = min(count, 1 << 22, (self.size or 1 << 62) - self.position)
        if self.total + count > MAX_REMOTE:
            raise OSError("longer than the reading limit")
        request = urllib.request.Request(self.url, headers={
            "Range": f"bytes={self.position}-{self.position + count - 1}", "User-Agent": "model-scanner"})
        for attempt in range(6):
            try:
                with urllib.request.urlopen(request, timeout=60) as reply:
                    data = reply.read(count)
                    if reply.status == 206:
                        self.size = int(reply.headers["Content-Range"].rsplit("/", 1)[1])
                    elif self.position == 0 and not reply.read(1):  # the server sent the whole, small file
                        self.size = len(data)
                    else:
                        raise OSError("server does not send parts of files")
                self.total += len(data)
                return data
            except urllib.error.HTTPError as error:
                if error.code == 416:  # empty file, or the end
                    return b""
                if error.code not in (429, 500, 502, 503, 504) or attempt == 5:
                    raise
                wait = re.search(r"t=(\d+)", error.headers.get("RateLimit", ""))  # seconds until requests are allowed again
                time.sleep(min(int(wait[1]) + 1 if wait else 10 * 2 ** attempt, 310))
            except (TimeoutError, ConnectionError, urllib.error.URLError):
                if attempt == 5:
                    raise
                time.sleep(2 ** attempt)


def list_folder(target):
    root = pathlib.Path(target)
    if not root.exists():
        raise SystemExit(f"{target} does not exist")
    files = [root] if root.is_file() else sorted(p for p in root.rglob("*") if p.is_file())
    return [(p.name if p == root else p.relative_to(root).as_posix(), p.stat().st_size,
             lambda p=p: open(p, "rb")) for p in files], "local files"


def list_hugging_face(repo):
    request = urllib.request.Request(f"https://huggingface.co/api/models/{urllib.parse.quote(repo)}?blobs=true",
                                     headers={"User-Agent": "model-scanner"})
    with urllib.request.urlopen(request, timeout=60) as reply:
        info = json.load(reply)
    base = f"https://huggingface.co/{urllib.parse.quote(repo)}/resolve/{info['sha']}/"
    files = []
    for item in info["siblings"]:
        name, size = item["rfilename"], item.get("size") or 0
        url = base + urllib.parse.quote(name)
        files.append((name, size, lambda url=url, size=size: io.BufferedReader(HttpFile(url, size), 1 << 18)))
    return files, f"commit {info['sha']}"


def scan(target):
    files, version = list_hugging_face(target[3:]) if target.startswith("hf:") else list_folder(target)

    def one(item):
        name, size, open_it = item
        try:
            with open_it() as stream:
                findings = scan_file(name, stream, size)
        except Exception as error:  # a file that cannot be read must never count as safe
            findings = [(NOT_CHECKED, f"could not be read ({type(error).__name__}: {error})")]
        return {"file": name, "size": size, "verdict": min((f[0] for f in findings), key=ORDER.index),
                "reasons": [f[1] for f in findings if f[0] != OK] or [findings[0][1]]}

    with ThreadPoolExecutor(8) as pool:
        rows = sorted(pool.map(one, files), key=lambda r: (ORDER.index(r["verdict"]), r["file"]))
    if not rows:
        raise SystemExit("no files found")
    return {"target": target, "version": version, "files": rows, "verdict": rows[0]["verdict"]}


MEANING = {
    DANGEROUS: "**Do not load this model.** At least one file runs code that has nothing to do with weights.",
    REVIEW: "**Do not load the files marked REVIEW yet.** They can run code, or are not what they claim. "
            "Read the reasons first.",
    NOT_CHECKED: "**No verdict.** Nothing bad was found, but some files could not be checked.",
    OK: "**No code found that runs on loading.** This says nothing about how the model behaves or answers.",
}


def report(result):
    lines = [f"# Scan of {result['target']}", "", f"Checked: {result['version']}, {len(result['files'])} files", "",
             f"## Verdict: {result['verdict']}", "", MEANING[result["verdict"]], ""]
    safe_copy = any(r["file"].endswith(".safetensors") and r["verdict"] == OK for r in result["files"])
    if safe_copy and result["verdict"] != OK:
        lines += ["The model also has safetensors files that passed. Loading only those "
                  "(`use_safetensors=True`, no `trust_remote_code`) avoids the pickle files.", ""]
    lines += ["| File | Size | Result | Why |", "|---|---|---|---|"]
    for r in result["files"]:
        why = "; ".join(r["reasons"]).replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {r['file']} | {r['size']:,} | {r['verdict']} | {why} |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Find code that runs when an AI model is loaded.")
    parser.add_argument("target", help="folder, file, or hf:owner/model")
    parser.add_argument("--report", help="write a Markdown report to this file")
    args = parser.parse_args()
    result = scan(args.target)
    text = report(result)
    if args.report:
        pathlib.Path(args.report).write_text(text, encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)
    sys.exit({DANGEROUS: 2, REVIEW: 1, NOT_CHECKED: 1, OK: 0}[result["verdict"]])


if __name__ == "__main__":
    main()
