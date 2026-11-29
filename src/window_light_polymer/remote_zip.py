"""List and extract selected members from a large remote ZIP using HTTP ranges."""

from __future__ import annotations

import argparse
import binascii
import hashlib
import json
import re
import struct
import urllib.request
import zlib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import BinaryIO, Iterable


@dataclass(frozen=True)
class RemoteZipEntry:
    name: str
    method: int
    crc32: int
    compressed_size: int
    uncompressed_size: int
    local_header_offset: int


def _request_range(url: str, start: int, end: int):
    request = urllib.request.Request(
        url,
        headers={
            "Range": f"bytes={start}-{end}",
            "User-Agent": "window-light-polymer/0.1",
        },
    )
    response = urllib.request.urlopen(request, timeout=180)
    if getattr(response, "status", None) != 206:
        response.close()
        raise ValueError("Remote archive server did not honor the HTTP range request.")
    return response


def _read_range(url: str, start: int, end: int) -> bytes:
    with _request_range(url, start, end) as response:
        payload = response.read()
    expected = end - start + 1
    if len(payload) != expected:
        raise ValueError(f"Short HTTP range response: expected {expected}, received {len(payload)}.")
    return payload


def _zip64_directory(tail: bytes, tail_start: int) -> tuple[int, int, int] | None:
    locator_offset = tail.rfind(b"PK\x06\x07")
    if locator_offset < 0:
        return None
    _, _, zip64_offset, _ = struct.unpack_from("<4sLQL", tail, locator_offset)
    relative = zip64_offset - tail_start
    if relative < 0 or relative + 56 > len(tail):
        return None
    values = struct.unpack_from("<4sQ2H2L4Q", tail, relative)
    if values[0] != b"PK\x06\x06":
        raise ValueError("Invalid ZIP64 end-of-central-directory record.")
    return int(values[6]), int(values[8]), int(values[9])


def _ordinary_directory(tail: bytes) -> tuple[int, int, int] | None:
    offset = tail.rfind(b"PK\x05\x06")
    if offset < 0:
        return None
    values = struct.unpack_from("<4s4H2LH", tail, offset)
    if values[3] == 0xFFFF or values[5] == 0xFFFFFFFF or values[6] == 0xFFFFFFFF:
        return None
    return int(values[3]), int(values[5]), int(values[6])


def _zip64_values(extra: bytes, uncompressed: int, compressed: int, local_offset: int) -> tuple[int, int, int]:
    cursor = 0
    payload = None
    while cursor + 4 <= len(extra):
        field_id, length = struct.unpack_from("<HH", extra, cursor)
        field = extra[cursor + 4 : cursor + 4 + length]
        cursor += 4 + length
        if field_id == 1:
            payload = field
            break
    if payload is None:
        if 0xFFFFFFFF in (uncompressed, compressed, local_offset):
            raise ValueError("ZIP64 entry is missing its extended information field.")
        return uncompressed, compressed, local_offset
    cursor = 0
    values = [uncompressed, compressed, local_offset]
    for index, value in enumerate(values):
        if value == 0xFFFFFFFF:
            if cursor + 8 > len(payload):
                raise ValueError("Truncated ZIP64 extended information field.")
            values[index] = struct.unpack_from("<Q", payload, cursor)[0]
            cursor += 8
    return int(values[0]), int(values[1]), int(values[2])


def parse_central_directory(payload: bytes, expected_entries: int) -> list[RemoteZipEntry]:
    entries: list[RemoteZipEntry] = []
    cursor = 0
    while cursor < len(payload) and len(entries) < expected_entries:
        if payload[cursor : cursor + 4] != b"PK\x01\x02":
            raise ValueError(f"Invalid central-directory signature at byte {cursor}.")
        values = struct.unpack_from("<4s6H3L5H2L", payload, cursor)
        method = values[4]
        crc32 = values[7]
        compressed = values[8]
        uncompressed = values[9]
        name_length, extra_length, comment_length = values[10], values[11], values[12]
        local_offset = values[16]
        start = cursor + 46
        name_bytes = payload[start : start + name_length]
        extra = payload[start + name_length : start + name_length + extra_length]
        uncompressed, compressed, local_offset = _zip64_values(
            extra, uncompressed, compressed, local_offset
        )
        entries.append(
            RemoteZipEntry(
                name=name_bytes.decode("utf-8"),
                method=method,
                crc32=crc32,
                compressed_size=compressed,
                uncompressed_size=uncompressed,
                local_header_offset=local_offset,
            )
        )
        cursor += 46 + name_length + extra_length + comment_length
    if len(entries) != expected_entries:
        raise ValueError(f"Expected {expected_entries} ZIP entries, parsed {len(entries)}.")
    return entries


def read_remote_index(url: str, archive_size: int, tail_size: int = 131072) -> list[RemoteZipEntry]:
    tail_size = min(tail_size, archive_size)
    tail_start = archive_size - tail_size
    tail = _read_range(url, tail_start, archive_size - 1)
    directory = _zip64_directory(tail, tail_start) or _ordinary_directory(tail)
    if directory is None:
        raise ValueError("Could not locate the ZIP central directory.")
    count, size, offset = directory
    if offset >= tail_start and offset + size <= archive_size:
        payload = tail[offset - tail_start : offset - tail_start + size]
    else:
        payload = _read_range(url, offset, offset + size - 1)
    return parse_central_directory(payload, count)


