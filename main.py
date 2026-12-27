"""make.fun single-image entry: copy artwork.png to /output/entry.png.

Validates the PNG (signature, IHDR 1024x1024, size cap) before writing
atomically via temp file + os.replace. Output path overridable via argv[1].
"""
import os
import struct
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "artwork.png"
PNG_SIG = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1048576
EXPECTED = (1024, 1024)


def validate(data: bytes) -> None:
    if len(data) > MAX_BYTES:
        raise ValueError("artwork too large")
    if not data.startswith(PNG_SIG):
        raise ValueError("bad PNG signature")
    pos = 8
    saw_ihdr = False
    saw_iend = False
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        end = pos + 8 + length + 4
        if end > len(data):
            raise ValueError("truncated PNG chunk")
        if ctype == b"IHDR":
            if length != 13 or saw_ihdr:
                raise ValueError("bad IHDR")
            width, height = struct.unpack(">II", data[pos + 8:pos + 16])
            if (width, height) != EXPECTED:
                raise ValueError(f"bad dimensions {width}x{height}")
            saw_ihdr = True
        elif ctype == b"IEND":
            saw_iend = True
            break
        pos = end
    if not saw_ihdr:
        raise ValueError("missing IHDR")
    if not saw_iend:
        raise ValueError("truncated PNG: no IEND")


def main() -> int:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/output/entry.png")
    try:
        data = SRC.read_bytes()
        validate(data)
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".entry.", dir=str(out.parent))
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, out)
    except OSError as e:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
