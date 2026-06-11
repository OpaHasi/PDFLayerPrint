from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import urllib.request
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class UpdateInfo:
    version: str
    release_url: str
    asset_name: str
    download_url: str


def check_for_update(owner: str, repo: str, current_version: str) -> UpdateInfo | None:
    url = f"https://api.github.com/repos/{owner}/{repo}/releases/latest"
    request = urllib.request.Request(url, headers={"User-Agent": "PDFLayerPrint-Updater"})
    with urllib.request.urlopen(request, timeout=8) as response:
        payload = json.loads(response.read().decode("utf-8"))

    latest_version = str(payload.get("tag_name", "")).lstrip("vV")
    if not latest_version or not _is_newer(latest_version, current_version):
        return None

    for asset in payload.get("assets", []):
        name = str(asset.get("name", ""))
        download_url = str(asset.get("browser_download_url", ""))
        if name.lower().endswith(".exe") and download_url:
            return UpdateInfo(
                version=latest_version,
                release_url=str(payload.get("html_url", "")),
                asset_name=name,
                download_url=download_url,
            )
    return None


def download_update(update: UpdateInfo) -> Path:
    target = Path(tempfile.gettempdir()) / update.asset_name
    request = urllib.request.Request(update.download_url, headers={"User-Agent": "PDFLayerPrint-Updater"})
    with urllib.request.urlopen(request, timeout=60) as response:
        target.write_bytes(response.read())
    return target


def install_update(downloaded_exe: Path) -> None:
    current_exe = Path(sys.executable)
    if not getattr(sys, "frozen", False):
        raise RuntimeError("Updates koennen nur in der gepackten EXE installiert werden.")

    script = Path(tempfile.gettempdir()) / "PDFLayerPrint-update.cmd"
    script.write_text(
        "\n".join(
            [
                "@echo off",
                "timeout /t 2 /nobreak >nul",
                f'copy /Y "{downloaded_exe}" "{current_exe}" >nul',
                f'start "" "{current_exe}"',
                f'del "{downloaded_exe}" >nul 2>nul',
                'del "%~f0" >nul 2>nul',
            ]
        ),
        encoding="utf-8",
    )
    subprocess.Popen(
        ["cmd", "/c", str(script)],
        creationflags=subprocess.CREATE_NO_WINDOW,
        close_fds=True,
    )
    os._exit(0)


def _is_newer(candidate: str, current: str) -> bool:
    return _version_tuple(candidate) > _version_tuple(current)


def _version_tuple(value: str) -> tuple[int, ...]:
    parts: list[int] = []
    for chunk in value.replace("-", ".").split("."):
        digits = "".join(char for char in chunk if char.isdigit())
        parts.append(int(digits or 0))
    return tuple(parts)
