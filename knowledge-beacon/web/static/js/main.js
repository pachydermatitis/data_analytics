/**
 * Knowledge Beacon - Main JavaScript
 * Vanilla JS, no dependencies, works offline
 */

(function() {
    'use strict';

    // ========================================================================
    // Navigation Toggle (Mobile)
    // ========================================================================

    function initNavigation() {
        const navToggle = document.querySelector('.nav-toggle');
        const navMenu = document.querySelector('.nav-menu');

        if (navToggle && navMenu) {
            navToggle.addEventListener('click', function() {
                const expanded = this.getAttribute('aria-expanded') === 'true';
                this.setAttribute('aria-expanded', !expanded);
                navMenu.classList.toggle('open');
            });

            // Close menu when clicking outside
            document.addEventListener('click', function(e) {
                if (!navToggle.contains(e.target) && !navMenu.contains(e.target)) {
                    navToggle.setAttribute('aria-expanded', 'false');
                    navMenu.classList.remove('open');
                }
            });

            // Close menu on escape key
            document.addEventListener('keydown', function(e) {
                if (e.key === 'Escape') {
                    navToggle.setAttribute('aria-expanded', 'false');
                    navMenu.classList.remove('open');
                }
            });
        }
    }

    // ========================================================================
    // Live Search (Optional Enhancement)
    // ========================================================================

    function initLiveSearch() {
        const searchInput = document.getElementById('search-input');
        const heroSearchInput = document.getElementById('hero-search-input');

        // Debounce function
        function debounce(func, wait) {
            let timeout;
            return function executedFunction(...args) {
                const later = function() {
                    clearTimeout(timeout);
                    func(...args);
                };
                clearTimeout(timeout);
                timeout = setTimeout(later, wait);
            };
        }

        // Create search suggestions dropdown
        function createSuggestionsDropdown(input) {
            if (!input) return;

            const container = input.parentElement;
            container.style.position = 'relative';

            const dropdown = document.createElement('div');
            dropdown.className = 'search-suggestions-dropdown';
            dropdown.setAttribute('role', 'listbox');
            dropdown.setAttribute('aria-label', 'Search suggestions');
            dropdown.hidden = true;
            container.appendChild(dropdown);

            const debouncedSearch = debounce(async function(query) {
                if (query.length < 2) {
                    dropdown.hidden = true;
                    return;
                }

                try {
                    const response = await fetch(`/api/search?q=${encodeURIComponent(query)}&limit=5`);
                    const data = await response.json();

                    if (data.results && data.results.length > 0) {
                        dropdown.innerHTML = data.results.map(item => `
                            <a href="/content/${item.id}" class="suggestion-item" role="option">
                                <span class="suggestion-type">${item.content_type}</span>
                                <span class="suggestion-title">${escapeHtml(item.title)}</span>
                            </a>
                        `).join('');
                        dropdown.hidden = false;
                    } else {
                        dropdown.hidden = true;
                    }
                } catch (error) {
                    console.error('Search error:', error);
                    dropdown.hidden = true;
                }
            }, 300);

            input.addEventListener('input', function() {
                debouncedSearch(this.value.trim());
            });

            input.addEventListener('focus', function() {
                if (this.value.trim().length >= 2) {
                    debouncedSearch(this.value.trim());
                }
            });

            // Hide dropdown when clicking outside
            document.addEventListener('click', function(e) {
                if (!container.contains(e.target)) {
                    dropdown.hidden = true;
                }
            });

            // Keyboard navigation
            input.addEventListener('keydown', function(e) {
                const items = dropdown.querySelectorAll('.suggestion-item');
                const activeItem = dropdown.querySelector('.suggestion-item.active');

                if (e.key === 'ArrowDown') {
                    e.preventDefault();
                    if (!activeItem) {
                        items[0]?.classList.add('active');
                    } else {
                        const nextIndex = Array.from(items).indexOf(activeItem) + 1;
                        activeItem.classList.remove('active');
                        (items[nextIndex] || items[0])?.classList.add('active');
                    }
                } else if (e.key === 'ArrowUp') {
                    e.preventDefault();
                    if (!activeItem) {
                        items[items.length - 1]?.classList.add('active');
                    } else {
                        const prevIndex = Array.from(items).indexOf(activeItem) - 1;
                        activeItem.classList.remove('active');
                        (items[prevIndex] || items[items.length - 1])?.classList.add('active');
                    }
                } else if (e.key === 'Enter' && activeItem) {
                    e.preventDefault();
                    activeItem.click();
                } else if (e.key === 'Escape') {
                    dropdown.hidden = true;
                }
            });
        }

        createSuggestionsDropdown(searchInput);
        createSuggestionsDropdown(heroSearchInput);
    }

    // ========================================================================
    // Utility Functions
    // ========================================================================

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    function formatFileSize(bytes) {
        if (bytes === 0) return '0 B';
        const units = ['B', 'KB', 'MB', 'GB', 'TB'];
        let i = 0;
        while (bytes >= 1024 && i < units.length - 1) {
            bytes /= 1024;
            i++;
        }
        return `${bytes.toFixed(1)} ${units[i]}`;
    }

    // ========================================================================
    // Image Lazy Loading (Native with fallback)
    // ========================================================================

    function initLazyImages() {
        // Native lazy loading is already in HTML
        // This provides a fallback for older browsers
        if ('loading' in HTMLImageElement.prototype) {
            return; // Native support, nothing to do
        }

        // Fallback using Intersection Observer
        const images = document.querySelectorAll('img[loading="lazy"]');

        if ('IntersectionObserver' in window) {
            const imageObserver = new IntersectionObserver(function(entries) {
                entries.forEach(function(entry) {
                    if (entry.isIntersecting) {
                        const img = entry.target;
                        img.src = img.dataset.src || img.src;
                        imageObserver.unobserve(img);
                    }
                });
            });

            images.forEach(function(img) {
                imageObserver.observe(img);
            });
        } else {
            // Final fallback - just load all images
            images.forEach(function(img) {
                img.src = img.dataset.src || img.src;
            });
        }
    }

    // ========================================================================
    // Smooth Scroll for Anchor Links
    // ========================================================================

    function initSmoothScroll() {
        document.querySelectorAll('a[href^="#"]').forEach(function(anchor) {
            anchor.addEventListener('click', function(e) {
                const targetId = this.getAttribute('href').slice(1);
                const target = document.getElementById(targetId);

                if (target) {
                    e.preventDefault();
                    target.scrollIntoView({
                        behavior: 'smooth',
                        block: 'start'
                    });

                    // Update URL without triggering navigation
                    history.pushState(null, null, `#${targetId}`);

                    // Focus the target for accessibility
                    target.setAttribute('tabindex', '-1');
                    target.focus();
                }
            });
        });
    }

    // ========================================================================
    // Form Enhancements
    // ========================================================================

    function initFormEnhancements() {
        // Auto-submit filter forms on change
        const filterSelects = document.querySelectorAll('.filters-form select');
        filterSelects.forEach(function(select) {
            select.addEventListener('change', function() {
                // Optional: auto-submit on change
                // this.form.submit();
            });
        });

        // Clear search on escape in search inputs
        document.querySelectorAll('input[type="search"]').forEach(function(input) {
            input.addEventListener('keydown', function(e) {
                if (e.key === 'Escape' && this.value) {
                    e.preventDefault();
                    this.value = '';
                    this.dispatchEvent(new Event('input'));
                }
            });
        });
    }

    // ========================================================================
    // Download Tracking (Anonymous)
    // ========================================================================

    function initDownloadTracking() {
        // Track download button clicks for UI feedback only
        document.querySelectorAll('a[href*="/download/"]').forEach(function(link) {
            link.addEventListener('click', function() {
                // Show downloading feedback
                const originalText = this.innerHTML;
                this.innerHTML = '<span>Downloading...</span>';
                this.style.pointerEvents = 'none';

                // Reset after a moment
                setTimeout(() => {
                    this.innerHTML = originalText;
                    this.style.pointerEvents = '';
                }, 3000);
            });
        });
    }

    // ========================================================================
    // Accessibility Enhancements
    // ========================================================================

    function initAccessibility() {
        // Add visual focus indicator class for better styling
        document.body.addEventListener('mousedown', function() {
            document.body.classList.add('using-mouse');
        });

        document.body.addEventListener('keydown', function(e) {
            if (e.key === 'Tab') {
                document.body.classList.remove('using-mouse');
            }
        });

        // Announce dynamic content changes to screen readers
        window.announceToScreenReader = function(message) {
            const announcement = document.createElement('div');
            announcement.setAttribute('role', 'status');
            announcement.setAttribute('aria-live', 'polite');
            announcement.className = 'visually-hidden';
            announcement.textContent = message;
            document.body.appendChild(announcement);

            setTimeout(function() {
                announcement.remove();
            }, 1000);
        };
    }

    // ========================================================================
    // Service Worker Registration (for caching)
    // ========================================================================

    function initServiceWorker() {
        // Service worker would be used for offline caching
        // Disabled by default since the beacon is always local
        /*
        if ('serviceWorker' in navigator) {
            navigator.serviceWorker.register('/sw.js')
                .then(function(registration) {
                    console.log('SW registered:', registration);
                })
                .catch(function(error) {
                    console.log('SW registration failed:', error);
                });
        }
        */
    }

    // ========================================================================
    // Surprise Me Feature
    // ========================================================================

    function initSurpriseMe() {
        const surpriseLinks = document.querySelectorAll('a[href="/surprise"]');
        surpriseLinks.forEach(function(link) {
            link.addEventListener('click', function() {
                // Add some visual feedback
                this.classList.add('loading');
            });
        });
    }

    // ========================================================================
    // Card Hover Effects (Touch-friendly)
    // ========================================================================

    function initCardEffects() {
        // Make cards fully clickable on touch devices
        document.querySelectorAll('.content-card, .category-card, .quick-link').forEach(function(card) {
            const link = card.querySelector('a') || card;
            if (link.href) {
                card.style.cursor = 'pointer';
                card.addEventListener('click', function(e) {
                    if (e.target.tagName !== 'A') {
                        link.click();
                    }
                });
            }
        });
    }

    // ========================================================================
    // Initialize Everything
    // ========================================================================

    function init() {
        initNavigation();
        initLiveSearch();
        initLazyImages();
        initSmoothScroll();
        initFormEnhancements();
        initDownloadTracking();
        initAccessibility();
        initServiceWorker();
        initSurpriseMe();
        initCardEffects();
    }

    // Run when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }

})();

