#!/usr/bin/env python3
"""Generate Code 128-B barcodes as black/white PNG files."""

from __future__ import annotations

import argparse
import struct
import sys
import zlib
from pathlib import Path


PATTERNS = [
    "212222", "222122", "222221", "121223", "121322", "131222", "122213",
    "122312", "132212", "221213", "221312", "231212", "112232", "122132",
    "122231", "113222", "123122", "123221", "223211", "221132", "221231",
    "213212", "223112", "312131", "311222", "321122", "321221", "312212",
    "322112", "322211", "212123", "212321", "232121", "111323", "131123",
    "131321", "112313", "132113", "132311", "211313", "231113", "231311",
    "112133", "112331", "132131", "113123", "113321", "133121", "313121",
    "211331", "231131", "213113", "213311", "213131", "311123", "311321",
    "331121", "312113", "312311", "332111", "314111", "221411", "431111",
    "111224", "111422", "121124", "121421", "141122", "141221", "112214",
    "112412", "122114", "122411", "142112", "142211", "241211", "221114",
    "413111", "241112", "134111", "111242", "121142", "121241", "114212",
    "124112", "124211", "411212", "421112", "421211", "212141", "214121",
    "412121", "111143", "111341", "131141", "114113", "114311", "411113",
    "411311", "113141", "114131", "311141", "411131", "211412", "211214",
    "211232", "2331112",
]

START_B = 104
STOP = 106

FONT_5X7 = {
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "/": ["00001", "00010", "00100", "01000", "10000", "00000", "00000"],
    ":": ["00000", "01100", "01100", "00000", "01100", "01100", "00000"],
    "_": ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "10000", "11110", "00001", "00001", "11110"],
    "6": ["01110", "10000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00001", "00001", "00001", "00001", "10001", "10001", "01110"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
}


def encode_code128_b(data: str) -> list[int]:
    if not data:
        raise ValueError("data must not be empty")

    codes: list[int] = [START_B]
    for char in data:
        code = ord(char) - 32
        if not 0 <= code <= 94:
            raise ValueError(
                f"character {char!r} is not supported by Code 128-B; use ASCII 32-126"
            )
        codes.append(code)

    checksum = START_B
    for index, code in enumerate(codes[1:], start=1):
        checksum += index * code
    codes.append(checksum % 103)
    codes.append(STOP)
    return codes


def codes_to_modules(codes: list[int]) -> list[int]:
    modules: list[int] = []
    for code in codes:
        pattern = PATTERNS[code]
        modules.extend(int(width) for width in pattern)
    return modules


def render_barcode_bits(
    data: str,
    module_width: int,
    height: int,
    quiet_zone_modules: int,
) -> tuple[int, int, bytes]:
    codes = encode_code128_b(data)
    module_runs = codes_to_modules(codes)

    total_modules = quiet_zone_modules * 2 + sum(module_runs)
    width = total_modules * module_width
    row_stride = (width + 7) // 8
    rows = bytearray(row_stride * height)

    xpos = quiet_zone_modules * module_width
    draw_black = True
    for run in module_runs:
        run_px = run * module_width
        if draw_black:
            for x in range(xpos, xpos + run_px):
                byte_index = x // 8
                bit_mask = 1 << (7 - (x % 8))
                for y in range(height):
                    rows[y * row_stride + byte_index] |= bit_mask
        xpos += run_px
        draw_black = not draw_black

    return width, height, bytes(rows)


