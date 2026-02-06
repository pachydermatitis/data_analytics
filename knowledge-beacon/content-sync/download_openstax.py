#!/usr/bin/env python3
"""
Knowledge Beacon - OpenStax Textbook Downloader

Downloads free, peer-reviewed textbooks from OpenStax.
All OpenStax textbooks are CC-BY licensed.

Usage:
    python download_openstax.py --all
    python download_openstax.py --subjects math science
    python download_openstax.py --list

OpenStax provides free textbooks for:
- Math (Algebra, Calculus, Statistics)
- Science (Biology, Chemistry, Physics, Astronomy)
- Social Sciences (Economics, Psychology, Sociology)
- Humanities (US History, World History)
- Business (Accounting, Management)
"""

import argparse
import json
import os
import re
import sqlite3
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path


# Configuration
OPENSTAX_API = "https://openstax.org/api/v2/pages"
DEFAULT_CONTENT_DIR = "/media/usb/content/textbooks"
DEFAULT_DB_PATH = "/opt/knowledge-beacon/database/knowledge.db"

# OpenStax book catalog with direct PDF links
# Updated manually as OpenStax doesn't have a simple API for PDFs
OPENSTAX_BOOKS = {
    "math": [
        {
            "title": "Algebra and Trigonometry",
            "slug": "algebra-and-trigonometry",
            "description": "Comprehensive coverage of algebra and trigonometry concepts",
            "pdf_url": "https://assets.openstax.org/oscms-prodcms/media/documents/AlgebraAndTrigonometry-OP_dVMm6EV.pdf",
            "category": "math",
            "age_level": "teens"
        },
        {
            "title": "College Algebra",
            "slug": "college-algebra",
            "description": "Foundation in algebra for college-level mathematics",
            "pdf_url": "https://assets.openstax.org/oscms-prodcms/media/documents/CollegeAlgebra2e-OP.pdf",
            "category": "math",
            "age_level": "teens"
        },
        {
            "title": "Precalculus",
            "slug": "precalculus",
            "description": "Preparation for calculus including functions and trigonometry",
            "pdf_url": "https://assets.openstax.org/oscms-prodcms/media/documents/Precalculus2e-OP.pdf",
            "category": "math",
            "age_level": "teens"
        },
        {
            "title": "Calculus Volume 1",
            "slug": "calculus-volume-1",
            "description": "Differential calculus fundamentals",
            "pdf_url": "https://assets.openstax.org/oscms-prodcms/media/documents/CalculusVolume1-OP.pdf",
            "category": "math",
            "age_level": "adults"
        },
        {
            "title": "Calculus Volume 2",
            "slug": "calculus-volume-2",
            "description": "Integral calculus and series",
            "pdf_url": "https://assets.openstax.org/oscms-prodcms/media/documents/CalculusVolume2-OP.pdf",
            "category": "math",
            "age_level": "adults"
        },
        {
            "title": "Calculus Volume 3",
            "slug": "calculus-volume-3",
            "description": "Multivariable calculus",
            "pdf_url": "https://assets.openstax.org/oscms-prodcms/media/documents/CalculusVolume3-OP.pdf",
            "category": "math",
            "age_level": "adults"
        },
        {
            "title": "Introductory Statistics",
            "slug": "introductory-statistics",
            "description": "Statistical concepts and data analysis",
            "pdf_url": "https://assets.openstax.org/oscms-prodcms/media/documents/IntroductoryStatistics-OP_7sMnXQu.pdf",
            "category": "math",
            "age_level": "teens"
        },
    ],
    "science": [
        {
            "title": "Biology 2e",
            "slug": "biology-2e",
            "description": "Comprehensive biology for majors and non-majors",
            "pdf_url": "https://assets.openstax.org/oscms-prodcms/media/documents/Biology2e-OP.pdf",
            "category": "science",
            "age_level": "teens"
        },
        {
            "title": "Concepts of Biology",
            "slug": "concepts-biology",
            "description": "Introductory biology for non-majors",
            "pdf_url": "https://assets.openstax.org/oscms-prodcms/media/documents/ConceptsofBiology-OP_7xq2Mjo.pdf",
            "category": "science",
            "age_level": "teens"
        },
        {
            "title": "Chemistry 2e",
            "slug": "chemistry-2e",
            "description": "General chemistry principles and applications",
            "pdf_url": "https://assets.openstax.org/oscms-prodcms/media/documents/Chemistry2e-OP.pdf",
            "category": "science",
            "age_level": "teens"
        },
        {
            "title": "Chemistry: Atoms First 2e",
            "slug": "chemistry-atoms-first-2e",
            "description": "Chemistry with atoms-first approach",
            "pdf_url": "https://assets.openstax.org/oscms-prodcms/media/documents/ChemistryAtomsFirst2e-OP.pdf",
            "category": "science",
            "age_level": "teens"
        },
        {
            "title": "College Physics",
            "slug": "college-physics",
            "description": "Algebra-based physics for science majors",
            "pdf_url": "https://assets.openstax.org/oscms-prodcms/media/documents/CollegePhysics-OP.pdf",
            "category": "science",
            "age_level": "teens"
        },
        {
            "title": "University Physics Volume 1",
            "slug": "university-physics-volume-1",
            "description": "Calculus-based mechanics and thermodynamics",
            "pdf_url": "https://assets.openstax.org/oscms-prodcms/media/documents/UniversityPhysicsVol1-OP_LqP1Kpb.pdf",
            "category": "science",
            "age_level": "adults"
        },
        {
            "title": "University Physics Volume 2",
            "slug": "university-physics-volume-2",
            "description": "Calculus-based electricity, magnetism, and optics",
            "pdf_url": "https://assets.openstax.org/oscms-prodcms/media/documents/UniversityPhysicsVol2-OP.pdf",
            "category": "science",
            "age_level": "adults"
        },
        {
            "title": "University Physics Volume 3",
            "slug": "university-physics-volume-3",
            "description": "Calculus-based modern physics",
            "pdf_url": "https://assets.openstax.org/oscms-prodcms/media/documents/UniversityPhysicsVol3-OP.pdf",
            "category": "science",
            "age_level": "adults"
        },
        {
            "title": "Astronomy",
            "slug": "astronomy",
            "description": "Introduction to astronomy and the universe",
            "pdf_url": "https://assets.openstax.org/oscms-prodcms/media/documents/Astronomy-OP.pdf",
            "category": "science",
            "age_level": "teens"
        },
        {
            "title": "Anatomy and Physiology",
            "slug": "anatomy-and-physiology",
            "description": "Human anatomy and physiology",
            "pdf_url": "https://assets.openstax.org/oscms-prodcms/media/documents/AnatomyandPhysiology-OP_gVUqeL7.pdf",
            "category": "health",
            "age_level": "teens"
        },
    ],
    "social_sciences": [
        {
            "title": "Introduction to Sociology 3e",
            "slug": "introduction-sociology-3e",
            "description": "Sociological concepts and perspectives",
            "pdf_url": "https://assets.openstax.org/oscms-prodcms/media/documents/IntroductiontoSociology3e-OP.pdf",
            "category": "reference",
            "age_level": "teens"
        },
        {
            "title": "Psychology 2e",
            "slug": "psychology-2e",
            "description": "Introduction to psychological science",
            "pdf_url": "https://assets.openstax.org/oscms-prodcms/media/documents/Psychology2e-OP.pdf",
            "category": "reference",
            "age_level": "teens"
        },
        {
            "title": "Principles of Economics 3e",
            "slug": "principles-economics-3e",
            "description": "Micro and macroeconomics principles",
            "pdf_url": "https://assets.openstax.org/oscms-prodcms/media/documents/PrinciplesofEconomics3e-REVISION-OP.pdf",
            "category": "reference",
            "age_level": "teens"
        },
        {
            "title": "American Government 3e",
            "slug": "american-government-3e",
            "description": "US government and politics",
            "pdf_url": "https://assets.openstax.org/oscms-prodcms/media/documents/AmericanGovernment3e-OP_WN1DHFJ.pdf",
            "category": "history",
            "age_level": "teens"
        },
    ],
    "history": [
        {
            "title": "US History",
            "slug": "us-history",
            "description": "American history from pre-colonial to present",
            "pdf_url": "https://assets.openstax.org/oscms-prodcms/media/documents/USHistory-OP.pdf",
            "category": "history",
            "age_level": "teens"
        },
        {
            "title": "World History Volume 1",
            "slug": "world-history-volume-1",
            "description": "World history to 1500",
            "pdf_url": "https://assets.openstax.org/oscms-prodcms/media/documents/WorldHistoryVolume1-OP.pdf",
            "category": "history",
            "age_level": "teens"
        },
        {
            "title": "World History Volume 2",
            "slug": "world-history-volume-2",
            "description": "World history from 1400 to present",
            "pdf_url": "https://assets.openstax.org/oscms-prodcms/media/documents/WorldHistoryVolume2-OP.pdf",
            "category": "history",
            "age_level": "teens"
        },
    ],
    "business": [
        {
            "title": "Principles of Accounting Volume 1",
            "slug": "principles-financial-accounting",
            "description": "Financial accounting fundamentals",
            "pdf_url": "https://assets.openstax.org/oscms-prodcms/media/documents/PrinciplesofAccountingVolume1-OP_3GBZ6zL.pdf",
            "category": "reference",
            "age_level": "adults"
        },
        {
            "title": "Principles of Management",
            "slug": "principles-management",
            "description": "Management theory and practice",
            "pdf_url": "https://assets.openstax.org/oscms-prodcms/media/documents/PrinciplesofManagement-OP_6cSuRlF.pdf",
            "category": "reference",
            "age_level": "adults"
        },
        {
            "title": "Business Ethics",
            "slug": "business-ethics",
            "description": "Ethical frameworks in business",
            "pdf_url": "https://assets.openstax.org/oscms-prodcms/media/documents/BusinessEthics-OP_E1k1TY5.pdf",
            "category": "reference",
            "age_level": "adults"
        },
    ],
}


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


