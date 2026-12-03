"""Optional PNG render through LibreOffice and pdftoppm."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def render_slide_pngs(pptx_path: Path, out_dir: Path) -> list[Path] | None:
    """Return PNG paths when both tools exist. Return None when they do not."""
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    pdftoppm = shutil.which("pdftoppm")
    if not soffice or not pdftoppm:
        return None
    out_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(out_dir), str(pptx_path)],
        check=True,
        timeout=180,
        capture_output=True,
    )
    pdf_path = out_dir / f"{pptx_path.stem}.pdf"
    if not pdf_path.is_file():
        return None
    subprocess.run(
        ["pdftoppm", "-png", "-r", "72", str(pdf_path), str(out_dir / "slide")],
        check=True,
        timeout=120,
        capture_output=True,
    )
    return sorted(out_dir.glob("slide-*.png"))
