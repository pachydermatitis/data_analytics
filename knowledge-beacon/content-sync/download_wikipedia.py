#!/usr/bin/env python3
"""
Knowledge Beacon - Wikipedia ZIM File Downloader

Downloads Wikipedia ZIM files from Kiwix for offline viewing.
Supports various Wikipedia versions (full, mini, nopic, etc.)

Usage:
    python download_wikipedia.py --language en --type wikipedia_mini

Available types:
    - wikipedia: Full Wikipedia with images (50-90GB)
    - wikipedia_mini: Simplified Wikipedia (1-2GB)
    - wikipedia_nopic: Wikipedia without images (10-20GB)
    - wiktionary: Dictionary
    - wikivoyage: Travel guide
    - wikibooks: Textbooks
"""

import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
import urllib.request
from datetime import datetime
from pathlib import Path


# Configuration
KIWIX_LIBRARY_URL = "https://library.kiwix.org/catalog/v2/entries"
KIWIX_DOWNLOAD_BASE = "https://download.kiwix.org/zim/"
DEFAULT_CONTENT_DIR = "/media/usb/content/zim"
DEFAULT_DB_PATH = "/opt/knowledge-beacon/database/knowledge.db"


def log(message: str, level: str = "INFO"):
    """Print formatted log message."""
    colors = {
        "INFO": "\033[92m",
        "WARN": "\033[93m",
        "ERROR": "\033[91m",
        "DEBUG": "\033[94m"
    }
    reset = "\033[0m"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"{colors.get(level, '')}{timestamp} [{level}]{reset} {message}")


def get_zim_list(language: str = "en") -> list:
    """
    Fetch available ZIM files from Kiwix library.
    """
    log(f"Fetching ZIM catalog for language: {language}")

    # Common ZIM files with direct URLs
    zim_options = {
        "en": {
            "wikipedia": f"wikipedia/wikipedia_{language}_all_maxi",
            "wikipedia_mini": f"wikipedia/wikipedia_{language}_all_mini",
            "wikipedia_nopic": f"wikipedia/wikipedia_{language}_all_nopic",
            "wiktionary": f"wiktionary/wiktionary_{language}_all_maxi",
            "wikivoyage": f"wikivoyage/wikivoyage_{language}_all_maxi",
            "wikibooks": f"wikibooks/wikibooks_{language}_all_maxi",
        }
    }

    # Get language-specific options or default to English structure
    options = zim_options.get(language, {
        f"wikipedia_{language}": f"wikipedia/wikipedia_{language}_all_mini",
    })

    return options


def find_latest_zim(base_name: str) -> tuple:
    """
    Find the latest version of a ZIM file.
    Returns (filename, url, size_bytes)
    """
    # Try to find the file directly
    # Kiwix uses date-based versioning: wikipedia_en_all_mini_2024-01.zim
    try:
        # Get directory listing
        dir_url = f"{KIWIX_DOWNLOAD_BASE}{base_name.rsplit('/', 1)[0]}/"
        response = urllib.request.urlopen(dir_url, timeout=30)
        content = response.read().decode('utf-8')

        # Parse for ZIM files
        pattern = rf'href="({base_name.split("/")[-1]}_\d{{4}}-\d{{2}}\.zim)"'
        matches = re.findall(pattern, content)

        if matches:
            # Get latest
            latest = sorted(matches)[-1]
            file_url = f"{KIWIX_DOWNLOAD_BASE}{base_name.rsplit('/', 1)[0]}/{latest}"

            # Get file size
            head_req = urllib.request.Request(file_url, method='HEAD')
            head_resp = urllib.request.urlopen(head_req, timeout=30)
            size = int(head_resp.headers.get('Content-Length', 0))

            return (latest, file_url, size)

    except Exception as e:
        log(f"Error finding ZIM file: {e}", "WARN")

    return (None, None, 0)


def format_size(size_bytes: int) -> str:
    """Format bytes as human-readable size."""
    if size_bytes == 0:
        return "0 B"
    units = ['B', 'KB', 'MB', 'GB', 'TB']
    i = 0
    while size_bytes >= 1024 and i < len(units) - 1:
        size_bytes /= 1024
        i += 1
    return f"{size_bytes:.1f} {units[i]}"


def download_with_progress(url: str, destination: str, expected_size: int = 0):
    """
    Download a file with progress display.
    """
    log(f"Downloading: {url}")
    log(f"Destination: {destination}")

    if expected_size:
        log(f"Expected size: {format_size(expected_size)}")

    # Create temp file
    temp_path = destination + ".downloading"

    try:
        response = urllib.request.urlopen(url, timeout=60)
        total_size = int(response.headers.get('Content-Length', expected_size))

        with open(temp_path, 'wb') as f:
            downloaded = 0
            block_size = 1024 * 1024  # 1 MB blocks

            while True:
                buffer = response.read(block_size)
                if not buffer:
                    break

                f.write(buffer)
                downloaded += len(buffer)

                # Show progress
                if total_size > 0:
                    percent = (downloaded / total_size) * 100
                    print(f"\rProgress: {percent:.1f}% ({format_size(downloaded)} / {format_size(total_size)})", end='', flush=True)
                else:
                    print(f"\rDownloaded: {format_size(downloaded)}", end='', flush=True)

        print()  # New line after progress

        # Rename temp file to final
        os.rename(temp_path, destination)
        log(f"Download complete: {destination}")

        return True

    except Exception as e:
        log(f"Download failed: {e}", "ERROR")
        if os.path.exists(temp_path):
            os.remove(temp_path)
        return False


