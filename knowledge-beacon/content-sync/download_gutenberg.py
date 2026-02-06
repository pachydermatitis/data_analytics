#!/usr/bin/env python3
"""
Knowledge Beacon - Project Gutenberg Downloader

Downloads public domain ebooks from Project Gutenberg.
Supports various formats and selective downloading.

Usage:
    python download_gutenberg.py --count 100 --format epub
    python download_gutenberg.py --popular
    python download_gutenberg.py --subjects "Science Fiction" "Philosophy"

License: All Project Gutenberg content is public domain in the USA.
"""

import argparse
import csv
import json
import os
import re
import sqlite3
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path
from urllib.parse import quote


# Configuration
GUTENBERG_CATALOG_URL = "https://www.gutenberg.org/cache/epub/feeds/pg_catalog.csv"
GUTENBERG_MIRROR = "https://www.gutenberg.org"
DEFAULT_CONTENT_DIR = "/media/usb/content/books"
DEFAULT_DB_PATH = "/opt/knowledge-beacon/database/knowledge.db"

# Popular books (curated list of Gutenberg IDs)
POPULAR_BOOKS = [
    1342,   # Pride and Prejudice
    11,     # Alice's Adventures in Wonderland
    1661,   # Sherlock Holmes
    84,     # Frankenstein
    1952,   # The Yellow Wallpaper
    98,     # A Tale of Two Cities
    1400,   # Great Expectations
    345,    # Dracula
    2701,   # Moby Dick
    74,     # The Adventures of Tom Sawyer
    76,     # Adventures of Huckleberry Finn
    174,    # The Picture of Dorian Gray
    219,    # Heart of Darkness
    5200,   # Metamorphosis
    1232,   # The Prince
    2542,   # A Doll's House
    161,    # Sense and Sensibility
    1260,   # Jane Eyre
    768,    # Wuthering Heights
    2641,   # A Room with a View
    120,    # Treasure Island
    16328,  # Beowulf
    135,    # Les Miserables
    2814,   # Dubliners
    64317,  # The Great Gatsby
    1184,   # The Count of Monte Cristo
    45,     # Anne of Green Gables
    1497,   # The Republic
    30254,  # The Romance of Lust
    6130,   # The Iliad
    1727,   # The Odyssey
    100,    # The Complete Works of Shakespeare
    55,     # The Wonderful Wizard of Oz
    43,     # The Strange Case of Dr. Jekyll and Mr. Hyde
    41,     # The Legend of Sleepy Hollow
    996,    # Don Quixote
    209,    # The Turn of the Screw
    4300,   # Ulysses
    1080,   # A Modest Proposal
    244,    # A Study in Scarlet
    2591,   # Grimm's Fairy Tales
    1260,   # Jane Eyre
    2000,   # Don Quixote (Spanish)
]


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


def format_size(size_bytes: int) -> str:
    """Format bytes as human-readable size."""
    if size_bytes == 0:
        return "0 B"
    units = ['B', 'KB', 'MB', 'GB']
    i = 0
    while size_bytes >= 1024 and i < len(units) - 1:
        size_bytes /= 1024
        i += 1
    return f"{size_bytes:.1f} {units[i]}"


def download_catalog(cache_dir: str) -> str:
    """
    Download the Project Gutenberg catalog CSV.
    """
    cache_path = Path(cache_dir) / "pg_catalog.csv"
    cache_path.parent.mkdir(parents=True, exist_ok=True)

    # Check if cache is recent (less than 7 days old)
    if cache_path.exists():
        age = time.time() - cache_path.stat().st_mtime
        if age < 7 * 24 * 3600:
            log(f"Using cached catalog ({age/3600:.1f} hours old)")
            return str(cache_path)

    log("Downloading Project Gutenberg catalog...")

    try:
        urllib.request.urlretrieve(GUTENBERG_CATALOG_URL, str(cache_path))
        log(f"Catalog downloaded: {format_size(cache_path.stat().st_size)}")
    except Exception as e:
        log(f"Failed to download catalog: {e}", "ERROR")
        if cache_path.exists():
            log("Using existing cache")
            return str(cache_path)
        sys.exit(1)

    return str(cache_path)


