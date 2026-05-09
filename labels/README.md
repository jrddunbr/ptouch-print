Python helper files for barcode generation live here.

Create or refresh the virtual environment:

```bash
python3 -m venv labels/.venv
```

Generate one or more Code 128 PNGs with the wrapper command:

```bash
labels/.venv/bin/python labels/make_label.py "ABC-12345" "BOX-0007" "SHELF-A3"
```

Use a separate barcode value and caption suffix:

```bash
labels/.venv/bin/python labels/make_label.py --label "C191" --text "DBRX 1403"
```

That produces a barcode for `C191` and prints the caption `C191 - DBRX 1403` underneath.

That layout is now tuned for 12 mm tape by default:
- Total image height defaults to `76` px.
- A small caption with the barcode text is printed underneath the bars.

Useful options:

```bash
labels/.venv/bin/python labels/make_label.py "ABC-12345" "BOX-0007" --module-width 2 --height 128
```

Print immediately after generating:

```bash
labels/.venv/bin/python labels/make_label.py --print "ABC-12345" "BOX-0007"
```

Notes:
- The generator uses Code 128-B and supports printable ASCII characters from space through `~`.
- Files are written to `labels/generated/` by default.
- It writes a 1-bit black/white PNG, which is a good starting point for `ptouch-print --image`.
- The caption under the barcode currently supports `A-Z`, `0-9`, space, and `+ & - . / : _`.
- `--print` uses `build/ptouch-print` by default; override with `--ptouch-bin` if needed.

Direct single-file usage is still available:

```bash
labels/.venv/bin/python labels/generate_code128.py "ABC-12345" labels/abc-12345.png
```
