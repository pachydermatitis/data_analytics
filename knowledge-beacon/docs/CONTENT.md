# Knowledge Beacon Content Guide

This guide covers managing content on your Knowledge Beacon.

## Content Philosophy

All content on Knowledge Beacon must be:

- **Free to distribute** - Public domain or openly licensed
- **Educational** - Serves learning and knowledge sharing
- **Legal** - Properly licensed and attributed

Acceptable licenses:
- Public Domain
- CC0 (Public Domain Dedication)
- CC-BY (Attribution)
- CC-BY-SA (Attribution-ShareAlike)
- CC-BY-NC (Attribution-NonCommercial) - *use with care*

## Content Sources

### Wikipedia (via Kiwix)

Wikipedia ZIM files are the most efficient way to serve encyclopedia content offline.

```bash
cd /opt/knowledge-beacon/content-sync

# List available ZIM files
python download_wikipedia.py --list

# Download options:
# Mini (~2GB) - Most popular articles
python download_wikipedia.py --type wikipedia_mini

# No pictures (~15GB) - Full text, no images
python download_wikipedia.py --type wikipedia_nopic

# Full (~90GB) - Complete with images
python download_wikipedia.py --type wikipedia

# Other languages
python download_wikipedia.py --language es --type wikipedia_mini
python download_wikipedia.py --language fr --type wikipedia_mini
```

ZIM files are stored in `/media/usb/content/zim/`

### Project Gutenberg (Ebooks)

Over 70,000 public domain ebooks.

```bash
# Popular classics (curated list)
python download_gutenberg.py --popular

# By count
python download_gutenberg.py --count 500

# By subject
python download_gutenberg.py --subjects "Philosophy" --count 100
python download_gutenberg.py --subjects "Science Fiction" "Adventure" --count 200

# Specific books by ID
python download_gutenberg.py --ids 1342 84 11 2701

# Different formats
python download_gutenberg.py --format txt --count 100
python download_gutenberg.py --format html --count 100

# List available subjects
python download_gutenberg.py --list-subjects
```

Books are stored in `/media/usb/content/books/`

### OpenStax (Textbooks)

Free, peer-reviewed college textbooks.

```bash
# List available textbooks
python download_openstax.py --list

# By subject
python download_openstax.py --subjects math
python download_openstax.py --subjects science
python download_openstax.py --subjects history social_sciences

# All textbooks (~5GB)
python download_openstax.py --all
```

Textbooks are stored in `/media/usb/content/textbooks/`

## Building the Catalog

After downloading content, update the catalog:

```bash
python build_catalog.py --scan-all
```

### Catalog Commands

```bash
# Scan specific directory
python build_catalog.py --scan /media/usb/content/books

# Update existing entries (re-scan)
python build_catalog.py --scan-all --update

# Verify catalog integrity
python build_catalog.py --verify

# Remove entries for deleted files
python build_catalog.py --remove-missing

# Rebuild search index
python build_catalog.py --rebuild-fts

# View statistics
python build_catalog.py --stats
```

## Adding Custom Content

### Manual File Addition

1. Copy files to appropriate directory:
   ```bash
   # Books
   cp mybook.epub /media/usb/content/books/

   # Videos
   cp myvideo.mp4 /media/usb/content/media/

   # PDFs
   cp document.pdf /media/usb/content/documents/
   ```

2. Set permissions:
   ```bash
   sudo chown www-data:www-data /media/usb/content/books/mybook.epub
   ```

3. Rebuild catalog:
   ```bash
   python build_catalog.py --scan-all
   ```

### Database Direct Entry

For more control, add entries directly:

```bash
sqlite3 /opt/knowledge-beacon/database/knowledge.db
```

```sql
INSERT INTO content (title, description, content_type, category, age_level,
                     file_path, file_size, language, source, license, author)
VALUES (
    'My Custom Book',
    'A description of the book',
    'book',
    'literature',
    'all',
    '/media/usb/content/books/mybook.epub',
    1234567,
    'en',
    'custom',
    'cc-by',
    'Author Name'
);
```