def download_with_progress(url: str, destination: str):
    """Download a file with progress display."""
    temp_path = destination + ".downloading"

    try:
        response = urllib.request.urlopen(url, timeout=60)
        total_size = int(response.headers.get('Content-Length', 0))

        with open(temp_path, 'wb') as f:
            downloaded = 0
            block_size = 1024 * 1024  # 1 MB

            while True:
                buffer = response.read(block_size)
                if not buffer:
                    break

                f.write(buffer)
                downloaded += len(buffer)

                if total_size > 0:
                    percent = (downloaded / total_size) * 100
                    print(f"\r  Progress: {percent:.1f}% ({format_size(downloaded)})", end='', flush=True)

        print()  # New line

        os.rename(temp_path, destination)
        return True

    except Exception as e:
        log(f"Download failed: {e}", "ERROR")
        if os.path.exists(temp_path):
            os.remove(temp_path)
        return False


def download_book(book: dict, output_dir: str) -> dict:
    """Download a single textbook."""
    filename = f"openstax_{book['slug']}.pdf"
    output_path = Path(output_dir) / filename

    # Skip if exists
    if output_path.exists():
        book['file_path'] = str(output_path)
        book['file_size'] = output_path.stat().st_size
        log(f"Already downloaded: {book['title']}")
        return book

    log(f"Downloading: {book['title']}")

    if download_with_progress(book['pdf_url'], str(output_path)):
        book['file_path'] = str(output_path)
        book['file_size'] = output_path.stat().st_size
        return book

    return None


