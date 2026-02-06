#!/usr/bin/env python3
"""
Knowledge Beacon - Content Catalog Builder

Scans content directories and builds/updates the SQLite catalog.
Useful for:
- Initial catalog population
- Rebuilding after manual content additions
- Verifying catalog integrity

Usage:
    python build_catalog.py --scan-all
    python build_catalog.py --scan /path/to/content
    python build_catalog.py --verify
"""

import argparse
import hashlib
import json
import mimetypes
import os
import re
import sqlite3
from datetime import datetime
from pathlib import Path


# Configuration
DEFAULT_CONTENT_DIR = "/media/usb/content"
DEFAULT_DB_PATH = "/opt/knowledge-beacon/database/knowledge.db"
DEFAULT_SCHEMA_PATH = "/opt/knowledge-beacon/database/schema.sql"

# File type mappings
CONTENT_TYPE_MAP = {
    # Books
    '.epub': 'book',
    '.mobi': 'book',
    '.azw': 'book',
    '.azw3': 'book',
    '.pdf': 'book',
    '.djvu': 'book',

    # Articles/Documents
    '.html': 'article',
    '.htm': 'article',
    '.txt': 'article',
    '.md': 'article',
    '.rst': 'article',

    # Video
    '.mp4': 'video',
    '.webm': 'video',
    '.mkv': 'video',
    '.avi': 'video',
    '.mov': 'video',

    # Audio
    '.mp3': 'audio',
    '.ogg': 'audio',
    '.wav': 'audio',
    '.flac': 'audio',
    '.m4a': 'audio',

    # Special
    '.zim': 'article',  # Kiwix files
}

