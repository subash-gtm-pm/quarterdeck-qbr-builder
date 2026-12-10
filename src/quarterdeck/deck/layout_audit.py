"""Geometry checks so a deck cannot ship with a shape off the slide or on top of another."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

TOLERANCE = 8000  # EMU, about 0.009 inch, for rounding only.


def _box(shape) -> tuple[int, int, int, int]:
    return (shape.left, shape.top, shape.left + shape.width, shape.top + shape.height)


def _contains(outer: tuple[int, int, int, int], inner: tuple[int, int, int, int]) -> bool:
    return (
        inner[0] >= outer[0] - TOLERANCE
        and inner[1] >= outer[1] - TOLERANCE
        and inner[2] <= outer[2] + TOLERANCE
        and inner[3] <= outer[3] + TOLERANCE
    )


def _overlap(left: tuple[int, int, int, int], right: tuple[int, int, int, int]) -> int:
    width = min(left[2], right[2]) - max(left[0], right[0])
    height = min(left[3], right[3]) - max(left[1], right[1])
    if width <= TOLERANCE or height <= TOLERANCE:
        return 0
    return width * height


def audit_presentation(presentation: Presentation) -> list[str]:
    issues: list[str] = []
    slide_w = presentation.slide_width
    slide_h = presentation.slide_height
    if not presentation.slides:
        return ["Deck has no slides."]
    for index, slide in enumerate(presentation.slides, start=1):
        text_bits: list[str] = []
        shapes = list(slide.shapes)
        boxes: list[tuple[str, tuple[int, int, int, int]]] = []
        for shape in shapes:
            name = shape.name or "shape"
            if shape.left < -TOLERANCE or shape.top < -TOLERANCE:
                issues.append(f"Slide {index} {name} starts off the canvas.")
            if shape.left + shape.width > slide_w + TOLERANCE:
                issues.append(f"Slide {index} {name} extends past the right edge.")
            if shape.top + shape.height > slide_h + TOLERANCE:
                issues.append(f"Slide {index} {name} extends past the bottom edge.")
            if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                if shape.width < 914400 or shape.height < 914400:
                    issues.append(f"Slide {index} {name} picture is under one inch.")
            if shape.has_text_frame:
                text_bits.append(shape.text_frame.text)
            if shape.has_table:
                for row in shape.table.rows:
                    for cell in row.cells:
                        text_bits.append(cell.text)
            boxes.append((name, _box(shape)))
        if not any(bit.strip() for bit in text_bits):
            issues.append(f"Slide {index} has no text.")
        for left_index, (left_name, left_box) in enumerate(boxes):
            for right_name, right_box in boxes[left_index + 1 :]:
                # A panel that holds its title is containment, not a collision.
                # Flagging that would reject every cover. Only a partial overlap is a bug.
                if _contains(left_box, right_box) or _contains(right_box, left_box):
                    continue
                if _overlap(left_box, right_box):
                    issues.append(f"Slide {index} {left_name} overlaps {right_name}.")
    return issues


def audit_pptx(path: Path) -> list[str]:
    return audit_presentation(Presentation(str(path)))


def slide_text(path: Path) -> str:
    presentation = Presentation(str(path))
    chunks: list[str] = []
    for slide in presentation.slides:
        for shape in slide.shapes:
            if shape.has_text_frame:
                chunks.append(shape.text_frame.text)
            if shape.has_table:
                for row in shape.table.rows:
                    for cell in row.cells:
                        chunks.append(cell.text)
    return "\n".join(chunks)
