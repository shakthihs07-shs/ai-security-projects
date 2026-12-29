"""python -m unittest. The dangerous samples are built here and only create a marker file."""
import io
import json
import os
import pathlib
import pickle
import struct
import tempfile
import unittest
import zipfile
from unittest import mock

import scanner


class Payload:
    """What an attacker hides in a model file. Here it only creates an empty folder."""
    def __init__(self, marker):
        self.marker = marker

    def __reduce__(self):
        return os.mkdir, (self.marker,)


def torch_zip(data):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        archive.writestr("model/data.pkl", data)
    return out.getvalue()


class ScannerTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = pathlib.Path(folder.name)
        self.marker = self.dir / "code_ran"

    def verdict(self, name, data):
        model = self.dir / "model"
        model.mkdir(exist_ok=True)
        path = model / name
        path.write_bytes(data)
        result = scanner.scan(str(path))
        self.assertFalse(self.marker.exists(), "the scanner ran the payload")
        return result["verdict"]

    def test_loading_runs_code_and_scanning_does_not(self):
        for protocol in range(6):
            data = pickle.dumps({"weights": [1.0], "x": Payload(str(self.marker))}, protocol)
            self.assertEqual(self.verdict("model.pkl", data), scanner.DANGEROUS)
            pickle.loads(data)  # the proof that the sample is real
            self.assertTrue(self.marker.exists())
            self.marker.rmdir()

    def test_hidden_payloads(self):
        bad = pickle.dumps(Payload(str(self.marker)))
        self.assertEqual(self.verdict("pytorch_model.bin", torch_zip(bad)), scanner.DANGEROUS)
        broken = bytearray(torch_zip(bad))
        for at in (14, broken.rindex(b"PK\x01\x02") + 16):  # the checksum, stored twice
            broken[at] ^= 0xFF
        with self.assertRaises(zipfile.BadZipFile):
            zipfile.ZipFile(io.BytesIO(broken)).read("model/data.pkl")
        self.assertEqual(self.verdict("pytorch_model.bin", bytes(broken)), scanner.DANGEROUS)
        self.assertEqual(self.verdict("harmless.txt", bad), scanner.DANGEROUS)          # renamed
        self.assertEqual(self.verdict("a.pkl", bad[:-1] + b"\xff"), scanner.DANGEROUS)  # runs, then breaks
        self.assertEqual(self.verdict("a.pkl", pickle.dumps([1]) + bad), scanner.DANGEROUS)  # second pickle
        # the function name is put together from the memo instead of written next to the call
        memo = b"\x80\x04\x8c\x02os\x94\x8c\x05mkdir\x940h\x00h\x01\x93."
        self.assertEqual(self.verdict("a.pkl", memo), scanner.DANGEROUS)
        header = b"{'descr': '|O', 'fortran_order': False, 'shape': (1,), }\n"
        npy = b"\x93NUMPY\x01\x00" + struct.pack("<H", len(header)) + header + bad
        self.assertEqual(self.verdict("a.npy", npy), scanner.DANGEROUS)

    def test_unknown_import_is_not_called_safe(self):
        self.assertEqual(self.verdict("a.pkl", b"csome_package\nthing\n."), scanner.REVIEW)
        self.assertEqual(self.verdict("a.pkl", b"ctorch.hub\nload\n."), scanner.REVIEW)

    def test_clean_files(self):
        weights = b"\x80\x02ccollections\nOrderedDict\n)R."
        self.assertEqual(self.verdict("pytorch_model.bin", torch_zip(weights)), scanner.OK)
        header = b'{"w":{"dtype":"F32","shape":[1],"data_offsets":[0,4]}}'
        good = struct.pack("<Q", len(header)) + header + b"\0\0\0\0"
        self.assertEqual(self.verdict("model.safetensors", good), scanner.OK)

    def test_a_broken_connection_is_not_a_verdict(self):
        class Cut(io.BytesIO):
            def read(self, size=-1):
                if self.tell() > 5:
                    raise OSError("cut off")
                return super().read(size)

        self.assertEqual(scanner.scan_pickle(Cut(pickle.dumps(list(range(99)))))[0][0], scanner.NOT_CHECKED)

    def test_fake_safetensors(self):
        self.assertEqual(self.verdict("model.safetensors", pickle.dumps(Payload("x"))), scanner.REVIEW)

    def test_code_outside_pickles(self):
        auto = json.dumps({"auto_map": {"AutoModel": "modeling_x.X"}}).encode()
        self.assertEqual(self.verdict("config.json", auto), scanner.REVIEW)
        self.assertEqual(self.verdict("modeling_x.py", b"import os"), scanner.REVIEW)
        keras = io.BytesIO()
        with zipfile.ZipFile(keras, "w") as archive:
            archive.writestr("config.json", '{"layers": [{"class_name": "Lambda"}]}')
        self.assertEqual(self.verdict("model.keras", keras.getvalue()), scanner.DANGEROUS)

    def test_unknown_or_unreadable_is_not_safe(self):
        self.assertEqual(self.verdict("model.h5", b"\x89HDF\r\n\x1a\n"), scanner.NOT_CHECKED)
        self.assertEqual(self.verdict("raw.bin", b"\x01\x02\x03\x04" * 9), scanner.NOT_CHECKED)
        self.assertEqual(self.verdict("broken.bin", b"PK\x03\x04 broken"), scanner.NOT_CHECKED)

    def test_reading_in_parts_gives_the_same_bytes(self):
        content = os.urandom(3_000_000)
        requests = []

        class Reply(io.BytesIO):
            status = 206

        def answer(request, timeout):
            start, end = map(int, request.headers["Range"][6:].split("-"))
            requests.append(end - start + 1)
            reply = Reply(content[start:end + 1])
            reply.headers = {"Content-Range": f"bytes {start}-{end}/{len(content)}"}
            return reply

        with mock.patch("urllib.request.urlopen", answer):
            stream = io.BufferedReader(scanner.HttpFile("https://example.invalid", None), 1 << 16)
            self.assertEqual(stream.read(10), content[:10])
            stream.seek(-100, 2)
            self.assertEqual(stream.read(), content[-100:])
            stream.seek(5)
            self.assertEqual(b"".join(iter(lambda: stream.read(70_001), b"")), content[5:])
            self.assertLess(len(requests), 12)
            short = scanner.HttpFile("https://example.invalid", None)
            short.read(16)
            short.seek(0)
            self.assertEqual(io.BufferedReader(short).read(scanner.MAX_HEADER), content)  # asking for more is fine
            with mock.patch.object(scanner, "MAX_REMOTE", 1_000_000), self.assertRaisesRegex(OSError, "limit"):
                io.BufferedReader(scanner.HttpFile("https://example.invalid", None)).read()


if __name__ == "__main__":
    unittest.main()