# Category detection patterns
CATEGORY_PATTERNS = {
    'science': ['science', 'physics', 'chemistry', 'biology', 'astronomy', 'geology'],
    'math': ['math', 'calculus', 'algebra', 'geometry', 'statistics', 'arithmetic'],
    'literature': ['literature', 'novel', 'fiction', 'poetry', 'drama', 'classic'],
    'history': ['history', 'historical', 'ancient', 'medieval', 'world war', 'civilization'],
    'languages': ['language', 'grammar', 'vocabulary', 'dictionary', 'linguistic'],
    'arts': ['art', 'music', 'painting', 'sculpture', 'dance', 'theater'],
    'technology': ['programming', 'computer', 'software', 'engineering', 'technology'],
    'health': ['health', 'medicine', 'medical', 'anatomy', 'nutrition', 'psychology'],
    'kids': ['children', 'kids', 'juvenile', 'young readers', 'fairy tale'],
    'reference': ['encyclopedia', 'dictionary', 'reference', 'guide', 'manual', 'handbook'],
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
    units = ['B', 'KB', 'MB', 'GB', 'TB']
    i = 0
    while size_bytes >= 1024 and i < len(units) - 1:
        size_bytes /= 1024
        i += 1
    return f"{size_bytes:.1f} {units[i]}"


def init_database(db_path: str, schema_path: str):
    """Initialize database with schema if it doesn't exist."""
    if os.path.exists(db_path):
        return

    log(f"Initializing database: {db_path}")
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    if os.path.exists(schema_path):
        conn = sqlite3.connect(db_path)
        with open(schema_path, 'r') as f:
            conn.executescript(f.read())
        conn.commit()
        conn.close()
        log("Database initialized from schema")
    else:
        log(f"Schema file not found: {schema_path}", "ERROR")


def calculate_checksum(filepath: str, algorithm: str = 'sha256') -> str:
    """Calculate file checksum."""
    hash_obj = hashlib.new(algorithm)
    with open(filepath, 'rb') as f:
        while chunk := f.read(8192):
            hash_obj.update(chunk)
    return hash_obj.hexdigest()


def detect_content_type(filepath: str) -> str:
    """Detect content type based on file extension."""
    ext = Path(filepath).suffix.lower()
    return CONTENT_TYPE_MAP.get(ext, 'tool')


def detect_category(filepath: str, title: str = '') -> str:
    """Detect category based on path and title."""
    text = f"{filepath} {title}".lower()

    for category, patterns in CATEGORY_PATTERNS.items():
        for pattern in patterns:
            if pattern in text:
                return category

    return 'reference'


def detect_language(filepath: str, title: str = '') -> str:
    """Detect language from filepath or title."""
    text = f"{filepath} {title}".lower()

    # Language patterns
    language_patterns = {
        'en': ['english', '_en_', '/en/', 'eng'],
        'es': ['spanish', '_es_', '/es/', 'espanol'],
        'fr': ['french', '_fr_', '/fr/', 'francais'],
        'de': ['german', '_de_', '/de/', 'deutsch'],
        'it': ['italian', '_it_', '/it/', 'italiano'],
        'pt': ['portuguese', '_pt_', '/pt/', 'portugues'],
        'ru': ['russian', '_ru_', '/ru/'],
        'zh': ['chinese', '_zh_', '/zh/', 'mandarin'],
        'ja': ['japanese', '_ja_', '/ja/'],
        'ar': ['arabic', '_ar_', '/ar/'],
    }

    for lang, patterns in language_patterns.items():
        for pattern in patterns:
            if pattern in text:
                return lang

    return 'en'


def extract_title(filepath: str) -> str:
    """Extract a readable title from filepath."""
    name = Path(filepath).stem

    # Remove common prefixes
    prefixes = ['pg', 'openstax_', 'gutenberg_', 'wiki_']
    for prefix in prefixes:
        if name.lower().startswith(prefix):
            name = name[len(prefix):]

    # Remove numeric IDs at start
    name = re.sub(r'^\d+_?', '', name)

    # Replace separators with spaces
    name = re.sub(r'[_\-]+', ' ', name)

    # Title case
    name = name.title()

    return name.strip() or Path(filepath).stem


def extract_author(filepath: str) -> str:
    """Try to extract author from filepath."""
    name = Path(filepath).stem

    # Common pattern: ID_Author_Title
    parts = name.split('_')
    if len(parts) >= 3:
        # Skip ID, author might be second part
        potential_author = parts[1]
        if not potential_author.isdigit() and len(potential_author) > 2:
            return potential_author.replace('-', ' ').title()

    return ''


def scan_directory(content_dir: str) -> list:
    """Scan directory for content files."""
    content_items = []

    for root, dirs, files in os.walk(content_dir):
        # Skip hidden directories
        dirs[:] = [d for d in dirs if not d.startswith('.')]

        for filename in files:
            # Skip hidden files and temp files
            if filename.startswith('.') or filename.endswith('.downloading'):
                continue

            filepath = os.path.join(root, filename)
            ext = Path(filename).suffix.lower()

            # Only process known content types
            if ext not in CONTENT_TYPE_MAP:
                continue

            try:
                stat = os.stat(filepath)

                item = {
                    'file_path': filepath,
                    'file_size': stat.st_size,
                    'title': extract_title(filepath),
                    'author': extract_author(filepath),
                    'content_type': detect_content_type(filepath),
                    'category': detect_category(filepath, extract_title(filepath)),
                    'language': detect_language(filepath, extract_title(filepath)),
                    'created_at': datetime.fromtimestamp(stat.st_ctime).isoformat(),
                }

                # Determine source from path
                if 'gutenberg' in filepath.lower():
                    item['source'] = 'gutenberg'
                    item['license'] = 'public_domain'
                elif 'openstax' in filepath.lower():
                    item['source'] = 'openstax'
                    item['license'] = 'cc-by'
                elif 'wikipedia' in filepath.lower() or '.zim' in filepath.lower():
                    item['source'] = 'wikipedia'
                    item['license'] = 'cc-by-sa'
                elif 'archive' in filepath.lower():
                    item['source'] = 'archive'
                    item['license'] = 'public_domain'
                else:
                    item['source'] = 'custom'
                    item['license'] = 'unknown'

                content_items.append(item)

            except Exception as e:
                log(f"Error processing {filepath}: {e}", "WARN")

    return content_items


def add_to_catalog(db_path: str, items: list, update_existing: bool = False):
    """Add items to the content catalog."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    added = 0
    updated = 0
    skipped = 0

    for item in items:
        # Check if exists
        cursor.execute('SELECT id FROM content WHERE file_path = ?', (item['file_path'],))
        existing = cursor.fetchone()

        if existing and not update_existing:
            skipped += 1
            continue

        try:
            if existing:
                # Update
                cursor.execute('''
                    UPDATE content SET
                        title = ?, file_size = ?, content_type = ?, category = ?,
                        language = ?, source = ?, license = ?, author = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE file_path = ?
                ''', (
                    item['title'], item['file_size'], item['content_type'],
                    item['category'], item['language'], item['source'],
                    item['license'], item.get('author', ''), item['file_path']
                ))
                updated += 1
            else:
                # Insert
                cursor.execute('''
                    INSERT INTO content
                    (title, description, content_type, category, age_level, file_path,
                     file_size, language, source, license, author)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    item['title'],
                    '',  # description
                    item['content_type'],
                    item['category'],
                    'all',  # age_level
                    item['file_path'],
                    item['file_size'],
                    item['language'],
                    item['source'],
                    item['license'],
                    item.get('author', '')
                ))
                added += 1

        except Exception as e:
            log(f"Error adding item: {e}", "WARN")
            skipped += 1

    conn.commit()
    conn.close()

    return added, updated, skipped


def verify_catalog(db_path: str) -> dict:
    """Verify catalog integrity - check that files exist."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute('SELECT id, title, file_path FROM content')
    items = cursor.fetchall()

    results = {
        'total': len(items),
        'valid': 0,
        'missing': [],
        'orphaned': []
    }

    for item_id, title, file_path in items:
        if os.path.exists(file_path):
            results['valid'] += 1
        else:
            results['missing'].append({
                'id': item_id,
                'title': title,
                'file_path': file_path
            })

    conn.close()
    return results


def remove_missing(db_path: str):
    """Remove catalog entries for missing files."""
    results = verify_catalog(db_path)

    if not results['missing']:
        log("No missing files to remove")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    for item in results['missing']:
        cursor.execute('DELETE FROM content WHERE id = ?', (item['id'],))
        log(f"Removed: {item['title']}")

    conn.commit()
    conn.close()

    log(f"Removed {len(results['missing'])} entries")


def rebuild_fts(db_path: str):
    """Rebuild the full-text search index."""
    log("Rebuilding FTS index...")
    conn = sqlite3.connect(db_path)
    conn.execute("INSERT INTO content_fts(content_fts) VALUES('rebuild')")
    conn.commit()
    conn.close()
    log("FTS index rebuilt")


def print_stats(db_path: str):
    """Print catalog statistics."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Total items
    cursor.execute('SELECT COUNT(*), SUM(file_size) FROM content')
    total, total_size = cursor.fetchone()

    print(f"\nCatalog Statistics")
    print("=" * 40)
    print(f"Total items: {total:,}")
    print(f"Total size: {format_size(total_size or 0)}")

    # By type
    print("\nBy Content Type:")
    cursor.execute('SELECT content_type, COUNT(*), SUM(file_size) FROM content GROUP BY content_type ORDER BY COUNT(*) DESC')
    for ctype, count, size in cursor.fetchall():
        print(f"  {ctype}: {count} ({format_size(size or 0)})")

    # By category
    print("\nBy Category:")
    cursor.execute('SELECT category, COUNT(*) FROM content GROUP BY category ORDER BY COUNT(*) DESC')
    for category, count in cursor.fetchall():
        print(f"  {category}: {count}")

    # By source
    print("\nBy Source:")
    cursor.execute('SELECT source, COUNT(*) FROM content GROUP BY source ORDER BY COUNT(*) DESC')
    for source, count in cursor.fetchall():
        print(f"  {source}: {count}")

    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description='Build and manage Knowledge Beacon content catalog'
    )
    parser.add_argument(
        '--scan', '-s',
        nargs='*',
        help='Directories to scan for content'
    )
    parser.add_argument(
        '--scan-all',
        action='store_true',
        help='Scan default content directory'
    )
    parser.add_argument(
        '--update',
        action='store_true',
        help='Update existing entries when scanning'
    )
    parser.add_argument(
        '--verify',
        action='store_true',
        help='Verify catalog integrity'
    )
    parser.add_argument(
        '--remove-missing',
        action='store_true',
        help='Remove entries for missing files'
    )
    parser.add_argument(
        '--rebuild-fts',
        action='store_true',
        help='Rebuild full-text search index'
    )
    parser.add_argument(
        '--stats',
        action='store_true',
        help='Print catalog statistics'
    )
    parser.add_argument(
        '--database', '-d',
        default=DEFAULT_DB_PATH,
        help='Path to database'
    )
    parser.add_argument(
        '--schema',
        default=DEFAULT_SCHEMA_PATH,
        help='Path to schema file'
    )

    args = parser.parse_args()

    # Initialize database
    init_database(args.database, args.schema)

    # Determine what to do
    if args.scan_all:
        args.scan = [DEFAULT_CONTENT_DIR]

    if args.scan:
        for scan_dir in args.scan:
            if not os.path.isdir(scan_dir):
                log(f"Directory not found: {scan_dir}", "ERROR")
                continue

            log(f"Scanning: {scan_dir}")
            items = scan_directory(scan_dir)
            log(f"Found {len(items)} content items")

            if items:
                added, updated, skipped = add_to_catalog(args.database, items, args.update)
                log(f"Added: {added}, Updated: {updated}, Skipped: {skipped}")

    if args.verify:
        log("Verifying catalog...")
        results = verify_catalog(args.database)
        print(f"\nVerification Results:")
        print(f"  Total entries: {results['total']}")
        print(f"  Valid files: {results['valid']}")
        print(f"  Missing files: {len(results['missing'])}")

        if results['missing']:
            print("\nMissing files:")
            for item in results['missing'][:10]:
                print(f"  - {item['title']}")
            if len(results['missing']) > 10:
                print(f"  ... and {len(results['missing']) - 10} more")

    if args.remove_missing:
        remove_missing(args.database)

    if args.rebuild_fts:
        rebuild_fts(args.database)

    if args.stats:
        print_stats(args.database)


if __name__ == '__main__':
    main()
