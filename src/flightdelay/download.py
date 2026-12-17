"""Fetch one month of BTS on-time data into data/raw/.

The BTS server sometimes refuses scripted downloads. In that case download the
ZIP in a browser and place it at the path printed by `raw_zip_path`; every later
step only reads that file.
"""

from pathlib import Path

import requests

from .config import BTS_URL_TEMPLATE, RAW_DIR


class DownloadError(RuntimeError):
    pass


def bts_url(year: int, month: int) -> str:
    return BTS_URL_TEMPLATE.format(year=year, month=month)


def raw_zip_path(year: int, month: int) -> Path:
    return RAW_DIR / f"bts_{year}_{month:02d}.zip"


def download_month(year: int, month: int, force: bool = False, timeout: int = 120) -> Path:
    """Return the local ZIP for the month, downloading it if it is not already there."""
    target = raw_zip_path(year, month)
    if target.exists() and not force:
        return target

    target.parent.mkdir(parents=True, exist_ok=True)
    url = bts_url(year, month)
    partial = target.with_suffix(".part")
    try:
        with requests.get(url, stream=True, timeout=timeout) as response:
            response.raise_for_status()
            with partial.open("wb") as fh:
                for chunk in response.iter_content(chunk_size=1 << 20):
                    fh.write(chunk)
    except requests.RequestException as exc:
        partial.unlink(missing_ok=True)
        raise DownloadError(
            f"Could not download {url} ({exc}).\n"
            f"Download it in a browser and save it as:\n  {target}"
        ) from exc

    partial.rename(target)
    return target
