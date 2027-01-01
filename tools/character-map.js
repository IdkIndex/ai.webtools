/* Character Map — Phase 4 Application JavaScript
   Loads catalogue from manifest + block JSONs (lazy), builds search index,
   renders paginated character grid, and drives the detail panel.
   All paths are relative for GitHub Pages subdirectory deployment.
*/

(function () {
  'use strict';

  // ---------------------------------------------------------------------------
  // Configuration
  // ---------------------------------------------------------------------------
  var MANIFEST_URL = '../characters_catalouge/manifest.json';
  var BLOCKS_DIR = '../characters_catalouge/blocks/';
  var CATALOGUE_DIR = '../characters_catalouge/';

  var PAGE_SIZE = 240;          // characters per grid page
  var BATCH_SIZE = 8;           // blocks fetched per batch during preload
  var MAX_GRID_CELLS = 2000;    // safety cap for a single grid render

  // ---------------------------------------------------------------------------
  // DOM references
  // ---------------------------------------------------------------------------
  var el = {
    search: document.getElementById('cmSearch'),
    searchClear: document.getElementById('cmSearchClear'),
    status: document.getElementById('cmStatus'),
    navTabs: document.getElementById('cmNavTabs'),
    navSub: document.getElementById('cmNavSub'),
    grid: document.getElementById('cmGrid'),
    gridEmpty: document.getElementById('cmGridEmpty'),
    gridLabel: document.getElementById('cmGridLabel'),
    gridCount: document.getElementById('cmGridCount'),
    pagePrev: document.getElementById('cmPagePrev'),
    pageNext: document.getElementById('cmPageNext'),
    pageInfo: document.getElementById('cmPageInfo'),
    clearFilters: document.getElementById('cmClearFilters'),
    panel: document.getElementById('cmPanel'),
    panelContent: document.getElementById('cmPanelContent'),
    panelLoading: document.getElementById('cmPanelLoading'),
    charGlyph: document.getElementById('cmCharGlyph'),
    charImage: document.getElementById('cmCharImage'),
    imgFallback: document.getElementById('cmImgFallback'),
    imgFrame: document.getElementById('cmImgFrame'),
    name: document.getElementById('cmName'),
    addedOn: document.getElementById('cmAddedOn'),
    category: document.getElementById('cmCategory'),
    browsing: document.getElementById('cmBrowsing'),
    script: document.getElementById('cmScript'),
    code: document.getElementById('cmCode'),
    detail: document.getElementById('cmDetail'),
    recentItems: document.getElementById('cmRecentItems'),
    toast: document.getElementById('cmToast'),
    loadingOverlay: document.getElementById('cmLoadingOverlay'),
    loadingText: document.getElementById('cmLoadingText'),
    loadingBar: document.getElementById('cmLoadingBar'),
    random: document.getElementById('cmRandom'),
    closePanel: document.getElementById('cmClosePanel'),
    closePanelMobile: document.getElementById('cmClosePanelMobile')
  };

  // ---------------------------------------------------------------------------
  // State
  // ---------------------------------------------------------------------------
  var state = {
    manifest: null,
    blocks: [],            // array of block metadata from manifest
    recordsByBlock: {},    // block filename -> array of records (loaded)
    loadedBlockSet: {},    // block filename -> true when loaded
    searchIndex: [],       // flat array of records that are searchable (all loaded)
    searchIndexBuilt: false,
    preloading: false,
    preloadedCount: 0,

    view: 'all',           // 'all' | 'blocks' | 'browsing' | 'general' | 'scripts'
    subFilter: null,       // active sub-filter (e.g. block name, browsing category, etc.)
    query: '',             // search text
    page: 1,
    currentRecord: null,   // currently selected record
    panelOpen: false,

    recentSelected: [],    // last selected codes
    recentCopied: []       // last copied codes
  };

  // ---------------------------------------------------------------------------
  // Helpers
  // ---------------------------------------------------------------------------
  function $(id) { return document.getElementById(id); }

  function setStatus(text, loading) {
    el.status.textContent = text;
    el.status.classList.toggle('loading', !!loading);
  }

  function showToast(msg, isError) {
    el.toast.textContent = msg;
    el.toast.classList.toggle('error', !!isError);
    el.toast.classList.add('show');
    clearTimeout(showToast._t);
    showToast._t = setTimeout(function () {
      el.toast.classList.remove('show');
    }, 1600);
  }

  function hex(code) {
    // "U+2190" -> "2190"
    return code.replace(/^U\+/, '').toUpperCase();
  }

  function codePointFromChar(ch) {
    if (!ch) return null;
    var cp = ch.codePointAt(0);
    return cp == null ? null : cp;
  }

  function charForCode(code) {
    var hexDigits = hex(code);
    var cp = parseInt(hexDigits, 16);
    if (isNaN(cp) || cp < 0 || cp > 0x10FFFF) return null;
    try { return String.fromCodePoint(cp); } catch (e) { return null; }
  }

  function isSurrogate(ch) {
    if (!ch || ch.length !== 1) return false;
    var cp = ch.codePointAt(0);
    return cp >= 0xD800 && cp <= 0xDFFF;
  }

  // HTML entity: &#NNNN; or &#xXXXX; (lowercase hex to match convention)
  function htmlEntity(code) {
    var hexDigits = hex(code);
    var cp = parseInt(hexDigits, 16);
    if (cp <= 0xFF) return '&#' + cp + ';';
    return '&#x' + hexDigits.toLowerCase() + ';';
  }

  // CSS escape: \XXXX (4 hex digits for BMP, \XXXXXX for supplementary)
  function cssEscape(code) {
    var hexDigits = hex(code);
    var cp = parseInt(hexDigits, 16);
    if (cp <= 0xFFFF) return '\\' + hexDigits.slice(-4).toUpperCase().padStart(4, '0');
    // For supplementary, split into surrogate pair for CSS
    var hi = 0xD800 + ((cp - 0x10000) >> 10);
    var lo = 0xDC00 + ((cp - 0x10000) & 0x3FF);
    return '\\' + hi.toString(16).toUpperCase().padStart(4, '0') + '\\' + lo.toString(16).toUpperCase().padStart(4, '0');
  }

  // UTF-8 representation as byte sequence
  function utf8Bytes(code) {
    var hexDigits = hex(code);
    var cp = parseInt(hexDigits, 16);
    if (isNaN(cp)) return '';
    try {
      var str = String.fromCodePoint(cp);
      var bytes = new TextEncoder().encode(str);
      return Array.from(bytes).map(function (b) { return '0x' + b.toString(16).toUpperCase().padStart(2, '0'); }).join(' ');
    } catch (e) { return ''; }
  }

  function copyText(text, successMsg) {
    if (text == null || text === '') {
      showToast('Nothing to copy', true);
      return;
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () {
        showToast(successMsg || 'Copied');
      }).catch(function () {
        fallbackCopy(text);
      });
    } else {
      fallbackCopy(text);
    }
  }

  function fallbackCopy(text) {
    try {
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.top = '-9999px';
      document.body.appendChild(ta);
      ta.select();
      var ok = document.execCommand('copy');
      document.body.removeChild(ta);
      if (ok) showToast('Copied');
      else showToast('Copy failed — select and copy manually', true);
    } catch (e) {
      showToast('Copy failed', true);
    }
  }

  // ---------------------------------------------------------------------------
  // Image URL helper
  // ---------------------------------------------------------------------------
  function imageUrl(rec) {
    if (!rec || !rec.image) return null;
    return CATALOGUE_DIR + rec.image;
  }

  // ---------------------------------------------------------------------------
  // Data loading
  // ---------------------------------------------------------------------------
  function loadJSON(url) {
    return fetch(url, { cache: 'default' }).then(function (res) {
      if (!res.ok) throw new Error('HTTP ' + res.status + ' for ' + url);
      return res.json();
    });
  }

  function blockUrl(blockFile) {
    return CATALOGUE_DIR + String(blockFile).replace(/\\/g, '/');
  }

  function loadManifest() {
    return loadJSON(MANIFEST_URL).then(function (manifest) {
      state.manifest = manifest;
      state.blocks = manifest.blocks || [];
      // Build a lookup for block metadata by file
      state.blockMeta = {};
      state.blocks.forEach(function (b) {
        state.blockMeta[b.file] = b;
      });
      setStatus('Catalogue loaded: ' + manifest.total_records + ' records in ' + manifest.blocks.length + ' blocks', false);
      hideLoading();
      // Start progressive preload of block data
      preloadBlocks();
    }).catch(function (err) {
      if (location.protocol === 'file:') {
        showLoadingError('This tool must be served over HTTP. Run start.bat in the project folder, or run: python -m http.server');
      } else {
        showLoadingError('Failed to load manifest: ' + err.message);
      }
    });
  }

  function showLoadingError(msg) {
    el.loadingText.textContent = msg;
    el.loadingBar.style.width = '100%';
    el.loadingBar.style.background = '#dc2626';
    setStatus('Failed to load catalogue', false);
  }

  function hideLoading() {
    el.loadingOverlay.classList.add('hidden');
    setTimeout(function () { el.loadingOverlay.style.display = 'none'; }, 300);
  }

  function setLoadingProgress(done, total, label) {
    var pct = total ? Math.round((done / total) * 100) : 0;
    el.loadingBar.style.width = pct + '%';
    if (label) el.loadingText.textContent = label + ' (' + done + '/' + total + ')';
  }

  function showLoading() {
    el.loadingOverlay.classList.remove('hidden');
    el.loadingOverlay.style.display = 'flex';
    setLoadingProgress(0, state.blocks ? state.blocks.length : 0, 'Loading catalogue');
  }

  // Load a single block's JSON
  function loadBlockFile(blockFile) {
    if (state.recordsByBlock[blockFile]) {
      return Promise.resolve(state.recordsByBlock[blockFile]);
    }
    var url = blockUrl(blockFile);
    return loadJSON(url).then(function (data) {
      state.recordsByBlock[blockFile] = data.characters || [];
      state.loadedBlockSet[blockFile] = true;
      return data.characters || [];
    }).catch(function (err) {
      // Mark as failed so we don't retry endlessly
      if (!state.recordsByBlock[blockFile]) state.recordsByBlock[blockFile] = [];
      console.warn('Failed to load block', blockFile, err);
      return [];
    });
  }

  // Progressive preload: fetch block files in batches, build search index incrementally
  function preloadBlocks() {
    if (state.preloading) return;
    state.preloading = true;
    var total = state.blocks.length;
    var idx = 0;
    setLoadingProgress(0, total, 'Loading catalogue data');

    function nextBatch() {
      if (idx >= total) {
        state.preloading = false;
        state.searchIndexBuilt = true;
        // Ensure the flat index is sorted by code point once loading completes
        state.searchIndex.sort(function (a, b) {
          return parseInt(hex(a.code), 16) - parseInt(hex(b.code), 16);
        });
        setStatus('Ready — ' + state.searchIndex.length + ' characters indexed', false);
        hideLoading();
        renderGrid();
        renderNavSub();
        return;
      }
      var batchEnd = Math.min(idx + BATCH_SIZE, total);
      var batch = state.blocks.slice(idx, batchEnd);
      idx = batchEnd;

      Promise.all(batch.map(function (b) {
        return loadBlockFile(b.file);
      })).then(function () {
        // Rebuild search index from all loaded records (incremental append)
        appendToSearchIndex();
        setLoadingProgress(idx, total, 'Loading catalogue data');
        setStatus('Loading… ' + Math.round((idx / total) * 100) + '%', true);
        // Render what we have so far (if user is browsing a loaded block or searching)
        if (state.searchIndex.length > 0) {
          renderGrid();
        }
        nextBatch();
      }).catch(function () {
        // Continue even if some blocks fail
        nextBatch();
      });
    }

    nextBatch();
  }

  function appendToSearchIndex() {
    // Append records from newly loaded blocks to the flat search index.
    // Track which blocks have already been indexed to avoid full rebuilds.
    if (!state.indexedBlockSet) state.indexedBlockSet = {};
    var seen = {};
    // Include codes already in the index for dedupe (shouldn't be needed but safe)
    for (var i = 0; i < state.searchIndex.length; i++) {
      seen[state.searchIndex[i].code] = true;
    }

    state.blocks.forEach(function (b) {
      if (state.indexedBlockSet[b.file]) return;
      var recs = state.recordsByBlock[b.file] || [];
      for (var i = 0; i < recs.length; i++) {
        var r = recs[i];
        if (r.character == null) continue;
        if (seen[r.code]) continue;
        seen[r.code] = true;
        state.searchIndex.push(r);
      }
      state.indexedBlockSet[b.file] = true;
    });
  }

  // ---------------------------------------------------------------------------
  // Search
  // ---------------------------------------------------------------------------
  function normalize(s) {
    return (s || '').toLowerCase();
  }

  function searchRecords(query) {
    if (!query) return state.searchIndex.slice();
    var q = normalize(query).trim();
    if (!q) return state.searchIndex.slice();

    // Fast path: exact code or hex
    var results = [];
    var qLower = q;

    for (var i = 0; i < state.searchIndex.length; i++) {
      var r = state.searchIndex[i];
      if (!r) continue;

      var match = false;

      // Code point / hex
      if (r.code && r.code.toLowerCase().indexOf(qLower) !== -1) match = true;
      if (!match && r.code) {
        var h = hex(r.code).toLowerCase();
        if (h.indexOf(qLower) !== -1) match = true;
      }

      // Character itself
      if (!match && r.character) {
        if (normalize(r.character).indexOf(qLower) !== -1) match = true;
      }

      // Name
      if (!match && r.name) {
        if (normalize(r.name).indexOf(qLower) !== -1) match = true;
      }

      // Aliases
      if (!match && r.aliases) {
        for (var a = 0; a < r.aliases.length; a++) {
          if (normalize(r.aliases[a]).indexOf(qLower) !== -1) { match = true; break; }
        }
      }

      // General category
      if (!match && r.category && r.category.general) {
        if (normalize(r.category.general).indexOf(qLower) !== -1) match = true;
      }

      // Browsing category
      if (!match && r.category && r.category.browsing) {
        if (normalize(r.category.browsing).indexOf(qLower) !== -1) match = true;
      }

      // Block
      if (!match && r.block) {
        if (normalize(r.block).indexOf(qLower) !== -1) match = true;
      }

      // Scripts
      if (!match && r.scripts) {
        for (var s = 0; s < r.scripts.length; s++) {
          if (normalize(r.scripts[s]).indexOf(qLower) !== -1) { match = true; break; }
        }
      }

      // Detail
      if (!match && r.detail) {
        if (normalize(r.detail).indexOf(qLower) !== -1) match = true;
      }

      if (match) results.push(r);
    }

    // Sort: code point ascending for consistency
    results.sort(function (a, b) {
      return parseInt(hex(a.code), 16) - parseInt(hex(b.code), 16);
    });
    return results;
  }

  // ---------------------------------------------------------------------------
  // Navigation / filters
  // ---------------------------------------------------------------------------
  function getVisibleRecords() {
    var source;

    if (state.query.trim()) {
      source = searchRecords(state.query);
    } else if (state.subFilter) {
      var f = state.subFilter;
      source = state.searchIndex.filter(function (r) {
        if (f.type === 'block') return r.block === f.value;
        if (f.type === 'browsing') return r.category && r.category.browsing === f.value;
        if (f.type === 'general') return r.category && r.category.general === f.value;
        if (f.type === 'script') return r.scripts && r.scripts.indexOf(f.value) !== -1;
        return true;
      });
      source.sort(function (a, b) {
        return parseInt(hex(a.code), 16) - parseInt(hex(b.code), 16);
      });
    } else {
      // No query, no filter: use the index directly (already sorted by code)
      source = state.searchIndex;
    }

    return source;
  }

  function renderNavSub() {
    el.navSub.innerHTML = '';

    if (state.view === 'blocks') {
      var blockNames = state.blocks.map(function (b) { return b.name; });
      blockNames.forEach(function (name) {
        var count = countRecordsForFilter({ type: 'block', value: name });
        el.navSub.appendChild(makeChip(name, count, { type: 'block', value: name }));
      });
    } else if (state.view === 'browsing') {
      var browseSet = {};
      state.searchIndex.forEach(function (r) {
        if (r.category && r.category.browsing) browseSet[r.category.browsing] = true;
      });
      Object.keys(browseSet).sort().forEach(function (name) {
        var count = countRecordsForFilter({ type: 'browsing', value: name });
        el.navSub.appendChild(makeChip(name, count, { type: 'browsing', value: name }));
      });
    } else if (state.view === 'general') {
      var gcSet = {};
      state.searchIndex.forEach(function (r) {
        if (r.category && r.category.general) gcSet[r.category.general] = true;
      });
      Object.keys(gcSet).sort().forEach(function (name) {
        var label = gcLabel(name);
        var count = countRecordsForFilter({ type: 'general', value: name });
        el.navSub.appendChild(makeChip(label, count, { type: 'general', value: name }));
      });
    } else if (state.view === 'scripts') {
      var scriptSet = {};
      state.searchIndex.forEach(function (r) {
        if (r.scripts) r.scripts.forEach(function (s) { scriptSet[s] = true; });
      });
      Object.keys(scriptSet).sort().forEach(function (name) {
        var count = countRecordsForFilter({ type: 'script', value: name });
        el.navSub.appendChild(makeChip(name, count, { type: 'script', value: name }));
      });
    } else {
      // 'all' view: show a summary of counts
      el.navSub.appendChild(makeChip('All characters (' + state.searchIndex.length + ')', null, null, true));
    }

    // Clear filter button if active
    if (state.subFilter) {
      var clear = document.createElement('button');
      clear.type = 'button';
      clear.className = 'cm-chip-clear';
      clear.textContent = '✕';
      clear.title = 'Clear filter';
      clear.addEventListener('click', function () {
        state.subFilter = null;
        state.page = 1;
        renderNavSub();
        renderGrid();
      });
      el.navSub.appendChild(clear);
    }
  }

  function countRecordsForFilter(f) {
    if (!f) return state.searchIndex.length;
    var n = 0;
    state.searchIndex.forEach(function (r) {
      if (f.type === 'block' && r.block === f.value) n++;
      else if (f.type === 'browsing' && r.category && r.category.browsing === f.value) n++;
      else if (f.type === 'general' && r.category && r.category.general === f.value) n++;
      else if (f.type === 'script' && r.scripts && r.scripts.indexOf(f.value) !== -1) n++;
    });
    return n;
  }

  function gcLabel(gc) {
    var map = {
      'Cc': 'Control (Cc)',
      'Cf': 'Format (Cf)',
      'Cs': 'Surrogate (Cs)',
      'Co': 'Private Use (Co)',
      'Cn': 'Unassigned (Cn)',
      'Ll': 'Lowercase (Ll)',
      'Lm': 'Modifier Letter (Lm)',
      'Lo': 'Other Letter (Lo)',
      'Lt': 'Titlecase (Lt)',
      'Lu': 'Uppercase (Lu)',
      'Mc': 'Spacing Mark (Mc)',
      'Me': 'Enclosing Mark (Me)',
      'Mn': 'Non-Spacing Mark (Mn)',
      'Nd': 'Decimal Digit (Nd)',
      'Nl': 'Letter Number (Nl)',
      'No': 'Other Number (No)',
      'Pc': 'Connector Punctuation (Pc)',
      'Pd': 'Dash Punctuation (Pd)',
      'Pe': 'Close Punctuation (Pe)',
      'Pf': 'Final Punctuation (Pf)',
      'Pi': 'Initial Punctuation (Pi)',
      'Po': 'Other Punctuation (Po)',
      'Ps': 'Open Punctuation (Ps)',
      'Sc': 'Currency Symbol (Sc)',
      'Sk': 'Modifier Symbol (Sk)',
      'Sm': 'Math Symbol (Sm)',
      'So': 'Other Symbol (So)',
      'Zl': 'Line Separator (Zl)',
      'Zp': 'Paragraph Separator (Zp)',
      'Zs': 'Space Separator (Zs)'
    };
    return map[gc] || gc;
  }

  function makeChip(label, count, filter, isStatic) {
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'cm-chip';
    if (filter && state.subFilter && state.subFilter.type === filter.type && state.subFilter.value === filter.value) {
      btn.classList.add('cm-chip-active');
    }
    if (isStatic) {
      btn.disabled = true;
      btn.style.cursor = 'default';
    }
    var txt = document.createElement('span');
    txt.textContent = label;
    btn.appendChild(txt);
    if (count != null) {
      var c = document.createElement('span');
      c.className = 'cm-chip-count';
      c.textContent = '(' + count + ')';
      btn.appendChild(c);
    }
    if (filter) {
      btn.addEventListener('click', function () {
        state.subFilter = filter;
        state.page = 1;
        renderNavSub();
        renderGrid();
      });
    }
    return btn;
  }

  // ---------------------------------------------------------------------------
  // Grid rendering
  // ---------------------------------------------------------------------------
  function currentFilteredRecords() {
    var recs = getVisibleRecords();
    var total = recs.length;
    var totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
    if (state.page > totalPages) state.page = totalPages;
    if (state.page < 1) state.page = 1;
    var start = (state.page - 1) * PAGE_SIZE;
    var pageRecs = recs.slice(start, start + PAGE_SIZE);
    return { recs: pageRecs, total: total, totalPages: totalPages, start: start, end: Math.min(start + PAGE_SIZE, total) };
  }

  function renderGrid() {
    var data = currentFilteredRecords();
    var recs = data.recs;

    // Update labels
    var labelParts = [];
    if (state.query.trim()) labelParts.push('Search: “' + state.query.trim() + '”');
    if (state.subFilter) {
      var fl = state.subFilter.type === 'block' ? 'Block: ' : state.subFilter.type === 'browsing' ? 'Browsing: ' : state.subFilter.type === 'general' ? 'General: ' : 'Script: ';
      labelParts.push(fl + state.subFilter.value);
    }
    if (!state.query.trim() && !state.subFilter) labelParts.push('All characters');
    el.gridLabel.textContent = labelParts.join('  •  ');

    el.gridCount.textContent = data.total + ' character' + (data.total === 1 ? '' : 's') +
      (data.total > PAGE_SIZE ? ' — showing ' + (data.start + 1) + '–' + data.end : '');

    // Pagination info
    el.pageInfo.textContent = 'Page ' + state.page + ' of ' + data.totalPages;
    el.pagePrev.disabled = state.page <= 1;
    el.pageNext.disabled = state.page >= data.totalPages;

    // Empty state
    if (recs.length === 0) {
      el.grid.innerHTML = '';
      el.gridEmpty.hidden = false;
      return;
    }
    el.gridEmpty.hidden = true;

    // Build cells (limit for performance)
    var frag = document.createDocumentFragment();
    var limit = Math.min(recs.length, MAX_GRID_CELLS);
    for (var i = 0; i < limit; i++) {
      frag.appendChild(buildCell(recs[i]));
    }
    el.grid.innerHTML = '';
    el.grid.appendChild(frag);

    // If truncated, note it
    if (recs.length > MAX_GRID_CELLS) {
      var note = document.createElement('div');
      note.className = 'cm-grid-empty';
      note.style.padding = '12px';
      note.textContent = 'Showing first ' + MAX_GRID_CELLS + ' of ' + recs.length + ' on this page. Use search or filters to narrow.';
      el.grid.appendChild(note);
    }
  }

  function buildCell(rec) {
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'cm-cell';
    btn.setAttribute('role', 'gridcell');
    btn.setAttribute('aria-label', rec.code + ' ' + (rec.name || ''));
    btn.title = rec.code + ' — ' + (rec.name || '');
    btn.dataset.code = rec.code;

    // Selected state
    if (state.currentRecord && state.currentRecord.code === rec.code) {
      btn.classList.add('cm-cell-selected');
    }

    // Image if available, else character
    var imgUrl = imageUrl(rec);
    if (imgUrl && rec.type !== 'control') {
      var img = document.createElement('img');
      img.className = 'cm-cell-img';
      img.src = imgUrl;
      img.alt = '';
      img.loading = 'lazy';
      img.decoding = 'async';
      img.addEventListener('error', function () {
        // Fallback to showing the character if image fails
        btn.innerHTML = '';
        var span = document.createElement('span');
        span.className = 'cm-cell-char';
        span.textContent = rec.character || '▯';
        btn.appendChild(span);
      });
      btn.appendChild(img);
    } else {
      var span = document.createElement('span');
      span.className = 'cm-cell-char';
      span.textContent = rec.character || '▯';
      btn.appendChild(span);
    }

    btn.addEventListener('click', function () {
      selectRecord(rec);
    });

    return btn;
  }

  // ---------------------------------------------------------------------------
  // Selection & detail panel
  // ---------------------------------------------------------------------------
  function selectRecord(rec) {
    if (!rec) return;
    state.currentRecord = rec;
    state.panelOpen = true;

    // Update grid selection
    var cells = el.grid.querySelectorAll('.cm-cell');
    for (var i = 0; i < cells.length; i++) {
      if (cells[i].dataset.code === rec.code) {
        cells[i].classList.add('cm-cell-selected');
      } else {
        cells[i].classList.remove('cm-cell-selected');
      }
    }

    // Open panel with animation
    document.getElementById('cmMain').classList.add('panel-open');
    el.panel.setAttribute('aria-hidden', 'false');
    el.panelLoading.hidden = false;
    el.panelContent.hidden = true;

    // Populate panel (fast — data already loaded)
    populatePanel(rec);
    el.panelLoading.hidden = true;
    el.panelContent.hidden = false;

    // Add to recent
    addRecent(rec, 'selected');
  }

  function populatePanel(rec) {
    // Frame 1: Character preview
    if (rec.character) {
      el.charGlyph.textContent = rec.character;
      el.charGlyph.title = rec.character;
    } else {
      el.charGlyph.textContent = '▯';
      el.charGlyph.title = 'No character representation (surrogate/unassigned)';
    }

    // Frame 2: Reference image
    var imgUrl = imageUrl(rec);
    if (imgUrl) {
      el.charImage.src = imgUrl;
      el.charImage.alt = rec.name || rec.code;
      el.charImage.hidden = false;
      el.imgFallback.hidden = true;
      el.charImage.onerror = function () {
        el.charImage.hidden = true;
        el.imgFallback.hidden = false;
      };
    } else {
      el.charImage.hidden = true;
      el.imgFallback.hidden = false;
      el.charImage.removeAttribute('src');
    }

    // Metadata
    el.name.textContent = rec.name || '(no name)';
    el.addedOn.textContent = rec.added_on || 'Unknown';
    var catText = (rec.category && rec.category.general) ? gcLabel(rec.category.general) : '—';
    el.category.textContent = catText;
    el.browsing.textContent = (rec.category && rec.category.browsing) ? rec.category.browsing : '—';
    el.script.textContent = (rec.scripts && rec.scripts.length) ? rec.scripts.join(', ') : '—';
    el.code.textContent = rec.code + (rec.character ? '  (' + rec.character + ')' : '');
    el.detail.textContent = rec.detail || 'No description available.';

    // Copy buttons
    var btns = el.panelContent.querySelectorAll('.cm-copy-btn');
    for (var i = 0; i < btns.length; i++) {
      (function (btn) {
        btn.addEventListener('click', function () {
          var action = btn.getAttribute('data-copy');
          copyAction(action, rec);
        });
      })(btns[i]);
    }
  }

  function copyAction(action, rec) {
    var code = rec.code;
    var cp = parseInt(hex(code), 16);
    var ch = rec.character || '';

    switch (action) {
      case 'char':
        copyText(ch || '▯', 'Character copied');
        break;
      case 'name':
        copyText(rec.name || '', 'Name copied');
        break;
      case 'code':
        copyText(code, 'Code point copied');
        break;
      case 'html':
        copyText(htmlEntity(code), 'HTML entity copied');
        break;
      case 'css':
        copyText(cssEscape(code), 'CSS escape copied');
        break;
      case 'utf8':
        copyText(utf8Bytes(code), 'UTF-8 bytes copied');
        break;
    }
    addRecent(rec, 'copied');

    // Visual feedback on button
    var btns = el.panelContent.querySelectorAll('.cm-copy-btn');
    for (var i = 0; i < btns.length; i++) {
      if (btns[i].getAttribute('data-copy') === action) {
        btns[i].classList.add('copied');
        setTimeout(function () { btns[i].classList.remove('copied'); }, 1200);
        break;
      }
    }
  }

  // Character preview click = copy character
  el.charGlyph.addEventListener('click', function () {
    if (state.currentRecord) {
      copyText(state.currentRecord.character || '▯', 'Character copied');
    }
  });

  function closePanel() {
    state.panelOpen = false;
    document.getElementById('cmMain').classList.remove('panel-open');
    el.panel.setAttribute('aria-hidden', 'true');
    // Remove selected highlight
    var cells = el.grid.querySelectorAll('.cm-cell-selected');
    for (var i = 0; i < cells.length; i++) cells[i].classList.remove('cm-cell-selected');
    state.currentRecord = null;
  }

  el.closePanel.addEventListener('click', closePanel);
  if (el.closePanelMobile) el.closePanelMobile.addEventListener('click', closePanel);

  // ---------------------------------------------------------------------------
  // Recent items
  // ---------------------------------------------------------------------------
  function addRecent(rec, kind) {
    var list = kind === 'copied' ? state.recentCopied : state.recentSelected;
    // Add to front, dedupe
    var idx = list.indexOf(rec.code);
    if (idx !== -1) list.splice(idx, 1);
    list.unshift(rec.code);
    if (list.length > 12) list.length = 12;

    renderRecent();
  }

  function renderRecent() {
    el.recentItems.innerHTML = '';

    // Selected
    if (state.recentSelected.length) {
      state.recentSelected.slice(0, 8).forEach(function (code) {
        var rec = findRecord(code);
        if (!rec) return;
        el.recentItems.appendChild(makeRecentChip(rec, 'selected'));
      });
    }
    // Copied
    if (state.recentCopied.length) {
      state.recentCopied.slice(0, 8).forEach(function (code) {
        var rec = findRecord(code);
        if (!rec) return;
        el.recentItems.appendChild(makeRecentChip(rec, 'copied'));
      });
    }
  }

  function makeRecentChip(rec, kind) {
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'cm-recent-item';
    btn.title = rec.code + ' — ' + (rec.name || '');
    var span = document.createElement('span');
    span.textContent = rec.character || '▯';
    var code = document.createElement('span');
    code.className = 'cm-recent-code';
    code.textContent = hex(rec.code);
    btn.appendChild(span);
    btn.appendChild(code);
    btn.addEventListener('click', function () { selectRecord(rec); });
    return btn;
  }

  function findRecord(code) {
    // Search in loaded blocks
    for (var bf in state.recordsByBlock) {
      var recs = state.recordsByBlock[bf];
      for (var i = 0; i < recs.length; i++) {
        if (recs[i].code === code) return recs[i];
      }
    }
    // Also in search index
    for (var i = 0; i < state.searchIndex.length; i++) {
      if (state.searchIndex[i].code === code) return state.searchIndex[i];
    }
    return null;
  }

  // ---------------------------------------------------------------------------
  // Random character
  // ---------------------------------------------------------------------------
  el.random.addEventListener('click', function () {
    if (!state.searchIndex.length) {
      showToast('No data loaded yet', true);
      return;
    }
    // Pick a random record from search index (prefer assigned, non-surrogate)
    var candidates = state.searchIndex.filter(function (r) {
      return r.character != null && !isSurrogate(r.character);
    });
    if (!candidates.length) {
      showToast('No selectable characters', true);
      return;
    }
    var rec = candidates[Math.floor(Math.random() * candidates.length)];
    selectRecord(rec);
    // Scroll grid to include it (best-effort)
    scrollCellIntoView(rec.code);
  });

  function scrollCellIntoView(code) {
    var cells = el.grid.querySelectorAll('.cm-cell');
    for (var i = 0; i < cells.length; i++) {
      if (cells[i].dataset.code === code) {
        cells[i].scrollIntoView({ block: 'center', behavior: 'smooth' });
        return;
      }
    }
    // Not on current page — switch to a page that contains it (best-effort)
    var all = getVisibleRecords();
    for (var j = 0; j < all.length; j++) {
      if (all[j].code === code) {
        var targetPage = Math.floor(j / PAGE_SIZE) + 1;
        if (targetPage !== state.page) {
          state.page = targetPage;
          renderGrid();
          setTimeout(function () { scrollCellIntoView(code); }, 50);
        }
        return;
      }
    }
  }

  // ---------------------------------------------------------------------------
  // Search input
  // ---------------------------------------------------------------------------
  var searchDebounce = null;
  el.search.addEventListener('input', function () {
    state.query = el.search.value;
    el.searchClear.hidden = state.query.length === 0;
    clearTimeout(searchDebounce);
    searchDebounce = setTimeout(function () {
      state.page = 1;
      renderGrid();
    }, 120);
  });

  el.searchClear.addEventListener('click', function () {
    el.search.value = '';
    state.query = '';
    el.searchClear.hidden = true;
    state.page = 1;
    renderGrid();
    el.search.focus();
  });

  // ---------------------------------------------------------------------------
  // Navigation tabs
  // ---------------------------------------------------------------------------
  el.navTabs.addEventListener('click', function (e) {
    var btn = e.target.closest('.cm-tab');
    if (!btn) return;
    var view = btn.getAttribute('data-view');
    if (view === state.view) return;
    state.view = view;
    state.subFilter = null;
    state.page = 1;

    var tabs = el.navTabs.querySelectorAll('.cm-tab');
    for (var i = 0; i < tabs.length; i++) tabs[i].classList.remove('cm-tab-active');
    btn.classList.add('cm-tab-active');

    renderNavSub();
    renderGrid();
  });

  // Clear filters button
  el.clearFilters.addEventListener('click', function () {
    state.subFilter = null;
    state.query = '';
    el.search.value = '';
    el.searchClear.hidden = true;
    state.page = 1;
    renderNavSub();
    renderGrid();
  });

  // ---------------------------------------------------------------------------
  // Pagination
  // ---------------------------------------------------------------------------
  el.pagePrev.addEventListener('click', function () {
    if (state.page > 1) {
      state.page--;
      renderGrid();
    }
  });
  el.pageNext.addEventListener('click', function () {
    state.page++;
    renderGrid();
  });

  // ---------------------------------------------------------------------------
  // Keyboard navigation
  // ---------------------------------------------------------------------------
  document.addEventListener('keydown', function (e) {
    // Escape closes panel
    if (e.key === 'Escape') {
      if (state.panelOpen) {
        closePanel();
        e.preventDefault();
      }
      return;
    }

    // Enter on a focused grid cell selects it
    if (e.key === 'Enter' || e.key === ' ') {
      var focused = document.activeElement;
      if (focused && focused.classList && focused.classList.contains('cm-cell')) {
        // Let the button's default click handle it for Enter; for space, prevent scroll
        if (e.key === ' ') e.preventDefault();
        return;
      }
    }

    // Arrow keys move grid selection when focus is in grid
    if (e.key.startsWith('Arrow') && document.activeElement && document.activeElement.classList && document.activeElement.classList.contains('cm-grid')) {
      e.preventDefault();
      moveGridFocus(e.key);
    }
  });

  function moveGridFocus(dir) {
    var cells = Array.prototype.slice.call(el.grid.querySelectorAll('.cm-cell'));
    if (!cells.length) return;
    var current = cells.indexOf(document.activeElement);
    if (current === -1) {
      // Focus first cell
      cells[0].focus();
      return;
    }
    var next;
    if (dir === 'ArrowRight') next = current + 1;
    else if (dir === 'ArrowLeft') next = current - 1;
    else if (dir === 'ArrowDown') next = current + getGridCols();
    else if (dir === 'ArrowUp') next = current - getGridCols();
    else return;

    if (next >= 0 && next < cells.length) {
      cells[next].focus();
    } else if (next >= cells.length) {
      // Focus next page's first cell if possible
      if (state.page < currentFilteredRecords().totalPages) {
        state.page++;
        renderGrid();
        var newCells = el.grid.querySelectorAll('.cm-cell');
        if (newCells.length) newCells[0].focus();
      }
    } else if (next < 0) {
      if (state.page > 1) {
        state.page--;
        renderGrid();
        var newCells2 = el.grid.querySelectorAll('.cm-cell');
        if (newCells2.length) newCells2[newCells2.length - 1].focus();
      }
    }
  }

  function getGridCols() {
    // Approximate: count columns based on grid layout
    var grid = el.grid;
    if (!grid) return 12;
    var style = window.getComputedStyle(grid);
    var cols = style.gridTemplateColumns;
    if (!cols) return 12;
    return cols.split(' ').length;
  }

  // ---------------------------------------------------------------------------
  // Panel close on mobile (button)
  // ---------------------------------------------------------------------------
  // cmClosePanel handles both desktop close and mobile close via CSS

  // ---------------------------------------------------------------------------
  // Init
  // ---------------------------------------------------------------------------
  function init() {
    showLoading();
    loadManifest();
  }

  // Handle window resize for grid columns (used by arrow key navigation)
  var resizeTimer = null;
  window.addEventListener('resize', function () {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(function () {
      // Re-render to adjust grid if needed
      if (state.searchIndex.length > 0) renderGrid();
    }, 150);
  });

  // Expose for debugging
  window.characterMap = {
    state: state,
    searchRecords: searchRecords,
    selectRecord: selectRecord,
    getVisibleRecords: getVisibleRecords
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
