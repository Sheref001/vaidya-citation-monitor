from __future__ import annotations

import re
from pathlib import Path

import requests
from pypdf import PdfReader


def download_pdf(
    url: str,
    destination: Path,
    user_agent: str,
    timeout: int,
) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and destination.stat().st_size > 0:
        return destination

    with requests.get(
        url,
        headers={"User-Agent": user_agent},
        timeout=timeout,
        stream=True,
    ) as response:
        response.raise_for_status()
        temporary = destination.with_suffix(".pdf.part")
        with temporary.open("wb") as output:
            for chunk in response.iter_content(chunk_size=1024 * 128):
                if chunk:
                    output.write(chunk)
        temporary.replace(destination)
    return destination


def extract_references(pdf_path: Path) -> str:
    reader = PdfReader(str(pdf_path))
    pages = [(page.extract_text() or "") for page in reader.pages]
    full_text = "\n".join(pages)

    matches = list(
        re.finditer(
            r"(?im)^\s*(references|bibliography)\s*$",
            full_text,
        )
    )
    if matches:
        return full_text[matches[-1].end() :].strip()

    # Fallback for papers whose heading is merged with the first reference.
    match = re.search(r"(?im)\n\s*(references|bibliography)\b", full_text)
    return full_text[match.end() :].strip() if match else ""

