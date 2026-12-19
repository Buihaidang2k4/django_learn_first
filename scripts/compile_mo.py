"""Biên dịch các file .po trong locale/ sang .mo (không cần cài GNU gettext/msgfmt)."""
import ast
import struct
from pathlib import Path


def parse_po(po_path: Path) -> dict[bytes, bytes]:
    messages: dict[str, str] = {}
    current_id: list[str] | None = None
    current_str: list[str] | None = None
    section: str | None = None

    def flush() -> None:
        if current_id is not None and current_str is not None:
            msgid = "".join(current_id)
            msgstr = "".join(current_str)
            if msgstr:
                messages[msgid] = msgstr

    for raw_line in po_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("msgid "):
            flush()
            current_id = [ast.literal_eval(line[6:].strip())]
            current_str = None
            section = "id"
        elif line.startswith("msgstr "):
            current_str = [ast.literal_eval(line[7:].strip())]
            section = "str"
        elif line.startswith('"') and line.endswith('"'):
            text = ast.literal_eval(line)
            if section == "id" and current_id is not None:
                current_id.append(text)
            elif section == "str" and current_str is not None:
                current_str.append(text)

    flush()
    return {k.encode("utf-8"): v.encode("utf-8") for k, v in messages.items()}


def write_mo(messages: dict[bytes, bytes], mo_path: Path) -> None:
    keys = sorted(messages.keys())
    offsets: list[tuple[int, int, int, int]] = []
    ids_buf = bytearray()
    strs_buf = bytearray()

    for k in keys:
        v = messages[k]
        offsets.append((len(k), len(ids_buf), len(v), len(strs_buf)))
        ids_buf.extend(k + b"\x00")
        strs_buf.extend(v + b"\x00")

    keystart = 7 * 4 + 16 * len(keys)
    valstart = keystart + len(ids_buf)

    koffsets = []
    voffsets = []
    for klen, koff, vlen, voff in offsets:
        koffsets.extend((klen, koff + keystart))
        voffsets.extend((vlen, voff + valstart))

    header = struct.pack(
        "Iiiiiii",
        0x950412DE,  # magic
        0,           # version
        len(keys),   # number of entries
        7 * 4,       # start of key index
        7 * 4 + len(keys) * 8,  # start of value index
        0,           # hash table size
        0,           # hash table offset
    )
    output = header + struct.pack(f"{len(koffsets)}i", *koffsets) + struct.pack(f"{len(voffsets)}i", *voffsets) + ids_buf + strs_buf
    mo_path.write_bytes(output)


def main() -> None:
    locale_dir = Path(__file__).resolve().parent.parent / "locale"
    for po_file in locale_dir.glob("*/LC_MESSAGES/*.po"):
        mo_file = po_file.with_suffix(".mo")
        messages = parse_po(po_file)
        write_mo(messages, mo_file)
        print(f"Compiled {po_file.relative_to(locale_dir.parent)} -> {mo_file.relative_to(locale_dir.parent)}")


if __name__ == "__main__":
    main()