// ============================================================================
// Additional CSS for JS-created elements
// ============================================================================

(function() {
    const style = document.createElement('style');
    style.textContent = `
        .search-suggestions-dropdown {
            position: absolute;
            top: 100%;
            left: 0;
            right: 0;
            background: white;
            border: 2px solid #d1d5db;
            border-top: none;
            border-radius: 0 0 0.5rem 0.5rem;
            box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1);
            z-index: 100;
            max-height: 300px;
            overflow-y: auto;
        }

        .suggestion-item {
            display: flex;
            align-items: center;
            gap: 0.75rem;
            padding: 0.75rem 1rem;
            text-decoration: none;
            color: inherit;
            border-bottom: 1px solid #e5e7eb;
        }

        .suggestion-item:last-child {
            border-bottom: none;
        }

        .suggestion-item:hover,
        .suggestion-item.active {
            background: #f3f4f6;
        }

        .suggestion-type {
            font-size: 0.75rem;
            font-weight: 600;
            text-transform: uppercase;
            color: #1a5f7a;
            background: #f3f4f6;
            padding: 0.125rem 0.5rem;
            border-radius: 0.25rem;
        }

        .suggestion-title {
            flex: 1;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }

        .loading {
            opacity: 0.7;
            pointer-events: none;
        }

        body.using-mouse :focus:not(:focus-visible) {
            outline: none;
        }
    `;
    document.head.appendChild(style);
})();
