from __future__ import annotations

from pathlib import Path


def split_dnd_files(data: str) -> list[str]:
    files: list[str] = []
    current = []
    in_braces = False

    for char in data.strip():
        if char == "{":
            in_braces = True
            current = []
            continue
        if char == "}":
            in_braces = False
            if current:
                files.append("".join(current))
            current = []
            continue
        if char == " " and not in_braces:
            if current:
                files.append("".join(current))
                current = []
            continue
        current.append(char)

    if current:
        files.append("".join(current))

    return [str(Path(file_path)) for file_path in files if file_path]