def add_to_catalog(db_path: str, books: list):
    """Add downloaded books to the content catalog database."""
    if not os.path.exists(db_path):
        log(f"Database not found: {db_path}", "WARN")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    count = 0
    for book in books:
        if not book or 'file_path' not in book:
            continue

        try:
            cursor.execute('''
                INSERT OR REPLACE INTO content
                (title, description, content_type, category, age_level, file_path,
                 file_size, language, source, source_url, license, author)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                book['title'],
                book.get('description', ''),
                'course',
                book.get('category', 'reference'),
                book.get('age_level', 'teens'),
                book['file_path'],
                book.get('file_size', 0),
                'en',
                'openstax',
                f"https://openstax.org/details/books/{book['slug']}",
                'cc-by',
                'OpenStax'
            ))
            count += 1
        except Exception as e:
            log(f"Error adding book to catalog: {e}", "WARN")

    conn.commit()
    conn.close()
    log(f"Added {count} textbooks to catalog")


def list_books():
    """List all available OpenStax textbooks."""
    print("\nAvailable OpenStax Textbooks:")
    print("=" * 60)

    for subject, books in OPENSTAX_BOOKS.items():
        print(f"\n{subject.upper().replace('_', ' ')}")
        print("-" * 40)
        for book in books:
            print(f"  - {book['title']}")

    total = sum(len(books) for books in OPENSTAX_BOOKS.values())
    print(f"\nTotal: {total} textbooks available")


def main():
    parser = argparse.ArgumentParser(
        description='Download OpenStax textbooks for Knowledge Beacon'
    )
    parser.add_argument(
        '--all', '-a',
        action='store_true',
        help='Download all available textbooks'
    )
    parser.add_argument(
        '--subjects', '-s',
        nargs='+',
        choices=list(OPENSTAX_BOOKS.keys()),
        help='Download textbooks from specific subjects'
    )
    parser.add_argument(
        '--list', '-l',
        action='store_true',
        help='List available textbooks and exit'
    )
    parser.add_argument(
        '--output-dir', '-o',
        default=DEFAULT_CONTENT_DIR,
        help='Output directory for textbooks'
    )
    parser.add_argument(
        '--database', '-d',
        default=DEFAULT_DB_PATH,
        help='Path to Knowledge Beacon database'
    )
    parser.add_argument(
        '--skip-catalog',
        action='store_true',
        help='Skip adding to content catalog'
    )

    args = parser.parse_args()

    # List mode
    if args.list:
        list_books()
        return

    # Determine which books to download
    books_to_download = []

    if args.all:
        for books in OPENSTAX_BOOKS.values():
            books_to_download.extend(books)
    elif args.subjects:
        for subject in args.subjects:
            if subject in OPENSTAX_BOOKS:
                books_to_download.extend(OPENSTAX_BOOKS[subject])
    else:
        # Default: download a curated starter set
        log("No subjects specified. Downloading starter set...")
        starter_subjects = ['math', 'science']
        for subject in starter_subjects:
            books_to_download.extend(OPENSTAX_BOOKS.get(subject, [])[:3])

    if not books_to_download:
        log("No books to download. Use --list to see available options.", "WARN")
        return

    # Create output directory
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Download books
    log(f"Downloading {len(books_to_download)} textbooks...")
    downloaded = []

    for i, book in enumerate(books_to_download, 1):
        print(f"\n[{i}/{len(books_to_download)}] {book['title']}")
        result = download_book(book, str(output_dir))
        if result:
            downloaded.append(result)

        # Be nice to the server
        time.sleep(1)

    # Add to catalog
    if not args.skip_catalog:
        add_to_catalog(args.database, downloaded)

    # Summary
    total_size = sum(b.get('file_size', 0) for b in downloaded)
    print(f"\n{'='*60}")
    print(f"Download Complete!")
    print(f"  Textbooks downloaded: {len(downloaded)}")
    print(f"  Total size: {format_size(total_size)}")
    print(f"  Location: {output_dir}")
    print(f"\nAll OpenStax textbooks are CC-BY licensed.")


if __name__ == '__main__':
    main()
