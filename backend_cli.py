from __future__ import annotations

import argparse
import base64
import json
from pathlib import Path

import fitz
from PIL import Image

from winprint import GdiPrintJob, get_default_printer, list_printers


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("list")
    p.add_argument("--pdf", required=True)

    p = sub.add_parser("render")
    p.add_argument("--pdf", required=True)
    p.add_argument("--page", type=int, required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--max-width", type=int, required=True)
    p.add_argument("--max-height", type=int, required=True)
    p.add_argument("--zoom", type=float, default=1.0)
    p.add_argument("--states", default="")

    p = sub.add_parser("printers")

    p = sub.add_parser("print")
    p.add_argument("--pdf", required=True)
    p.add_argument("--printer", required=True)
    p.add_argument("--pages", required=True)
    p.add_argument("--states", default="")
    p.add_argument("--dpi", type=int, default=220)
    p.add_argument("--copies", type=int, default=1)
    p.add_argument("--scale-mode", choices=["actual", "fit"], default="actual")

    args = parser.parse_args()
    if args.command == "list":
        list_pdf(args.pdf)
    elif args.command == "render":
        render_pdf(args)
    elif args.command == "printers":
        print_json({"default": get_default_printer(), "printers": list_printers()})
    elif args.command == "print":
        print_pdf(args)


def list_pdf(path: str) -> None:
    with fitz.open(path) as doc:
        layers = []
        try:
            layers = doc.layer_ui_configs()
        except Exception:
            layers = []
        print_json(
            {
                "pageCount": doc.page_count,
                "layers": [
                    {
                        "number": int(layer["number"]),
                        "text": layer.get("text") or f"Layer {int(layer['number']) + 1}",
                        "on": bool(layer.get("on")),
                        "locked": bool(layer.get("locked")),
                        "type": layer.get("type", "checkbox"),
                        "depth": int(layer.get("depth") or 0),
                    }
                    for layer in layers
                ],
            }
        )


def render_pdf(args) -> None:
    states = decode_states(args.states)
    with fitz.open(args.pdf) as doc:
        apply_layer_states(doc, states)
        page = doc.load_page(args.page)
        scale = min(args.max_width / page.rect.width, args.max_height / page.rect.height) * args.zoom
        scale = max(0.1, scale)
        pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
        image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        image.save(args.out)
        print_json({"width": pix.width, "height": pix.height})


def print_pdf(args) -> None:
    states = decode_states(args.states)
    pages = json.loads(args.pages)
    with fitz.open(args.pdf) as doc:
        apply_layer_states(doc, states)
        with GdiPrintJob(args.printer, Path(args.pdf).name) as job:
            for _ in range(args.copies):
                for page_number in pages:
                    page = doc.load_page(page_number)
                    scale = args.dpi / 72
                    pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
                    image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                    job.print_image(image, page_size_points=(page.rect.width, page.rect.height), scale_mode=args.scale_mode)
    print_json({"ok": True})


def apply_layer_states(doc: fitz.Document, states: dict[int, bool]) -> None:
    if not states:
        return
    for layer in doc.layer_ui_configs():
        number = int(layer["number"])
        if number not in states or layer.get("type") == "label" or layer.get("locked"):
            continue
        action = fitz.PDF_OC_ON if states[number] else fitz.PDF_OC_OFF
        doc.set_layer_ui_config(number, action)


def decode_states(value: str) -> dict[int, bool]:
    if not value:
        return {}
    raw = base64.b64decode(value).decode("utf-8")
    data = json.loads(raw)
    return {int(k): bool(v) for k, v in data.items()}


def print_json(value) -> None:
    print(json.dumps(value, ensure_ascii=False))


if __name__ == "__main__":
    main()
