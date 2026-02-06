-- Knowledge Beacon Database Schema
-- SQLite database for content catalog with full-text search

-- Main content table
CREATE TABLE IF NOT EXISTS content (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT,
    content_type TEXT NOT NULL,      -- book, article, video, course, tool, audio
    category TEXT NOT NULL,          -- science, math, literature, history, languages, arts, technology, health, kids
    age_level TEXT DEFAULT 'all',    -- all, kids, teens, adults
    file_path TEXT NOT NULL,
    file_size INTEGER DEFAULT 0,
    thumbnail_path TEXT,
    language TEXT DEFAULT 'en',
    source TEXT NOT NULL,            -- gutenberg, wikipedia, openstax, archive, khan, custom
    source_url TEXT,                 -- Original source URL for attribution
    license TEXT DEFAULT 'public_domain', -- public_domain, cc-by, cc-by-sa, cc-by-nc, cc0
    author TEXT,
    duration_seconds INTEGER,        -- For video/audio content
    page_count INTEGER,              -- For books/documents
    checksum TEXT,                   -- SHA256 hash for integrity verification
    is_featured BOOLEAN DEFAULT 0,
    download_count INTEGER DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Full-text search virtual table
CREATE VIRTUAL TABLE IF NOT EXISTS content_fts USING fts5(
    title,
    description,
    author,
    content='content',
    content_rowid='id',
    tokenize='porter unicode61'
);

-- Triggers to keep FTS in sync with main table
CREATE TRIGGER IF NOT EXISTS content_ai AFTER INSERT ON content BEGIN
    INSERT INTO content_fts(rowid, title, description, author)
    VALUES (new.id, new.title, new.description, new.author);
END;

CREATE TRIGGER IF NOT EXISTS content_ad AFTER DELETE ON content BEGIN
    INSERT INTO content_fts(content_fts, rowid, title, description, author)
    VALUES ('delete', old.id, old.title, old.description, old.author);
END;

CREATE TRIGGER IF NOT EXISTS content_au AFTER UPDATE ON content BEGIN
    INSERT INTO content_fts(content_fts, rowid, title, description, author)
    VALUES ('delete', old.id, old.title, old.description, old.author);
    INSERT INTO content_fts(rowid, title, description, author)
    VALUES (new.id, new.title, new.description, new.author);
END;

-- Categories table for better organization
CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    display_name TEXT NOT NULL,
    description TEXT,
    icon TEXT,                       -- Icon name or emoji
    sort_order INTEGER DEFAULT 0
);

-- Insert default categories
INSERT OR IGNORE INTO categories (name, display_name, description, icon, sort_order) VALUES
    ('science', 'Science', 'Physics, Chemistry, Biology, Earth Science', 'science', 1),
    ('math', 'Mathematics', 'Arithmetic, Algebra, Geometry, Calculus', 'calculate', 2),
    ('literature', 'Literature', 'Classic novels, Poetry, Drama, Essays', 'book', 3),
    ('history', 'History', 'World History, Civilizations, Historical Events', 'history', 4),
    ('languages', 'Languages', 'Language Learning, Dictionaries, Grammar', 'translate', 5),
    ('arts', 'Arts & Music', 'Visual Arts, Music Theory, Art History', 'palette', 6),
    ('technology', 'Technology', 'Programming, Computing, Engineering', 'computer', 7),
    ('health', 'Health & Wellness', 'Medicine, Nutrition, Mental Health', 'healing', 8),
    ('kids', 'Kids Corner', 'Age-appropriate content for children', 'child_care', 9),
    ('reference', 'Reference', 'Encyclopedias, Dictionaries, How-to Guides', 'menu_book', 10);

-- Content sources for attribution
CREATE TABLE IF NOT EXISTS sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    display_name TEXT NOT NULL,
    url TEXT,
    description TEXT,
    license_info TEXT
);

-- Insert default sources
INSERT OR IGNORE INTO sources (name, display_name, url, description, license_info) VALUES
    ('gutenberg', 'Project Gutenberg', 'https://www.gutenberg.org', 'Free ebooks of classic literature', 'Public Domain'),
    ('wikipedia', 'Wikipedia (via Kiwix)', 'https://www.wikipedia.org', 'Free encyclopedia', 'CC-BY-SA'),
    ('openstax', 'OpenStax', 'https://openstax.org', 'Free, peer-reviewed textbooks', 'CC-BY'),
    ('archive', 'Internet Archive', 'https://archive.org', 'Digital library of free content', 'Various open licenses'),
    ('khan', 'Khan Academy', 'https://www.khanacademy.org', 'Free educational videos', 'CC-BY-NC-SA'),
    ('librivox', 'LibriVox', 'https://librivox.org', 'Free public domain audiobooks', 'Public Domain'),
    ('custom', 'Custom Content', NULL, 'Locally added content', 'Various');

-- System statistics (anonymous, no user tracking)
CREATE TABLE IF NOT EXISTS system_stats (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    stat_date DATE NOT NULL UNIQUE,
    total_connections INTEGER DEFAULT 0,
    peak_connections INTEGER DEFAULT 0,
    total_downloads INTEGER DEFAULT 0,
    search_count INTEGER DEFAULT 0
);

-- Content packs for grouped downloads
CREATE TABLE IF NOT EXISTS content_packs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    display_name TEXT NOT NULL,
    description TEXT,
    file_count INTEGER DEFAULT 0,
    total_size INTEGER DEFAULT 0,
    is_installed BOOLEAN DEFAULT 0,
    installed_at DATETIME
);

-- System configuration
CREATE TABLE IF NOT EXISTS config (
    key TEXT PRIMARY KEY,
    value TEXT,
    description TEXT
);

-- Insert default configuration
INSERT OR IGNORE INTO config (key, value, description) VALUES
    ('beacon_name', 'Free Knowledge Beacon', 'Name displayed to users'),
    ('welcome_message', 'Welcome! Browse freely - no login required, no tracking, just knowledge.', 'Landing page welcome text'),
    ('admin_password_hash', '', 'Hashed admin password (set during first setup)'),
    ('max_download_size_mb', '500', 'Maximum single download size in MB'),
    ('enable_downloads', '1', 'Allow users to download content'),
    ('theme', 'light', 'UI theme (light/dark)'),
    ('language', 'en', 'Default language'),
    ('kiwix_port', '8080', 'Kiwix server port'),
    ('calibre_port', '8083', 'Calibre-Web port'),
    ('media_port', '8084', 'Media server port');

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_content_type ON content(content_type);
CREATE INDEX IF NOT EXISTS idx_content_category ON content(category);
CREATE INDEX IF NOT EXISTS idx_content_age_level ON content(age_level);
CREATE INDEX IF NOT EXISTS idx_content_language ON content(language);
CREATE INDEX IF NOT EXISTS idx_content_source ON content(source);
CREATE INDEX IF NOT EXISTS idx_content_featured ON content(is_featured);
CREATE INDEX IF NOT EXISTS idx_content_created ON content(created_at);

-- View for content with readable category names
CREATE VIEW IF NOT EXISTS content_view AS
SELECT
    c.*,
    cat.display_name as category_display,
    s.display_name as source_display,
    s.license_info as source_license
FROM content c
LEFT JOIN categories cat ON c.category = cat.name
LEFT JOIN sources s ON c.source = s.name;
