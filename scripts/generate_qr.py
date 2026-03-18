"""Standalone QR code generator for MVP Summit Feedback topics.

Generates QR code PNGs that link to the static feedback form for each topic.
Designed to run independently without importing app modules.

Usage:
    python scripts/generate_qr.py --base-url https://your-app.azurestaticapps.net
"""

from __future__ import annotations

import argparse
import os

import qrcode
from PIL import Image, ImageDraw, ImageFont

SAMPLE_TOPICS = [
    {"id": "azure-devops", "name": "Azure DevOps"},
    {"id": "github", "name": "GitHub"},
    {"id": "visual-studio", "name": "Visual Studio"},
    {"id": "vs-code", "name": "VS Code"},
    {"id": "dotnet", "name": ".NET"},
    {"id": "azure-ai", "name": "Azure AI"},
    {"id": "microsoft-365", "name": "Microsoft 365"},
    {"id": "power-platform", "name": "Power Platform"},
    {"id": "azure-cloud", "name": "Azure Cloud"},
    {"id": "windows", "name": "Windows"},
    {"id": "security", "name": "Security"},
    {"id": "general", "name": "General / Other"},
]

IMG_WIDTH = 400
IMG_HEIGHT = 480
QR_SIZE = 300
PADDING_TOP = 30
BG_COLOR = "white"
TEXT_COLOR = "black"


def _get_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Try common system TTF fonts, fall back to PIL default."""
    candidates = [
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/SFNSText.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "C:\\Windows\\Fonts\\arial.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except (OSError, IOError):
                continue
    return ImageFont.load_default()


def generate_qr_for_topic(
    topic_id: str,
    topic_name: str,
    base_url: str,
    output_dir: str,
) -> str:
    """Generate a QR code PNG for a single topic and return the file path."""
    url = f"{base_url}/submit.html?topic={topic_id}&source=qr_code"

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=2,
    )
    qr.add_data(url)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    qr_img = qr_img.resize((QR_SIZE, QR_SIZE), Image.LANCZOS)

    canvas = Image.new("RGB", (IMG_WIDTH, IMG_HEIGHT), BG_COLOR)
    qr_x = (IMG_WIDTH - QR_SIZE) // 2
    canvas.paste(qr_img, (qr_x, PADDING_TOP))

    draw = ImageDraw.Draw(canvas)
    label_font = _get_font(20)
    instruction_font = _get_font(14)

    label_y = PADDING_TOP + QR_SIZE + 20
    label_bbox = draw.textbbox((0, 0), topic_name, font=label_font)
    label_w = label_bbox[2] - label_bbox[0]
    draw.text(
        ((IMG_WIDTH - label_w) // 2, label_y),
        topic_name,
        fill=TEXT_COLOR,
        font=label_font,
    )

    instruction = "Scan to share feedback"
    instr_y = label_y + (label_bbox[3] - label_bbox[1]) + 10
    instr_bbox = draw.textbbox((0, 0), instruction, font=instruction_font)
    instr_w = instr_bbox[2] - instr_bbox[0]
    draw.text(
        ((IMG_WIDTH - instr_w) // 2, instr_y),
        instruction,
        fill="gray",
        font=instruction_font,
    )

    os.makedirs(output_dir, exist_ok=True)
    file_path = os.path.join(output_dir, f"{topic_id}.png")
    canvas.save(file_path)
    return file_path


def generate_all_qr_codes(
    base_url: str,
    output_dir: str,
) -> list[str]:
    """Generate QR codes for all topics and return a list of file paths."""
    paths: list[str] = []
    for topic in SAMPLE_TOPICS:
        path = generate_qr_for_topic(topic["id"], topic["name"], base_url, output_dir)
        paths.append(path)
    return paths


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate QR codes for feedback topics")
    parser.add_argument(
        "--base-url",
        default=os.getenv("BASE_URL", "https://your-app.azurestaticapps.net"),
        help="Base URL of the feedback app (default: BASE_URL env or https://your-app.azurestaticapps.net)",
    )
    parser.add_argument(
        "--output-dir",
        default="frontend/qr",
        help="Directory to save QR code images (default: frontend/qr)",
    )
    args = parser.parse_args()

    generated = generate_all_qr_codes(args.base_url, args.output_dir)
    if generated:
        print(f"Generated {len(generated)} QR code(s):")
        for p in generated:
            print(f"  {p}")
    else:
        print("No topics found.")