def draw_filled_rect(rows: bytearray, width: int, x: int, y: int, w: int, h: int) -> None:
    row_stride = (width + 7) // 8
    for py in range(y, y + h):
        for px in range(x, x + w):
            byte_index = py * row_stride + (px // 8)
            rows[byte_index] |= 1 << (7 - (px % 8))


def render_text_bits(text: str, scale: int = 1, tracking: int = 1) -> tuple[int, int, bytes]:
    if scale <= 0:
        raise ValueError("scale must be positive")
    normalized = text.upper()
    missing = sorted({char for char in normalized if char not in FONT_5X7})
    if missing:
        raise ValueError(
            "text caption only supports A-Z, 0-9, space, and + & - . / : _"
        )

    glyph_width = 5 * scale
    glyph_height = 7 * scale
    gap = tracking * scale
    width = sum(glyph_width for _ in normalized)
    if normalized:
        width += gap * (len(normalized) - 1)
    width = max(width, 1)
    row_stride = (width + 7) // 8
    rows = bytearray(row_stride * glyph_height)

    cursor_x = 0
    for index, char in enumerate(normalized):
        glyph = FONT_5X7[char]
        for gy, row in enumerate(glyph):
            for gx, pixel in enumerate(row):
                if pixel == "1":
                    draw_filled_rect(
                        rows,
                        width,
                        cursor_x + gx * scale,
                        gy * scale,
                        scale,
                        scale,
                    )
        cursor_x += glyph_width
        if index != len(normalized) - 1:
            cursor_x += gap

    return width, glyph_height, bytes(rows)


def blit_bits(
    src_rows: bytes,
    src_width: int,
    src_height: int,
    dst_rows: bytearray,
    dst_width: int,
    dst_x: int,
    dst_y: int,
) -> None:
    src_stride = (src_width + 7) // 8
    dst_stride = (dst_width + 7) // 8
    for sy in range(src_height):
        for sx in range(src_width):
            src_byte = src_rows[sy * src_stride + (sx // 8)]
            if src_byte & (1 << (7 - (sx % 8))):
                dx = dst_x + sx
                dy = dst_y + sy
                dst_rows[dy * dst_stride + (dx // 8)] |= 1 << (7 - (dx % 8))


def render_label_bits(
    data: str,
    caption: str | None,
    module_width: int,
    tape_height: int,
    quiet_zone_modules: int,
    text_scale: int,
    vertical_padding: int,
) -> tuple[int, int, bytes]:
    caption_text = data if caption is None else caption
    text_width, text_height, text_rows = render_text_bits(caption_text, scale=text_scale)
    barcode_height = tape_height - text_height - (vertical_padding * 3)
    if barcode_height < 16:
        raise ValueError("tape height is too small for barcode plus caption")

    barcode_width, _, barcode_rows = render_barcode_bits(
        data,
        module_width=module_width,
        height=barcode_height,
        quiet_zone_modules=quiet_zone_modules,
    )

    width = max(barcode_width, text_width + 4)
    row_stride = (width + 7) // 8
    rows = bytearray(row_stride * tape_height)

    barcode_x = (width - barcode_width) // 2
    text_x = (width - text_width) // 2
    blit_bits(barcode_rows, barcode_width, barcode_height, rows, width, barcode_x, vertical_padding)
    blit_bits(
        text_rows,
        text_width,
        text_height,
        rows,
        width,
        text_x,
        vertical_padding * 2 + barcode_height,
    )

    return width, tape_height, bytes(rows)


def png_chunk(chunk_type: bytes, payload: bytes) -> bytes:
    return (
        struct.pack(">I", len(payload))
        + chunk_type
        + payload
        + struct.pack(">I", zlib.crc32(chunk_type + payload) & 0xFFFFFFFF)
    )


def write_png(path: Path, width: int, height: int, bitmap_rows: bytes) -> None:
    row_stride = (width + 7) // 8
    scanlines = bytearray()
    valid_bits_last_byte = width % 8
    for row in range(height):
        scanlines.append(0)
        start = row * row_stride
        row_bytes = bytearray(bitmap_rows[start : start + row_stride])
        for index, value in enumerate(row_bytes):
            row_bytes[index] = (~value) & 0xFF
        if valid_bits_last_byte:
            padding_mask = (1 << (8 - valid_bits_last_byte)) - 1
            row_bytes[-1] |= padding_mask
        scanlines.extend(row_bytes)

    ihdr = struct.pack(">IIBBBBB", width, height, 1, 0, 0, 0, 0)
    idat = zlib.compress(bytes(scanlines), level=9)
    png = b"".join(
        [
            b"\x89PNG\r\n\x1a\n",
            png_chunk(b"IHDR", ihdr),
            png_chunk(b"IDAT", idat),
            png_chunk(b"IEND", b""),
        ]
    )
    path.write_bytes(png)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate a Code 128-B barcode PNG without external dependencies."
    )
    parser.add_argument("data", help="ASCII text to encode (Code 128-B, ASCII 32-126)")
    parser.add_argument("output", help="Output PNG path")
    parser.add_argument(
        "--module-width",
        type=int,
        default=3,
        help="Pixel width of each barcode module (default: 3)",
    )
    parser.add_argument(
        "--height",
        type=int,
        default=76,
        help="Total label height in pixels (default: 76 for 12 mm tape)",
    )
    parser.add_argument(
        "--quiet-zone",
        type=int,
        default=10,
        help="Quiet zone in modules on each side (default: 10)",
    )
    parser.add_argument(
        "--text-scale",
        type=int,
        default=1,
        help="Scale factor for the text caption under the barcode (default: 1)",
    )
    parser.add_argument(
        "--vertical-padding",
        type=int,
        default=3,
        help="Top, interline, and bottom padding in pixels (default: 3)",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.module_width <= 0:
        print("--module-width must be positive", file=sys.stderr)
        return 2
    if args.height <= 0:
        print("--height must be positive", file=sys.stderr)
        return 2
    if args.quiet_zone < 0:
        print("--quiet-zone must be zero or greater", file=sys.stderr)
        return 2
    if args.text_scale <= 0:
        print("--text-scale must be positive", file=sys.stderr)
        return 2
    if args.vertical_padding < 0:
        print("--vertical-padding must be zero or greater", file=sys.stderr)
        return 2

    try:
        width, height, rows = render_label_bits(
            args.data,
            caption=None,
            module_width=args.module_width,
            tape_height=args.height,
            quiet_zone_modules=args.quiet_zone,
            text_scale=args.text_scale,
            vertical_padding=args.vertical_padding,
        )
        output = Path(args.output)
        write_png(output, width, height, rows)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    print(f"wrote {output} ({width}x{height})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
