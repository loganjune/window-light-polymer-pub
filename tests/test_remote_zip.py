import io
import tempfile
import struct
import unittest
import zipfile
from pathlib import Path

from window_light_polymer.remote_zip import (
    _copy_member_stream,
    inventory_local_member,
    parse_central_directory,
)


class RemoteZipTests(unittest.TestCase):
    def test_parses_standard_central_directory_and_decompresses_member(self):
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as handle:
            handle.writestr("folder/example.txt", b"polyurethane" * 100)
        payload = archive.getvalue()
        eocd = payload.rfind(b"PK\x05\x06")
        values = struct.unpack_from("<4s4H2LH", payload, eocd)
        entries = parse_central_directory(payload[values[6] : values[6] + values[5]], values[3])
        self.assertEqual("folder/example.txt", entries[0].name)

        local = entries[0].local_header_offset
        header = struct.unpack_from("<4s5H3L2H", payload, local)
        start = local + 30 + header[9] + header[10]
        compressed = io.BytesIO(payload[start : start + entries[0].compressed_size])
        output = io.BytesIO()
        crc, size, _ = _copy_member_stream(compressed, output, entries[0].method)
        self.assertEqual(b"polyurethane" * 100, output.getvalue())
        self.assertEqual(entries[0].crc32, crc)
        self.assertEqual(entries[0].uncompressed_size, size)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            destination = root / entries[0].name
            destination.parent.mkdir(parents=True)
            destination.write_bytes(output.getvalue())
            inventory = inventory_local_member(entries[0], destination, root)
            self.assertEqual(entries[0].name, inventory["path"])
            self.assertEqual(64, len(inventory["sha256"]))


if __name__ == "__main__":
    unittest.main()