def parse_catalog(catalog_path: str, filters: dict = None) -> list:
    """
    Parse the Gutenberg catalog and apply filters.
    Returns list of book metadata dicts.
    """
    books = []

    with open(catalog_path, 'r', encoding='utf-8') as f:
        # Skip BOM if present
        content = f.read()
        if content.startswith('\ufeff'):
            content = content[1:]

        reader = csv.DictReader(content.splitlines())

        for row in reader:
            try:
                book = {
                    'id': int(row.get('Text#', 0)),
                    'title': row.get('Title', '').strip(),
                    'author': row.get('Authors', '').strip(),
                    'language': row.get('Language', 'en').strip().split(';')[0],
                    'subjects': row.get('Subjects', '').strip(),
                    'type': row.get('Type', '').strip(),
                }

                # Skip non-text items
                if book['type'] and 'Text' not in book['type']:
                    continue

                # Skip if no title
                if not book['title'] or book['id'] == 0:
                    continue

                # Apply filters
                if filters:
                    if filters.get('ids') and book['id'] not in filters['ids']:
                        continue
                    if filters.get('language') and book['language'] != filters['language']:
                        continue
                    if filters.get('subjects'):
                        subjects_lower = book['subjects'].lower()
                        if not any(s.lower() in subjects_lower for s in filters['subjects']):
                            continue

                books.append(book)

            except Exception as e:
                continue

    return books


def get_book_url(book_id: int, format_type: str = 'epub') -> tuple:
    """
    Get download URL for a book in the specified format.
    Returns (url, extension)
    """
    format_map = {
        'epub': (f'{GUTENBERG_MIRROR}/ebooks/{book_id}.epub3.images', '.epub'),
        'epub_noimages': (f'{GUTENBERG_MIRROR}/ebooks/{book_id}.epub.noimages', '.epub'),
        'kindle': (f'{GUTENBERG_MIRROR}/ebooks/{book_id}.kf8.images', '.azw3'),
        'html': (f'{GUTENBERG_MIRROR}/files/{book_id}/{book_id}-h.htm', '.html'),
        'txt': (f'{GUTENBERG_MIRROR}/files/{book_id}/{book_id}.txt', '.txt'),
    }

    return format_map.get(format_type, format_map['epub'])


def download_book(book: dict, output_dir: str, format_type: str = 'epub') -> dict:
    """
    Download a single book.
    Returns updated book dict with file_path and file_size.
    """
    url, ext = get_book_url(book['id'], format_type)

    # Create safe filename
    safe_title = re.sub(r'[^\w\s-]', '', book['title'])[:50].strip()
    safe_author = re.sub(r'[^\w\s-]', '', book['author'].split(',')[0])[:30].strip()
    filename = f"{book['id']}_{safe_author}_{safe_title}{ext}"
    filename = re.sub(r'\s+', '_', filename)

    output_path = Path(output_dir) / filename

    # Skip if exists
    if output_path.exists():
        book['file_path'] = str(output_path)
        book['file_size'] = output_path.stat().st_size
        return book

    try:
        # Try primary URL
        urllib.request.urlretrieve(url, str(output_path))
        book['file_path'] = str(output_path)
        book['file_size'] = output_path.stat().st_size
        return book

    except Exception as e:
        # Try alternate URL format
        try:
            alt_url = f'{GUTENBERG_MIRROR}/cache/epub/{book["id"]}/pg{book["id"]}.epub'
            urllib.request.urlretrieve(alt_url, str(output_path))
            book['file_path'] = str(output_path)
            book['file_size'] = output_path.stat().st_size
            return book
        except:
            log(f"Failed to download book {book['id']}: {book['title'][:40]}", "WARN")
            return None


