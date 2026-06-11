#!/usr/bin/env python3
"""Add semi-transparent AI disclosure labels to JPG/PNG image assets."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


BACKUP_MARKER = ".original-before-ai-disclosure"
DEFAULT_LABEL = "Contains AI-Generated Performer"
DEFAULT_FONT_CANDIDATES = [
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "/Library/Fonts/Arial Unicode.ttf",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Add an AI disclosure label to image files in place."
    )
    parser.add_argument("images", nargs="+", type=Path, help="JPG/PNG image paths")
    parser.add_argument("--label", default=DEFAULT_LABEL, help="Disclosure text")
    parser.add_argument(
        "--source",
        choices=["backup", "current"],
        default="backup",
        help="Use original backup as source when present, or current file.",
    )
    parser.add_argument(
        "--background-alpha",
        type=int,
        default=120,
        help="White label backing alpha, 0-255.",
    )
    parser.add_argument(
        "--text-alpha",
        type=int,
        default=160,
        help="Gray text alpha, 0-255.",
    )
    parser.add_argument(
        "--font-scale",
        type=float,
        default=0.022,
        help="Font size as a fraction of image width.",
    )
    parser.add_argument(
        "--min-font-size",
        type=int,
        default=12,
        help="Minimum font size in pixels.",
    )
    parser.add_argument(
        "--margin-scale",
        type=float,
        default=0.022,
        help="Bottom/right margin as a fraction of image width.",
    )
    parser.add_argument(
        "--bottom-margin-scale",
        type=float,
        default=None,
        help="Optional bottom margin scale for bottom-auto placement.",
    )
    parser.add_argument(
        "--placement",
        choices=[
            "auto",
            "bottom-right",
            "bottom-left",
            "bottom-auto",
            "top-right",
            "top-left",
            "bottom-center",
            "top-center",
            "center-right",
            "center-left",
        ],
        default="auto",
        help="Disclosure placement. Auto chooses the least busy candidate region.",
    )
    parser.add_argument(
        "--font",
        type=Path,
        default=None,
        help="Optional TrueType/OpenType font path.",
    )
    parser.add_argument(
        "--preview",
        type=Path,
        default=None,
        help="Optional contact sheet path to write after processing.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print planned updates without writing files.",
    )
    args = parser.parse_args()
    args.background_alpha = clamp_alpha(args.background_alpha, "background-alpha")
    args.text_alpha = clamp_alpha(args.text_alpha, "text-alpha")
    return args


def clamp_alpha(value: int, name: str) -> int:
    if value < 0 or value > 255:
        raise SystemExit(f"--{name} must be between 0 and 255")
    return value


def find_font(font_arg: Path | None) -> str | None:
    if font_arg:
        if not font_arg.exists():
            raise SystemExit(f"Font not found: {font_arg}")
        return str(font_arg)
    for candidate in DEFAULT_FONT_CANDIDATES:
        if Path(candidate).exists():
            return candidate
    return None


def backup_path(path: Path) -> Path:
    return path.with_name(f"{path.stem}{BACKUP_MARKER}{path.suffix}")


def load_font(font_path: str | None, size: int) -> ImageFont.ImageFont:
    if font_path:
        return ImageFont.truetype(font_path, size)
    return ImageFont.load_default(size=size)


def fit_label(
    image: Image.Image,
    label: str,
    font_path: str | None,
    initial_size: int,
    min_size: int,
    max_width: int,
) -> tuple[ImageFont.ImageFont, int, tuple[int, int, int, int]]:
    """Return the largest font that keeps the label inside max_width."""
    measurer = ImageDraw.Draw(image)
    size = initial_size
    while size >= min_size:
        font = load_font(font_path, size)
        bbox = measurer.textbbox((0, 0), label, font=font)
        text_width = bbox[2] - bbox[0]
        pad_x = round(size * 0.50)
        if text_width + pad_x * 2 <= max_width:
            return font, size, bbox
        size -= 1

    font = load_font(font_path, min_size)
    bbox = measurer.textbbox((0, 0), label, font=font)
    return font, min_size, bbox


def candidate_box(
    placement: str,
    width: int,
    height: int,
    label_width: int,
    label_height: int,
    margin: int,
) -> tuple[int, int, int, int]:
    if placement.endswith("right"):
        x1 = width - margin - label_width
    elif placement.endswith("left"):
        x1 = margin
    else:
        x1 = (width - label_width) // 2

    if placement.startswith("bottom"):
        y1 = height - margin - label_height
    elif placement.startswith("top"):
        y1 = margin
    else:
        y1 = (height - label_height) // 2

    return (x1, y1, x1 + label_width, y1 + label_height)


def region_busyness(image: Image.Image, box: tuple[int, int, int, int]) -> float:
    """Score how likely a region contains important visible content.

    The score favors quiet, low-contrast, bright areas and penalizes dense edges,
    which often correspond to text, product details, body outlines, and icons.
    """
    crop = image.crop(box).convert("L")
    width, height = crop.size
    if width < 3 or height < 3:
        return float("inf")

    pixels = crop.load()
    edge_total = 0
    dark_count = 0
    non_white_count = 0
    for y in range(1, height - 1):
        for x in range(1, width - 1):
            center = pixels[x, y]
            edge_total += abs(center - pixels[x - 1, y]) + abs(center - pixels[x, y - 1])
            if center < 235:
                dark_count += 1
            if center < 248:
                non_white_count += 1

    area = max(1, (width - 2) * (height - 2))
    edge_score = edge_total / area
    dark_ratio = dark_count / area
    non_white_ratio = non_white_count / area
    return edge_score * 4 + dark_ratio * 140 + non_white_ratio * 35


def choose_box(
    image: Image.Image,
    preferred: str,
    label_width: int,
    label_height: int,
    margin: int,
    bottom_margin_scale: float | None = None,
) -> tuple[int, int, int, int, str]:
    width, height = image.size
    if preferred == "bottom-auto":
        scored = []
        bottom_margin = margin
        if bottom_margin_scale is not None:
            bottom_margin = round(width * bottom_margin_scale)
        y = height - bottom_margin - label_height
        y = max(0, min(y, height - label_height))
        step_x = max(8, label_width // 8)
        max_x = width - margin - label_width
        x = margin
        while x <= max_x:
            box = (x, y, x + label_width, y + label_height)
            center_distance = abs((x + label_width / 2) - width / 2) / max(1, width)
            scored.append((region_busyness(image, box) + center_distance * 2, "bottom-auto", box))
            x += step_x
        if scored:
            score, placement, box = min(scored, key=lambda item: item[0])
            return (*box, placement)
        placement = "bottom-right"
        return (*candidate_box(placement, width, height, label_width, label_height, margin), placement)

    if preferred != "auto":
        return (*candidate_box(preferred, width, height, label_width, label_height, margin), preferred)

    candidates = [
        "bottom-right",
        "bottom-left",
        "top-right",
        "top-left",
        "bottom-center",
        "top-center",
        "center-right",
        "center-left",
    ]
    scored = []
    for placement in candidates:
        box = candidate_box(placement, width, height, label_width, label_height, margin)
        if box[0] < 0 or box[1] < 0 or box[2] > width or box[3] > height:
            continue
        scored.append((region_busyness(image, box), placement, box))

    # Also scan a coarse grid. Prefer bottom placements, then fall back upward
    # only when the lower part of the image is too busy.
    step_x = max(12, label_width // 4)
    step_y = max(12, label_height // 2)
    max_x = width - margin - label_width
    max_y = height - margin - label_height
    y = margin
    while y <= max_y:
        x = margin
        while x <= max_x:
            box = (x, y, x + label_width, y + label_height)
            edge_penalty = 0
            # Prefer edge-adjacent disclosure locations when the content score is close.
            if margin * 3 < x < width - label_width - margin * 3:
                edge_penalty += 2.5
            if margin * 3 < y < height - label_height - margin * 3:
                edge_penalty += 2.5

            # Bottom-first bias: still avoid busy regions, but prefer lower
            # empty space over visually similar top/center space.
            bottom_distance = (height - margin - label_height) - y
            bottom_penalty = max(0, bottom_distance / max(1, height)) * 18
            scored.append(
                (
                    region_busyness(image, box) + edge_penalty + bottom_penalty,
                    "auto-grid",
                    box,
                )
            )
            x += step_x
        y += step_y

    if not scored:
        placement = "bottom-right"
        box = candidate_box(placement, width, height, label_width, label_height, margin)
        return (*box, placement)
    score, placement, box = min(scored, key=lambda item: item[0])
    return (*box, placement)


def draw_label(path: Path, args: argparse.Namespace, font_path: str | None) -> tuple[int, int]:
    if not path.exists():
        raise SystemExit(f"Image not found: {path}")

    backup = backup_path(path)
    if not backup.exists() and not args.dry_run:
        shutil.copy2(path, backup)

    source = backup if args.source == "backup" and backup.exists() else path
    image = Image.open(source).convert("RGBA")
    width, height = image.size
    margin = round(width * args.margin_scale)
    max_label_width = width - margin * 2
    requested_font_size = max(args.min_font_size, round(width * args.font_scale))
    font, font_size, bbox = fit_label(
        image,
        args.label,
        font_path,
        requested_font_size,
        args.min_font_size,
        max_label_width,
    )
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    pad_x = round(font_size * 0.50)
    pad_y = round(font_size * 0.32)
    label_width = text_width + pad_x * 2
    label_height = text_height + pad_y * 2

    x1, y1, x2, y2, placement = choose_box(
        image,
        args.placement,
        label_width,
        label_height,
        margin,
        args.bottom_margin_scale,
    )

    overlay = Image.new("RGBA", image.size, (255, 255, 255, 0))
    draw = ImageDraw.Draw(overlay)
    radius = max(7, round(font_size * 0.28))
    draw.rounded_rectangle(
        [x1, y1, x2, y2],
        radius=radius,
        fill=(255, 255, 255, args.background_alpha),
        outline=(150, 150, 150, max(0, min(255, round(args.background_alpha * 0.55)))),
        width=1,
    )
    draw.text(
        (x1 + pad_x, y1 + pad_y - bbox[1]),
        args.label,
        font=font,
        fill=(105, 105, 105, args.text_alpha),
    )

    if not args.dry_run:
        output = Image.alpha_composite(image, overlay).convert("RGB")
        output.save(path, quality=95, optimize=True)

    return width, height, placement


def write_preview(paths: list[Path], preview_path: Path) -> None:
    thumbs = []
    for path in paths:
        image = Image.open(path).convert("RGB")
        thumb = ImageOps.contain(image, (520, 520))
        canvas = Image.new("RGB", (540, 590), "white")
        canvas.paste(thumb, ((540 - thumb.width) // 2, 10))
        draw = ImageDraw.Draw(canvas)
        draw.text((10, 550), path.name, fill=(0, 0, 0))
        thumbs.append(canvas)

    sheet = Image.new("RGB", (540 * len(thumbs), 590), "white")
    for idx, thumb in enumerate(thumbs):
        sheet.paste(thumb, (idx * 540, 0))
    preview_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(preview_path, quality=95)


def main() -> None:
    args = parse_args()
    font_path = find_font(args.font)
    processed: list[Path] = []

    for image_path in args.images:
        width, height, placement = draw_label(image_path, args, font_path)
        processed.append(image_path)
        mode = "would update" if args.dry_run else "updated"
        print(
            f"{mode} {image_path} ({width}x{height}) "
            f"label={args.label!r} placement={placement}"
        )

    if args.preview and not args.dry_run:
        write_preview(processed, args.preview)
        print(f"preview {args.preview}")


if __name__ == "__main__":
    main()
