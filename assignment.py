# pip install requests
#!/usr/bin/env python3
"""
fetch_image.py

Simple script that:
- prompts the user for an image URL
- creates a Fetched_Images directory if it doesn't exist
- downloads the image using requests
- saves it with a sensible filename
- handles errors gracefully
"""

import requests
from pathlib import Path
from urllib.parse import urlparse, unquote
from datetime import datetime
import sys

# Configuration
DEST_DIR_NAME = "Fetched_Images"
CHUNK_SIZE = 8192           # bytes per chunk when writing file
REQUEST_TIMEOUT = 10        # seconds

def make_dest_dir(dirname: str) -> Path:
    """Create destination directory if missing and return Path."""
    dest = Path(dirname)
    dest.mkdir(parents=True, exist_ok=True)
    return dest

def filename_from_url(url: str) -> str:
    """Try to extract a filename from the URL path. If none, return None."""
    parsed = urlparse(url)
    # take last part of path
    name = Path(unquote(parsed.path)).name
    if name:
        return name
    return None

def safe_filename_from_headers(headers, fallback_prefix="image"):
    """Try to infer extension from content-type header and return a safe name."""
    content_type = headers.get("Content-Type", "")
    if "/" in content_type:
        main, subtype = content_type.split("/", 1)
        # subtype often contains ; charset=... so split again
        subtype = subtype.split(";", 1)[0].strip()
        if main == "image" and subtype:
            return f"{fallback_prefix}.{subtype}"
    # fallback generic
    return f"{fallback_prefix}"

def download_image(url: str, dest_dir: Path) -> Path:
    """Download image at url into dest_dir and return saved file Path."""
    try:
        # Send GET request with stream=True to avoid loading whole file into memory
        with requests.get(url, stream=True, timeout=REQUEST_TIMEOUT) as resp:
            resp.raise_for_status()  # raise for HTTP errors (4xx/5xx)

            content_type = resp.headers.get("Content-Type", "")
            if not content_type.startswith("image/"):
                raise ValueError(f"URL does not point to an image. Content-Type: {content_type}")

            # determine filename
            name = filename_from_url(url)
            if name:
                # if query parameters were present, name may still be okay
                filename = name
            else:
                # try to use extension from content-type
                filename = safe_filename_from_headers(resp.headers, fallback_prefix="image_" + datetime.now().strftime("%Y%m%d_%H%M%S"))

            # ensure unique filename if file exists
            target = dest_dir / filename
            counter = 1
            while target.exists():
                # insert a counter before extension
                stem = target.stem
                suffix = target.suffix
                target = dest_dir / f"{stem}_{counter}{suffix}"
                counter += 1

            # write file in chunks
            with open(target, "wb") as f:
                for chunk in resp.iter_content(chunk_size=CHUNK_SIZE):
                    if chunk:  # filter out keep-alive chunks
                        f.write(chunk)

            return target

    except requests.exceptions.Timeout:
        raise RuntimeError("Request timed out. Please check your connection or try again later.")
    except requests.exceptions.MissingSchema:
        raise RuntimeError("Invalid URL format. Did you forget 'http://' or 'https://'?")
    except requests.exceptions.ConnectionError as e:
        raise RuntimeError(f"Connection error: {e}")
    except requests.exceptions.HTTPError as e:
        raise RuntimeError(f"HTTP error: {e}")
    except OSError as e:
        raise RuntimeError(f"File system error while saving the image: {e}")

def main():
    print("=== Image fetcher ===")
    url = input("Enter the URL of an image: ").strip()
    if not url:
        print("No URL entered. Exiting.")
        sys.exit(1)

    # create destination directory
    dest_dir = make_dest_dir(DEST_DIR_NAME)

    try:
        saved_path = download_image(url, dest_dir)
        print(f"Image saved to: {saved_path}")
    except ValueError as ve:
        # content-type not image, etc.
        print("Error:", ve)
        sys.exit(1)
    except RuntimeError as re:
        print("Error:", re)
        sys.exit(1)
    except Exception as e:
        # catch-all for unexpected errors
        print("An unexpected error occurred:", e)
        sys.exit(1)

if __name__ == "__main__":
    main()