def add_to_catalog(db_path: str, books: list):
    """
    Add downloaded books to the content catalog database.
    """
    if not os.path.exists(db_path):
        log(f"Database not found: {db_path}", "WARN")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    count = 0
    for book in books:
        if not book or 'file_path' not in book:
            continue

        # Determine category from subjects
        subjects = book.get('subjects', '').lower()
        if 'fiction' in subjects:
            category = 'literature'
        elif 'science' in subjects:
            category = 'science'
        elif 'history' in subjects:
            category = 'history'
        elif 'philosophy' in subjects:
            category = 'reference'
        elif 'children' in subjects or 'juvenile' in subjects:
            category = 'kids'
        else:
            category = 'literature'

        # Determine age level
        if 'children' in subjects or 'juvenile' in subjects:
            age_level = 'kids'
        else:
            age_level = 'all'

        try:
            cursor.execute('''
                INSERT OR REPLACE INTO content
                (title, description, content_type, category, age_level, file_path,
                 file_size, language, source, source_url, license, author)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                book['title'],
                book.get('subjects', '')[:500],
                'book',
                category,
                age_level,
                book['file_path'],
                book.get('file_size', 0),
                book.get('language', 'en')[:2],
                'gutenberg',
                f"https://www.gutenberg.org/ebooks/{book['id']}",
                'public_domain',
                book.get('author', '')[:200]
            ))
            count += 1
        except Exception as e:
            log(f"Error adding book to catalog: {e}", "WARN")

    conn.commit()
    conn.close()
    log(f"Added {count} books to catalog")


def main():
    parser = argparse.ArgumentParser(
        description='Download Project Gutenberg ebooks for Knowledge Beacon'
    )
    parser.add_argument(
        '--count', '-n',
        type=int,
        default=100,
        help='Number of books to download'
    )
    parser.add_argument(
        '--format', '-f',
        choices=['epub', 'epub_noimages', 'kindle', 'html', 'txt'],
        default='epub',
        help='Book format to download'
    )
    parser.add_argument(
        '--language', '-l',
        default='en',
        help='Language code (e.g., en, es, fr)'
    )
    parser.add_argument(
        '--subjects', '-s',
        nargs='+',
        help='Filter by subjects (e.g., "Science Fiction" "Philosophy")'
    )
    parser.add_argument(
        '--popular',
        action='store_true',
        help='Download curated list of popular classics'
    )
    parser.add_argument(
        '--ids',
        nargs='+',
        type=int,
        help='Specific book IDs to download'
    )
    parser.add_argument(
        '--output-dir', '-o',
        default=DEFAULT_CONTENT_DIR,
        help='Output directory for books'
    )
    parser.add_argument(
        '--database', '-d',
        default=DEFAULT_DB_PATH,
        help='Path to Knowledge Beacon database'
    )
    parser.add_argument(
        '--cache-dir',
        default='/tmp/gutenberg_cache',
        help='Directory for caching catalog'
    )
    parser.add_argument(
        '--skip-catalog',
        action='store_true',
        help='Skip adding to content catalog'
    )
    parser.add_argument(
        '--list-subjects',
        action='store_true',
        help='List available subjects and exit'
    )

    args = parser.parse_args()

    # Create output directory
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Download catalog
    catalog_path = download_catalog(args.cache_dir)

    # Build filters
    filters = {
        'language': args.language,
        'subjects': args.subjects,
        'ids': set(args.ids) if args.ids else None
    }

    if args.popular:
        filters['ids'] = set(POPULAR_BOOKS)

    # Parse catalog
    log("Parsing catalog...")
    books = parse_catalog(catalog_path, filters)
    log(f"Found {len(books)} matching books")

    # List subjects mode
    if args.list_subjects:
        subjects = set()
        for book in books:
            for subject in book.get('subjects', '').split(';'):
                subject = subject.strip()
                if subject:
                    subjects.add(subject)

        print("\nAvailable subjects:")
        for subject in sorted(subjects)[:100]:
            print(f"  - {subject}")
        return

    # Limit to requested count
    books = books[:args.count]

    if not books:
        log("No books to download", "WARN")
        return

    # Download books
    log(f"Downloading {len(books)} books...")
    downloaded = []

    for i, book in enumerate(books, 1):
        print(f"\r[{i}/{len(books)}] Downloading: {book['title'][:50]}...", end='', flush=True)

        result = download_book(book, str(output_dir), args.format)
        if result:
            downloaded.append(result)

        # Be nice to the server
        time.sleep(0.5)

    print()  # New line
    log(f"Downloaded {len(downloaded)} books")

    # Add to catalog
    if not args.skip_catalog:
        add_to_catalog(args.database, downloaded)

    # Summary
    total_size = sum(b.get('file_size', 0) for b in downloaded)
    print(f"\nSummary:")
    print(f"  Books downloaded: {len(downloaded)}")
    print(f"  Total size: {format_size(total_size)}")
    print(f"  Location: {output_dir}")


if __name__ == '__main__':
    main()
