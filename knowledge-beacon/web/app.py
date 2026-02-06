#!/usr/bin/env python3
"""
Knowledge Beacon - Main Flask Application
A self-contained, offline-first educational content server.

This application provides:
- Captive portal detection and redirect
- Content catalog browsing and search
- Admin dashboard for system management
- Integration with Kiwix, Calibre-Web, and media servers
"""

import os
import sqlite3
import hashlib
import random
import secrets
from datetime import datetime, date
from functools import wraps
from pathlib import Path

from flask import (
    Flask, render_template, request, jsonify, redirect,
    url_for, send_from_directory, Response, session, g
)

# Configuration
BASE_DIR = Path(__file__).parent.parent
DATABASE_PATH = os.environ.get('KB_DATABASE', BASE_DIR / 'database' / 'knowledge.db')
CONTENT_DIR = os.environ.get('KB_CONTENT_DIR', '/media/usb/content')
SCHEMA_PATH = BASE_DIR / 'database' / 'schema.sql'
STATIC_DIR = BASE_DIR / 'web' / 'static'
TEMPLATE_DIR = BASE_DIR / 'web' / 'templates'

# Network configuration
BEACON_IP = os.environ.get('KB_IP', '10.0.0.1')
BEACON_PORT = int(os.environ.get('KB_PORT', 80))

# External service ports
KIWIX_PORT = int(os.environ.get('KB_KIWIX_PORT', 8080))
CALIBRE_PORT = int(os.environ.get('KB_CALIBRE_PORT', 8083))
MEDIA_PORT = int(os.environ.get('KB_MEDIA_PORT', 8084))

app = Flask(__name__,
            static_folder=str(STATIC_DIR),
            template_folder=str(TEMPLATE_DIR))

app.secret_key = os.environ.get('KB_SECRET_KEY', secrets.token_hex(32))

# ============================================================================
# Database Helpers
# ============================================================================

def get_db():
    """Get database connection for current request."""
    if 'db' not in g:
        g.db = sqlite3.connect(str(DATABASE_PATH))
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(error):
    """Close database connection at end of request."""
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db():
    """Initialize the database from schema."""
    db_path = Path(DATABASE_PATH)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    with open(SCHEMA_PATH, 'r') as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()
    print(f"Database initialized at {db_path}")

def query_db(query, args=(), one=False):
    """Execute a query and return results."""
    cur = get_db().execute(query, args)
    rv = cur.fetchall()
    cur.close()
    return (rv[0] if rv else None) if one else rv

def execute_db(query, args=()):
    """Execute a query that modifies data."""
    db = get_db()
    cur = db.execute(query, args)
    db.commit()
    return cur.lastrowid

# ============================================================================
# Captive Portal Detection
# ============================================================================

# Common captive portal detection URLs
CAPTIVE_PORTAL_URLS = [
    '/generate_204',           # Android
    '/gen_204',                # Android
    '/hotspot-detect.html',    # Apple iOS
    '/library/test/success.html',  # Apple macOS
    '/ncsi.txt',               # Windows
    '/connecttest.txt',        # Windows 10+
    '/success.txt',            # Various
    '/canonical.html',         # Firefox
]

@app.before_request
def handle_captive_portal():
    """
    Detect captive portal requests and redirect to landing page.
    This makes the "Sign in to network" popup appear on devices.
    """
    # Check if this is a captive portal detection request
    path = request.path.lower()
    host = request.host.split(':')[0] if request.host else ''

    # List of captive portal detection hosts
    captive_hosts = [
        'captive.apple.com',
        'connectivitycheck.gstatic.com',
        'connectivitycheck.android.com',
        'www.msftconnecttest.com',
        'clients3.google.com',
        'detectportal.firefox.com',
    ]

    # If accessing a captive portal detection URL or host, redirect
    if path in CAPTIVE_PORTAL_URLS or host in captive_hosts:
        # Return special captive portal response
        return redirect(f'http://{BEACON_IP}/', code=302)

    # Redirect any non-local requests to landing page
    if host and host != BEACON_IP and host != 'localhost':
        if not request.path.startswith('/static'):
            return redirect(f'http://{BEACON_IP}/', code=302)

# Apple captive portal needs this specific response
@app.route('/hotspot-detect.html')
def hotspot_detect():
    """Apple captive portal detection."""
    return redirect(f'http://{BEACON_IP}/', code=302)

# ============================================================================
# Main Routes
# ============================================================================