def _copy_member_stream(source: BinaryIO, destination: BinaryIO, method: int) -> tuple[int, int, str]:
    decompressor = zlib.decompressobj(-zlib.MAX_WBITS) if method == 8 else None
    crc = 0
    size = 0
    digest = hashlib.sha256()
    for chunk in iter(lambda: source.read(1024 * 1024), b""):
        output = decompressor.decompress(chunk) if decompressor else chunk
        if output:
            destination.write(output)
            crc = binascii.crc32(output, crc)
            digest.update(output)
            size += len(output)
    if decompressor:
        output = decompressor.flush()
        destination.write(output)
        crc = binascii.crc32(output, crc)
        digest.update(output)
        size += len(output)
    return crc & 0xFFFFFFFF, size, digest.hexdigest()


def extract_remote_member(url: str, entry: RemoteZipEntry, output_root: Path) -> dict[str, object]:
    if entry.name.endswith("/"):
        raise ValueError("Directory entries cannot be extracted as files.")
    if entry.method not in {0, 8}:
        raise ValueError(f"Unsupported ZIP compression method {entry.method} for {entry.name}.")
    header = _read_range(url, entry.local_header_offset, entry.local_header_offset + 65535)
    if header[:4] != b"PK\x03\x04":
        raise ValueError(f"Invalid local ZIP header for {entry.name}.")
    values = struct.unpack_from("<4s5H3L2H", header, 0)
    name_length, extra_length = values[9], values[10]
    data_start = entry.local_header_offset + 30 + name_length + extra_length
    destination = (output_root / entry.name).resolve()
    root = output_root.resolve()
    if root not in destination.parents:
        raise ValueError(f"Unsafe ZIP member path: {entry.name}.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_suffix(destination.suffix + ".part")
    with _request_range(url, data_start, data_start + entry.compressed_size - 1) as source:
        with partial.open("wb") as output:
            crc32, size, sha256 = _copy_member_stream(source, output, entry.method)
    if size != entry.uncompressed_size or crc32 != entry.crc32:
        partial.unlink(missing_ok=True)
        raise ValueError(
            f"Integrity failure for {entry.name}: size {size}/{entry.uncompressed_size}, "
            f"CRC {crc32:08x}/{entry.crc32:08x}."
        )
    partial.replace(destination)
    result = asdict(entry)
    result.update({"path": str(destination.relative_to(root)), "sha256": sha256})
    return result


def inventory_local_member(entry: RemoteZipEntry, destination: Path, output_root: Path) -> dict[str, object]:
    """Verify and inventory a previously extracted member before reusing it."""
    crc = 0
    size = 0
    digest = hashlib.sha256()
    with destination.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            crc = binascii.crc32(chunk, crc)
            digest.update(chunk)
            size += len(chunk)
    if size != entry.uncompressed_size or (crc & 0xFFFFFFFF) != entry.crc32:
        raise ValueError(f"Existing file failed ZIP integrity verification: {destination}.")
    result = asdict(entry)
    result.update(
        {
            "path": str(destination.resolve().relative_to(output_root.resolve())),
            "sha256": digest.hexdigest(),
        }
    )
    return result


def select_entries(entries: Iterable[RemoteZipEntry], patterns: Iterable[str]) -> list[RemoteZipEntry]:
    compiled = [re.compile(pattern) for pattern in patterns]
    return [entry for entry in entries if not entry.name.endswith("/") and any(p.search(entry.name) for p in compiled)]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--size", type=int, required=True)
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--match", action="append", default=[])
    parser.add_argument("--output-dir", type=Path, default=Path("data/md"))
    parser.add_argument("--manifest", type=Path)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    entries = read_remote_index(args.url, args.size)
    selected = select_entries(entries, args.match) if args.match else entries
    if args.list:
        for entry in selected:
            print(f"{entry.uncompressed_size}\t{entry.compressed_size}\t{entry.name}")
        return
    if not args.match:
        raise SystemExit("At least one --match expression is required for extraction.")
    results = []
    for entry in selected:
        destination = args.output_dir / entry.name
        if destination.is_file() and destination.stat().st_size == entry.uncompressed_size:
            print(f"Verifying present file: {entry.name}", flush=True)
            results.append(inventory_local_member(entry, destination, args.output_dir))
        else:
            print(f"Extracting: {entry.name} ({entry.compressed_size:,} compressed bytes)", flush=True)
            results.append(extract_remote_member(args.url, entry, args.output_dir))
        if args.manifest is not None:
            args.manifest.parent.mkdir(parents=True, exist_ok=True)
            manifest = {
                "url": args.url,
                "archive_size_bytes": args.size,
                "selection_patterns": args.match,
                "files": results,
            }
            args.manifest.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
