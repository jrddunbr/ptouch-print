#!/usr/bin/env python3
"""Create one Code 128 PNG per provided label string."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

from generate_code128 import render_label_bits, write_png


def slugify(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", value.strip())
    cleaned = cleaned.strip("._-")
    return cleaned or "label"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate Code 128 barcode PNGs for one or more label strings."
    )
    parser.add_argument(
        "labels",
        nargs="*",
        help="One or more label strings to encode; also used as caption text when --label is not provided",
    )
    parser.add_argument(
        "--label",
        action="append",
        default=[],
        help="Barcode payload. Repeat this flag to generate multiple labels.",
    )
    parser.add_argument(
        "--text",
        action="append",
        default=[],
        help="Additional caption text paired with each --label. Printed as '<label> - <text>'. Repeat in the same order as --label.",
    )
    parser.add_argument(
        "--output-dir",
        default="labels/generated",
        help="Directory where PNG files will be written (default: labels/generated)",
    )
    parser.add_argument(
        "--module-width",
        type=int,
        default=2,
        help="Pixel width of each barcode module (default: 2 for 12 mm tape)",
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
    parser.add_argument(
        "--print",
        action="store_true",
        dest="print_labels",
        help="Print each generated PNG with the local ptouch-print binary",
    )
    parser.add_argument(
        "--ptouch-bin",
        default=str(Path(__file__).resolve().parent.parent / "build" / "ptouch-print"),
        help="Path to the ptouch-print binary (default: ../build/ptouch-print)",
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
    if args.labels and args.label:
        print("use either positional labels or --label/--text, not both", file=sys.stderr)
        return 2
    if args.text and not args.label:
        print("--text requires at least one --label", file=sys.stderr)
        return 2
    if len(args.text) > len(args.label):
        print("each --text must correspond to a --label", file=sys.stderr)
        return 2

    jobs: list[tuple[str, str]] = []
    if args.label:
        for index, label in enumerate(args.label):
            extra_text = args.text[index] if index < len(args.text) else None
            caption = label if extra_text is None else f"{label} - {extra_text}"
            jobs.append((label, caption))
    elif args.labels:
        jobs = [(label, label) for label in args.labels]
    else:
        print("provide at least one label", file=sys.stderr)
        return 2

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    ptouch_bin = Path(args.ptouch_bin)
    if args.print_labels and not ptouch_bin.is_file():
        print(f"ptouch-print binary not found: {ptouch_bin}", file=sys.stderr)
        return 2

    for index, (label, caption) in enumerate(jobs, start=1):
        try:
            width, height, rows = render_label_bits(
                label,
                caption=caption,
                module_width=args.module_width,
                tape_height=args.height,
                quiet_zone_modules=args.quiet_zone,
                text_scale=args.text_scale,
                vertical_padding=args.vertical_padding,
            )
        except ValueError as exc:
            print(f"{label!r}: {exc}", file=sys.stderr)
            return 2

        output_path = output_dir / f"{index:02d}_{slugify(label)}.png"
        write_png(output_path, width, height, rows)
        print(f"wrote {output_path} ({width}x{height})")
        if args.print_labels:
            cmd = [str(ptouch_bin), "--image", str(output_path)]
            print("running", " ".join(cmd))
            completed = subprocess.run(cmd, check=False)
            if completed.returncode != 0:
                return completed.returncode

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