@app.route('/')
def index():
    """Landing page - the main entry point."""
    # Get featured content
    featured = query_db('''
        SELECT * FROM content
        WHERE is_featured = 1
        ORDER BY RANDOM()
        LIMIT 6
    ''')

    # Get categories with counts
    categories = query_db('''
        SELECT cat.*, COUNT(c.id) as count
        FROM categories cat
        LEFT JOIN content c ON c.category = cat.name
        GROUP BY cat.id
        ORDER BY cat.sort_order
    ''')

    # Get content statistics
    stats = query_db('''
        SELECT
            COUNT(*) as total_items,
            SUM(file_size) as total_size,
            COUNT(DISTINCT category) as category_count
        FROM content
    ''', one=True)

    # Get random "Surprise Me" content
    surprise = query_db('''
        SELECT id, title, content_type, category
        FROM content
        ORDER BY RANDOM()
        LIMIT 1
    ''', one=True)

    return render_template('index.html',
        featured=featured,
        categories=categories,
        stats=stats,
        surprise=surprise,
        beacon_name=get_config('beacon_name'),
        welcome_message=get_config('welcome_message')
    )

@app.route('/browse')
def browse():
    """Browse content with filters."""
    # Get filter parameters
    content_type = request.args.get('type', '')
    category = request.args.get('category', '')
    age_level = request.args.get('age', '')
    language = request.args.get('lang', 'en')
    sort_by = request.args.get('sort', 'title')
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 24))

    # Build query
    query = 'SELECT * FROM content_view WHERE 1=1'
    params = []

    if content_type:
        query += ' AND content_type = ?'
        params.append(content_type)

    if category:
        query += ' AND category = ?'
        params.append(category)

    if age_level:
        query += ' AND (age_level = ? OR age_level = "all")'
        params.append(age_level)

    if language:
        query += ' AND language = ?'
        params.append(language)

    # Sorting
    sort_options = {
        'title': 'title ASC',
        'newest': 'created_at DESC',
        'popular': 'download_count DESC',
        'size': 'file_size DESC',
        'random': 'RANDOM()'
    }
    query += f' ORDER BY {sort_options.get(sort_by, "title ASC")}'

    # Pagination
    offset = (page - 1) * per_page
    query += f' LIMIT {per_page} OFFSET {offset}'

    content = query_db(query, params)

    # Get total count for pagination
    count_query = 'SELECT COUNT(*) as count FROM content WHERE 1=1'
    count_params = []
    if content_type:
        count_query += ' AND content_type = ?'
        count_params.append(content_type)
    if category:
        count_query += ' AND category = ?'
        count_params.append(category)
    if age_level:
        count_query += ' AND (age_level = ? OR age_level = "all")'
        count_params.append(age_level)
    if language:
        count_query += ' AND language = ?'
        count_params.append(language)

    total = query_db(count_query, count_params, one=True)['count']
    total_pages = (total + per_page - 1) // per_page

    # Get filter options
    categories = query_db('SELECT * FROM categories ORDER BY sort_order')
    content_types = query_db('SELECT DISTINCT content_type FROM content ORDER BY content_type')

    return render_template('browse.html',
        content=content,
        categories=categories,
        content_types=content_types,
        filters={
            'type': content_type,
            'category': category,
            'age': age_level,
            'lang': language,
            'sort': sort_by
        },
        pagination={
            'page': page,
            'per_page': per_page,
            'total': total,
            'total_pages': total_pages
        }
    )

@app.route('/search')
def search():
    """Full-text search across content."""
    query_text = request.args.get('q', '').strip()
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 20))

    results = []
    total = 0

    if query_text:
        # Use FTS5 for fast full-text search
        offset = (page - 1) * per_page

        results = query_db('''
            SELECT c.*,
                   highlight(content_fts, 0, '<mark>', '</mark>') as title_highlight,
                   snippet(content_fts, 1, '<mark>', '</mark>', '...', 30) as desc_snippet,
                   bm25(content_fts) as rank
            FROM content_fts
            JOIN content c ON c.id = content_fts.rowid
            WHERE content_fts MATCH ?
            ORDER BY rank
            LIMIT ? OFFSET ?
        ''', (query_text, per_page, offset))

        # Get total count
        count_result = query_db('''
            SELECT COUNT(*) as count
            FROM content_fts
            WHERE content_fts MATCH ?
        ''', (query_text,), one=True)
        total = count_result['count'] if count_result else 0

        # Increment search count (anonymous)
        update_stats('search')

    total_pages = (total + per_page - 1) // per_page if total > 0 else 1

    return render_template('search.html',
        query=query_text,
        results=results,
        total=total,
        pagination={
            'page': page,
            'per_page': per_page,
            'total': total,
            'total_pages': total_pages
        }
    )