## Content Categories

| Category | Description |
|----------|-------------|
| science | Physics, Chemistry, Biology, Earth Science |
| math | Arithmetic, Algebra, Calculus, Statistics |
| literature | Novels, Poetry, Drama, Essays |
| history | World History, Civilizations, Historical Events |
| languages | Language Learning, Dictionaries, Grammar |
| arts | Visual Arts, Music, Art History |
| technology | Programming, Computing, Engineering |
| health | Medicine, Nutrition, Mental Health |
| kids | Age-appropriate content for children |
| reference | Encyclopedias, Dictionaries, How-to Guides |

## Content Types

| Type | Extensions | Description |
|------|------------|-------------|
| book | .epub, .pdf, .mobi | Ebooks and documents |
| article | .html, .zim | Web articles, Wikipedia |
| video | .mp4, .webm | Educational videos |
| audio | .mp3, .ogg | Audiobooks, podcasts |
| course | .pdf (OpenStax) | Structured textbooks |
| tool | various | Interactive tools |

## Storage Planning

### Recommended Content Sets

**Minimal (~5GB)**
- Wikipedia Mini (English)
- 100 Gutenberg classics
- 5 OpenStax textbooks

**Standard (~50GB)**
- Wikipedia without images
- 500 Gutenberg books
- All OpenStax textbooks
- Select public domain videos

**Comprehensive (~250GB)**
- Full Wikipedia with images
- 2000+ Gutenberg books
- All OpenStax textbooks
- Educational video collection
- Multiple language Wikipedias

### Storage Requirements

| Content | Size |
|---------|------|
| Wikipedia Mini (en) | 2GB |
| Wikipedia No-Pics (en) | 15GB |
| Wikipedia Full (en) | 90GB |
| 1000 Gutenberg books | ~2GB |
| All OpenStax textbooks | ~5GB |
| Each additional language Wikipedia | 2-50GB |

## Content Licensing

### License Verification

Before adding content, verify:

1. **Source**: Is it from a reputable free content source?
2. **License**: Is it Public Domain, CC0, CC-BY, or CC-BY-SA?
3. **Attribution**: Do you have author/source info?

### Sources to Trust

- Project Gutenberg (public domain)
- Wikimedia Foundation (CC-BY-SA)
- OpenStax (CC-BY)
- Internet Archive (various open licenses)
- LibriVox (public domain audiobooks)
- Standard Ebooks (public domain)

### Sources to Avoid

- Copyrighted materials
- Pirated content
- Content with unclear licensing
- Non-educational content

## Maintenance

### Regular Tasks

```bash
# Weekly: Verify catalog
python build_catalog.py --verify

# Monthly: Check for updates
# (Wikipedia releases monthly)
python download_wikipedia.py --type wikipedia_mini

# As needed: Clean up
python build_catalog.py --remove-missing
```

### Checking Disk Space

```bash
# Overall disk usage
df -h /media/usb

# Content breakdown
du -sh /media/usb/content/*

# Largest files
find /media/usb/content -type f -exec du -h {} + | sort -rh | head -20
```

## Troubleshooting

### Content Not Appearing

1. Check file permissions:
   ```bash
   ls -la /media/usb/content/books/
   ```

2. Verify file is in catalog:
   ```bash
   sqlite3 /opt/knowledge-beacon/database/knowledge.db \
     "SELECT title, file_path FROM content WHERE file_path LIKE '%mybook%'"
   ```

3. Rebuild catalog:
   ```bash
   python build_catalog.py --scan-all --rebuild-fts
   ```

### Search Not Working

```bash
# Rebuild FTS index
python build_catalog.py --rebuild-fts
```

### Kiwix Not Serving Wikipedia

```bash
# Check for ZIM files
ls -la /media/usb/content/zim/

# Restart Kiwix
sudo systemctl restart knowledge-beacon-kiwix

# Check logs
sudo journalctl -u knowledge-beacon-kiwix -n 50
```

---

Questions? Open an issue on GitHub.
