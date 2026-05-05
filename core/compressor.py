from __future__ import annotations

import os
from pathlib import Path

from PIL import Image, ImageOps


SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg"}


def quality_to_png_compress_level(quality: int) -> int:
    quality = max(1, min(100, quality))
    return int((100 - quality) / 100 * 9)


def quality_to_png_color_count(quality: int) -> int:
    quality = max(1, min(100, quality))
    if quality >= 95:
        return 0

    # Lower quality means a more aggressive palette reduction.
    min_colors = 32
    max_colors = 256
    ratio = quality / 100
    colors = int(min_colors + (max_colors - min_colors) * ratio)
    return max(16, min(max_colors, colors))


def quantize_png(image: Image.Image, quality: int) -> Image.Image:
    colors = quality_to_png_color_count(quality)
    if colors == 0:
        return image

    working_image = image
    if image.mode not in ("RGB", "RGBA", "P", "L", "LA"):
        working_image = image.convert("RGBA")

    if working_image.mode == "RGBA":
        return working_image.quantize(
            colors=colors,
            method=Image.Quantize.FASTOCTREE,
            dither=Image.Dither.NONE,
        )

    if working_image.mode == "LA":
        return working_image.convert("RGBA").quantize(
            colors=colors,
            method=Image.Quantize.FASTOCTREE,
            dither=Image.Dither.NONE,
        )

    return working_image.quantize(
        colors=colors,
        method=Image.Quantize.MEDIANCUT,
        dither=Image.Dither.NONE,
    )


def ensure_rgb_for_jpeg(image: Image.Image) -> Image.Image:
    if image.mode in ("RGB", "L"):
        return image
    if image.mode in ("RGBA", "LA"):
        background = Image.new("RGB", image.size, (255, 255, 255))
        alpha = image.getchannel("A")
        background.paste(image.convert("RGB"), mask=alpha)
        return background
    return image.convert("RGB")


def build_output_path(output_dir: str, source_path: str) -> str:
    source = Path(source_path)
    destination = Path(output_dir) / source.name

    if not destination.exists():
        return str(destination)

    return str(destination.with_name(f"{source.stem}_compressed{source.suffix}"))


def compress_image(input_path: str, output_path: str, quality: int = 80) -> dict:
    """
    Compress an image file.

    Returns:
        dict with keys: original_size, compressed_size, saved_percent
    """
    original_size = os.path.getsize(input_path)

    with Image.open(input_path) as img:
        img = ImageOps.exif_transpose(img)
        exif = img.info.get("exif")
        ext = Path(input_path).suffix.lower()

        save_kwargs: dict[str, object] = {"optimize": True}
        if exif and ext in (".jpg", ".jpeg"):
            save_kwargs["exif"] = exif

        if ext in (".jpg", ".jpeg"):
            jpeg_image = ensure_rgb_for_jpeg(img)
            jpeg_image.save(output_path, "JPEG", quality=quality, **save_kwargs)
        elif ext == ".png":
            png_image = quantize_png(img, quality)
            png_kwargs = {
                "compress_level": quality_to_png_compress_level(quality),
                "optimize": True,
            }
            png_image.save(output_path, "PNG", **png_kwargs)
        else:
            raise ValueError(f"Unsupported file type: {ext}")

    compressed_size = os.path.getsize(output_path)
    saved_percent = round((1 - compressed_size / original_size) * 100, 1) if original_size else 0.0

    return {
        "original_size": original_size,
        "compressed_size": compressed_size,
        "saved_percent": saved_percent,
    }