@app.route('/content/<int:content_id>')
def content_detail(content_id):
    """View details of a specific content item."""
    item = query_db('SELECT * FROM content_view WHERE id = ?', (content_id,), one=True)
    if not item:
        return render_template('404.html'), 404

    # Get related content
    related = query_db('''
        SELECT * FROM content
        WHERE category = ? AND id != ?
        ORDER BY RANDOM()
        LIMIT 4
    ''', (item['category'], content_id))

    return render_template('content.html', item=item, related=related)

@app.route('/download/<int:content_id>')
def download_content(content_id):
    """Download a content file."""
    if get_config('enable_downloads') != '1':
        return jsonify({'error': 'Downloads disabled'}), 403

    item = query_db('SELECT * FROM content WHERE id = ?', (content_id,), one=True)
    if not item:
        return jsonify({'error': 'Content not found'}), 404

    # Check file exists
    file_path = Path(CONTENT_DIR) / item['file_path']
    if not file_path.exists():
        return jsonify({'error': 'File not found'}), 404

    # Increment download count (anonymous aggregate only)
    execute_db('UPDATE content SET download_count = download_count + 1 WHERE id = ?', (content_id,))
    update_stats('download')

    # Serve file
    return send_from_directory(
        str(file_path.parent),
        file_path.name,
        as_attachment=True
    )

@app.route('/surprise')
def surprise_me():
    """Redirect to a random content item."""
    item = query_db('SELECT id FROM content ORDER BY RANDOM() LIMIT 1', one=True)
    if item:
        return redirect(url_for('content_detail', content_id=item['id']))
    return redirect(url_for('index'))

# ============================================================================
# API Endpoints
# ============================================================================

@app.route('/api/search')
def api_search():
    """JSON API for search (for AJAX requests)."""
    query_text = request.args.get('q', '').strip()
    limit = min(int(request.args.get('limit', 10)), 50)

    if not query_text:
        return jsonify({'results': [], 'total': 0})

    results = query_db('''
        SELECT c.id, c.title, c.description, c.content_type, c.category,
               c.thumbnail_path, c.file_size
        FROM content_fts
        JOIN content c ON c.id = content_fts.rowid
        WHERE content_fts MATCH ?
        ORDER BY bm25(content_fts)
        LIMIT ?
    ''', (query_text, limit))

    return jsonify({
        'results': [dict(r) for r in results],
        'total': len(results)
    })

@app.route('/api/content')
def api_content():
    """JSON API for content listing."""
    content_type = request.args.get('type', '')
    category = request.args.get('category', '')
    limit = min(int(request.args.get('limit', 20)), 100)
    offset = int(request.args.get('offset', 0))

    query = 'SELECT * FROM content WHERE 1=1'
    params = []

    if content_type:
        query += ' AND content_type = ?'
        params.append(content_type)

    if category:
        query += ' AND category = ?'
        params.append(category)

    query += ' ORDER BY title LIMIT ? OFFSET ?'
    params.extend([limit, offset])

    results = query_db(query, params)

    return jsonify({
        'results': [dict(r) for r in results],
        'limit': limit,
        'offset': offset
    })

@app.route('/api/categories')
def api_categories():
    """Get all categories with counts."""
    categories = query_db('''
        SELECT cat.*, COUNT(c.id) as count
        FROM categories cat
        LEFT JOIN content c ON c.category = cat.name
        GROUP BY cat.id
        ORDER BY cat.sort_order
    ''')
    return jsonify([dict(c) for c in categories])

@app.route('/api/stats')
def api_stats():
    """Get public content statistics (no user data)."""
    stats = query_db('''
        SELECT
            COUNT(*) as total_items,
            SUM(file_size) as total_size,
            COUNT(DISTINCT category) as categories,
            COUNT(DISTINCT source) as sources,
            SUM(download_count) as total_downloads
        FROM content
    ''', one=True)

    type_counts = query_db('''
        SELECT content_type, COUNT(*) as count
        FROM content
        GROUP BY content_type
    ''')

    return jsonify({
        'total_items': stats['total_items'] or 0,
        'total_size_bytes': stats['total_size'] or 0,
        'total_size_human': format_size(stats['total_size'] or 0),
        'categories': stats['categories'] or 0,
        'sources': stats['sources'] or 0,
        'total_downloads': stats['total_downloads'] or 0,
        'by_type': {r['content_type']: r['count'] for r in type_counts}
    })