def verify_checksum(filepath: str, expected_hash: str = None) -> bool:
    """
    Verify file integrity using SHA256.
    """
    if not expected_hash:
        log("No checksum provided, skipping verification", "WARN")
        return True

    log(f"Verifying checksum for: {filepath}")

    sha256 = hashlib.sha256()
    with open(filepath, 'rb') as f:
        while chunk := f.read(8192):
            sha256.update(chunk)

    actual_hash = sha256.hexdigest()

    if actual_hash.lower() == expected_hash.lower():
        log("Checksum verified successfully")
        return True
    else:
        log(f"Checksum mismatch! Expected: {expected_hash}, Got: {actual_hash}", "ERROR")
        return False


def add_to_catalog(db_path: str, zim_info: dict):
    """
    Add downloaded ZIM to the content catalog database.
    """
    log(f"Adding to catalog: {zim_info['title']}")

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute('''
        INSERT OR REPLACE INTO content
        (title, description, content_type, category, age_level, file_path,
         file_size, language, source, license)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        zim_info['title'],
        zim_info.get('description', f"Wikipedia ({zim_info['language']})"),
        'article',
        'reference',
        'all',
        zim_info['file_path'],
        zim_info['file_size'],
        zim_info['language'],
        'wikipedia',
        'cc-by-sa'
    ))

    conn.commit()
    conn.close()

    log("Added to catalog")


def main():
    parser = argparse.ArgumentParser(
        description='Download Wikipedia ZIM files for Knowledge Beacon'
    )
    parser.add_argument(
        '--language', '-l',
        default='en',
        help='Language code (e.g., en, es, fr, de)'
    )
    parser.add_argument(
        '--type', '-t',
        default='wikipedia_mini',
        help='ZIM type: wikipedia, wikipedia_mini, wikipedia_nopic, wiktionary, etc.'
    )
    parser.add_argument(
        '--output-dir', '-o',
        default=DEFAULT_CONTENT_DIR,
        help='Output directory for ZIM files'
    )
    parser.add_argument(
        '--database', '-d',
        default=DEFAULT_DB_PATH,
        help='Path to Knowledge Beacon database'
    )
    parser.add_argument(
        '--list', '-L',
        action='store_true',
        help='List available ZIM files'
    )
    parser.add_argument(
        '--skip-catalog',
        action='store_true',
        help='Skip adding to content catalog'
    )

    args = parser.parse_args()

    # Get available ZIMs
    zim_options = get_zim_list(args.language)

    # List mode
    if args.list:
        print("\nAvailable ZIM files:")
        print("-" * 40)
        for name, base_path in zim_options.items():
            filename, url, size = find_latest_zim(base_path)
            if filename:
                print(f"  {name}: {filename} ({format_size(size)})")
            else:
                print(f"  {name}: (not found)")
        return

    # Validate type
    if args.type not in zim_options:
        log(f"Unknown ZIM type: {args.type}", "ERROR")
        log(f"Available types: {', '.join(zim_options.keys())}")
        sys.exit(1)

    # Find latest version
    base_path = zim_options[args.type]
    filename, url, size = find_latest_zim(base_path)

    if not filename:
        log(f"Could not find ZIM file for: {args.type}", "ERROR")
        sys.exit(1)

    # Create output directory
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / filename

    # Check if already exists
    if output_path.exists():
        existing_size = output_path.stat().st_size
        if existing_size == size:
            log(f"File already exists with correct size: {output_path}")
        else:
            log(f"File exists but size differs. Re-downloading...", "WARN")
            os.remove(output_path)

    # Download
    if not output_path.exists():
        print(f"\nDownloading: {filename}")
        print(f"Size: {format_size(size)}")
        print(f"This may take a while...\n")

        success = download_with_progress(url, str(output_path), size)

        if not success:
            log("Download failed", "ERROR")
            sys.exit(1)

    # Add to catalog
    if not args.skip_catalog and os.path.exists(args.database):
        zim_info = {
            'title': f"Wikipedia ({args.language.upper()})",
            'description': f"Wikipedia encyclopedia in {args.language}",
            'file_path': str(output_path),
            'file_size': size,
            'language': args.language
        }
        add_to_catalog(args.database, zim_info)

    print("\nDone!")
    print(f"ZIM file: {output_path}")
    print(f"\nTo use with Kiwix:")
    print(f"  kiwix-serve {output_path} --port 8080")


if __name__ == '__main__':
    main()