# ============================================================================
# Admin Routes
# ============================================================================

def admin_required(f):
    """Decorator to require admin authentication."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_authenticated'):
            if request.path.startswith('/api/admin'):
                return jsonify({'error': 'Authentication required'}), 401
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    """Admin login page."""
    if request.method == 'POST':
        password = request.form.get('password', '')
        stored_hash = get_config('admin_password_hash')

        if stored_hash and verify_password(password, stored_hash):
            session['admin_authenticated'] = True
            return redirect(url_for('admin_dashboard'))

        return render_template('admin_login.html', error='Invalid password')

    return render_template('admin_login.html')

@app.route('/admin/logout')
def admin_logout():
    """Admin logout."""
    session.pop('admin_authenticated', None)
    return redirect(url_for('index'))

@app.route('/admin')
@admin_required
def admin_dashboard():
    """Admin dashboard."""
    # System stats
    content_stats = query_db('''
        SELECT
            COUNT(*) as total_items,
            SUM(file_size) as total_size
        FROM content
    ''', one=True)

    # Storage info
    try:
        import shutil
        storage = shutil.disk_usage(CONTENT_DIR)
        storage_info = {
            'total': storage.total,
            'used': storage.used,
            'free': storage.free,
            'percent_used': (storage.used / storage.total) * 100
        }
    except Exception:
        storage_info = None

    # Recent stats
    recent_stats = query_db('''
        SELECT * FROM system_stats
        ORDER BY stat_date DESC
        LIMIT 7
    ''')

    # Content by type
    by_type = query_db('''
        SELECT content_type, COUNT(*) as count, SUM(file_size) as size
        FROM content
        GROUP BY content_type
    ''')

    # Active connections (from system, not tracked)
    try:
        import subprocess
        result = subprocess.run(
            ['arp', '-a'],
            capture_output=True,
            text=True,
            timeout=5
        )
        connections = len([l for l in result.stdout.split('\n') if '10.0.0.' in l])
    except Exception:
        connections = 0

    return render_template('admin.html',
        content_stats=content_stats,
        storage_info=storage_info,
        recent_stats=recent_stats,
        by_type=by_type,
        connections=connections,
        config=get_all_config()
    )

@app.route('/api/admin/config', methods=['GET', 'POST'])
@admin_required
def api_admin_config():
    """Get or update configuration."""
    if request.method == 'POST':
        data = request.get_json()
        for key, value in data.items():
            if key != 'admin_password_hash':  # Don't allow direct hash modification
                execute_db(
                    'INSERT OR REPLACE INTO config (key, value) VALUES (?, ?)',
                    (key, value)
                )
        return jsonify({'status': 'ok'})

    return jsonify(get_all_config())

@app.route('/api/admin/password', methods=['POST'])
@admin_required
def api_admin_password():
    """Change admin password."""
    data = request.get_json()
    new_password = data.get('password', '')

    if len(new_password) < 8:
        return jsonify({'error': 'Password must be at least 8 characters'}), 400

    hashed = hash_password(new_password)
    execute_db(
        'INSERT OR REPLACE INTO config (key, value) VALUES (?, ?)',
        ('admin_password_hash', hashed)
    )

    return jsonify({'status': 'ok'})

@app.route('/api/admin/rebuild-fts', methods=['POST'])
@admin_required
def api_rebuild_fts():
    """Rebuild full-text search index."""
    db = get_db()
    db.execute("INSERT INTO content_fts(content_fts) VALUES('rebuild')")
    db.commit()
    return jsonify({'status': 'ok'})

# ============================================================================
# Integration Routes (Proxy to Kiwix, Calibre-Web, Media Server)
# ============================================================================

@app.route('/wikipedia')
@app.route('/wikipedia/<path:path>')
def wikipedia_proxy(path=''):
    """Redirect to Kiwix for Wikipedia content."""
    return redirect(f'http://{BEACON_IP}:{KIWIX_PORT}/{path}')

@app.route('/books')
@app.route('/books/<path:path>')
def books_proxy(path=''):
    """Redirect to Calibre-Web for ebooks."""
    return redirect(f'http://{BEACON_IP}:{CALIBRE_PORT}/{path}')

@app.route('/media')
@app.route('/media/<path:path>')
def media_proxy(path=''):
    """Redirect to media server."""
    return redirect(f'http://{BEACON_IP}:{MEDIA_PORT}/{path}')

# ============================================================================
# Helper Functions
# ============================================================================

def get_config(key, default=None):
    """Get a configuration value."""
    result = query_db('SELECT value FROM config WHERE key = ?', (key,), one=True)
    return result['value'] if result else default

def get_all_config():
    """Get all configuration values."""
    results = query_db('SELECT key, value FROM config')
    return {r['key']: r['value'] for r in results}

def hash_password(password):
    """Hash a password for storage."""
    salt = secrets.token_hex(16)
    hash_obj = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
    return f"{salt}${hash_obj.hex()}"

def verify_password(password, stored_hash):
    """Verify a password against stored hash."""
    if not stored_hash or '$' not in stored_hash:
        return False
    salt, hash_hex = stored_hash.split('$', 1)
    hash_obj = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
    return hash_obj.hex() == hash_hex

def format_size(size_bytes):
    """Format bytes as human-readable size."""
    if size_bytes == 0:
        return "0 B"
    units = ['B', 'KB', 'MB', 'GB', 'TB']
    i = 0
    while size_bytes >= 1024 and i < len(units) - 1:
        size_bytes /= 1024
        i += 1
    return f"{size_bytes:.1f} {units[i]}"

def update_stats(stat_type):
    """Update anonymous aggregate statistics."""
    today = date.today().isoformat()

    # Ensure today's record exists
    execute_db('''
        INSERT OR IGNORE INTO system_stats (stat_date) VALUES (?)
    ''', (today,))

    if stat_type == 'download':
        execute_db('''
            UPDATE system_stats
            SET total_downloads = total_downloads + 1
            WHERE stat_date = ?
        ''', (today,))
    elif stat_type == 'search':
        execute_db('''
            UPDATE system_stats
            SET search_count = search_count + 1
            WHERE stat_date = ?
        ''', (today,))

# ============================================================================
# Error Handlers
# ============================================================================

@app.errorhandler(404)
def not_found(e):
    """Handle 404 errors."""
    if request.path.startswith('/api/'):
        return jsonify({'error': 'Not found'}), 404
    return render_template('404.html'), 404

@app.errorhandler(500)
def server_error(e):
    """Handle 500 errors."""
    if request.path.startswith('/api/'):
        return jsonify({'error': 'Internal server error'}), 500
    return render_template('500.html'), 500

# ============================================================================
# Template Filters
# ============================================================================

@app.template_filter('filesize')
def filesize_filter(size):
    """Template filter to format file sizes."""
    return format_size(size) if size else '0 B'

@app.template_filter('duration')
def duration_filter(seconds):
    """Template filter to format duration."""
    if not seconds:
        return ''
    hours, remainder = divmod(seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f'{int(hours)}:{int(minutes):02d}:{int(secs):02d}'
    return f'{int(minutes)}:{int(secs):02d}'

# ============================================================================
# CLI Commands
# ============================================================================

@app.cli.command('init-db')
def init_db_command():
    """Initialize the database."""
    init_db()
    print('Database initialized.')

@app.cli.command('set-admin-password')
def set_admin_password_command():
    """Set the admin password."""
    import getpass
    password = getpass.getpass('Enter new admin password: ')
    confirm = getpass.getpass('Confirm password: ')

    if password != confirm:
        print('Passwords do not match.')
        return

    if len(password) < 8:
        print('Password must be at least 8 characters.')
        return

    # Initialize DB connection for CLI
    conn = sqlite3.connect(str(DATABASE_PATH))
    hashed = hash_password(password)
    conn.execute(
        'INSERT OR REPLACE INTO config (key, value) VALUES (?, ?)',
        ('admin_password_hash', hashed)
    )
    conn.commit()
    conn.close()
    print('Admin password set successfully.')

# ============================================================================
# Main Entry Point
# ============================================================================

if __name__ == '__main__':
    # Ensure database exists
    if not Path(DATABASE_PATH).exists():
        init_db()

    # Run development server
    app.run(
        host='0.0.0.0',
        port=BEACON_PORT,
        debug=os.environ.get('KB_DEBUG', '0') == '1'
    )
