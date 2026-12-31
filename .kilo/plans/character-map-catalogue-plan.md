# Character Map — Catalogue Research & Planning (Phase 1)

Status: Planning complete. No implementation files changed.

**Scope:** Catalogue research, data acquisition, and architecture planning ONLY. No website/UI implementation in this phase.

---

## 1. Recommended Data Sources

All sources are official Unicode Consortium publications unless noted. Downloads are at stable, versioned URLs.

| Metadata field | Primary source | URL pattern | Notes |
|---|---|---|---|
| Code point, name, general category, combining class, bidi, decomposition, numeric value, uppercase/lowercase/titlecase mapping | UCD `UnicodeData.txt` | `https://www.unicode.org/Public/{version}/ucd/UnicodeData.txt` | Authoritative. Semicolon-delimited, field-documented in UAX #44. |
| Official aliases / name annotations | UCD `NamesList.txt` | `https://www.unicode.org/Public/{version}/ucd/NamesList.txt` | Human-readable name list with block headers and annotations. Not for machine parsing per the file header, but useful for aliases/alternative names. |
| Unicode block ranges | UCD `Blocks.txt` | `https://www.unicode.org/Public/{version}/ucd/Blocks.txt` | `Start..End; Block Name`. All blocks are multiples of 16, non-overlapping. |
| Unicode version introduced (Age) | UCD `DerivedAge.txt` | `https://www.unicode.org/Public/{version}/ucd/DerivedAge.txt` | `Start..End; version`. Earliest Unicode version a character appeared in. |
| Script / script extensions | UCD `Scripts.txt`, `ScriptExtensions.txt` | `.../ucd/Scripts.txt`, `.../ucd/ScriptExtensions.txt` | Script property for categorization; extensions where a character is used by multiple scripts. |
| General category derived values | UCD `DerivedGeneralCategory.txt` | `.../ucd/DerivedGeneralCategory.txt` | Convenience derived file; cross-check against UnicodeData.txt field 2. |
| East Asian Width / Unihan | UCD `EastAsianWidth.txt`, `Unihan.zip` | `.../ucd/EastAsianWidth.txt`, `.../ucd/Unihan.zip` | Unihan for CJK ideograph meanings (kDefinition, kMandarin, etc.). Large; optional. |
| Locale/script names (for browsing labels) | CLDR `cldr-localenames-full` | `https://github.com/unicode-cldr/cldr-json` | Translated script/language names per locale. Optional for v1. |
| Code charts (visual reference, PDF) | Unicode code charts | `https://www.unicode.org/charts/PDF/Unicode-{version}/` | Official per-block PDF charts. Proprietary fonts — do not redistribute chart images. |
| Glyph reference images (per code point) | Wikimedia Commons `Data:Unicode_data/images/` | `https://commons.wikimedia.org/wiki/Data:Unicode_data/images/` | Community SVG/PNG glyph images per code point (CC0/CC-BY-SA). Attribution required. |
| Glyph reference images (per code point) | NotoFontImages | `https://github.com/TakashiSasaki/NotoFontImages` | PNG per code point from Google Noto (SIL OFL). Unofficial mirror; verify licensing before bundling. |
| Unicode version history / release dates | Enumerated Versions | `https://unicode.org/standard/versions/enumeratedversions.html` | All versions, release dates, new-character counts. |
| UCD documentation | UAX #44 | `https://unicode.org/reports/tr44/` | Normative spec for UCD file formats and properties. |
| NamesList format | NamesList.html | `.../ucd/NamesList.html` | BNF for NamesList.txt. |

**Version to target:** Unicode 18.0.0 (latest, Sep 2026, 172,808 named characters, 175 scripts). Process from versioned `Public/18.0.0/ucd/` so data is pinned and reproducible.

**Terms of use:** UCD data files are governed by the Unicode Terms of Use (https://www.unicode.org/terms_of_use.html). Code chart PDFs use proprietary fonts — images extracted from them must NOT be bundled/redistributed. Rebuild glyph images from free fonts (Noto) or use Wikimedia Commons SVGs with attribution instead.

---

## 2. Complete Proposed JSON Schema

UTF-8, valid JSON, one file per Unicode block. Each record is an object with these fields:

```
character     string   required   The actual character (or sequence). Preserves code point(s).
code          string   required   "U+XXXX" (4–6 hex digits, uppercase, zero-padded). Supports supplementary planes.
sequence      boolean  optional   true if `character` is a multi-code-point sequence (default false).
codePoints    string[] optional   Array of "U+XXXX" for each code point in the sequence (required if sequence=true).
name          string   required   Official Unicode character name (uppercase, from UnicodeData.txt).
aliases       string[] optional   Alternative names / annotations (from NamesList.txt).
addedOn       string   optional   Unicode version, e.g. "Unicode 1.1" (from DerivedAge.txt). null if unknown.
category      object   required   { general: "Lu", browsing: "Letters" }. general from UCD; browsing is a free-tag.
scripts       string[] optional   Script codes (e.g. ["Latn","Grek"]) from Scripts.txt/ScriptExtensions.txt.
block         string   optional   Unicode block name (from Blocks.txt).
detail        string   optional   Meaning/purpose/historical context. null rather than fabricated.
image         object   optional   { url: relative path/URL, source: string, attribution: string|null, type: "svg|png", fallback: boolean }. null if unavailable.
deprecated    boolean  optional   true if deprecated (from UnicodeData.txt field or derived data).
type          string   optional   Code point type: "assigned"|"unassigned"|"reserved"|"private-use"|"deprecated"|"control"|"noncharacter". Required; do not present unassigned as usable.
sources       object   required   { name: string, version: string, url: string }[] — source attribution per field group.
```

Notes:
- `type` distinguishes assigned/unassigned/reserved/private-use/deprecated/control/noncharacter. Unassigned/reserved code points get `type` set but `name`/`detail`/`image` null and are excluded from "usable character" browse views.
- `image.url` is relative (e.g. `images/blocks/0000-007F/U+0041.svg`) or absolute URL. Keep image separate from character text.
- `sources` documents provenance so each record is traceable.
- Missing metadata is `null`, never invented.

### Schema example (TypeScript-like)

```ts
type CodePointType = "assigned"|"unassigned"|"reserved"|"private-use"|"deprecated"|"control"|"noncharacter";

interface Category {
  general: string;          // UCD general category, e.g. "Lu", "Sm", "Cc"
  browsing: string;         // free-form browsing tag, e.g. "Latin Letters", "Mathematical Symbols"
}

interface ImageRef {
  url: string;              // relative path or absolute URL
  source: string;           // e.g. "Wikimedia Commons", "Noto Fonts", "generated"
  attribution: string|null; // required by some licenses
  type: "svg"|"png";
  fallback: boolean;        // true if this is a placeholder/fallback image
}

interface SourceRef {
  name: string;             // e.g. "UCD UnicodeData.txt"
  version: string;          // e.g. "Unicode 18.0.0"
  url: string;              // stable URL
}

interface CharRecord {
  character: string;        // the actual character / sequence
  code: string;             // "U+XXXX"
  sequence?: boolean;
  codePoints?: string[];
  name: string|null;        // null for unassigned/reserved
  aliases?: string[];
  addedOn: string|null;     // "Unicode X.Y"
  category: Category;
  scripts?: string[];
  block?: string;
  detail: string|null;
  image: ImageRef|null;
  deprecated?: boolean;
  type: CodePointType;
  sources: SourceRef[];
}
```

---

## 3. Example Records

### Ordinary letter (Latin capital A)
```json
{
  "character": "A",
  "code": "U+0041",
  "name": "LATIN CAPITAL LETTER A",
  "addedOn": "Unicode 1.1",
  "category": { "general": "Lu", "browsing": "Latin Letters" },
  "scripts": ["Latn"],
  "block": "Basic Latin",
  "detail": "The first letter of the Latin alphabet. Lowercase is U+0061 LATIN SMALL LETTER A.",
  "image": { "url": "images/blocks/0000-007F/U+0041.svg", "source": "Wikimedia Commons Unicode_data/images", "attribution": "Wikimedia Commons contributors", "type": "svg", "fallback": false },
  "type": "assigned",
  "sources": [{ "name": "UCD UnicodeData.txt", "version": "Unicode 18.0.0", "url": "https://www.unicode.org/Public/18.0.0/ucd/UnicodeData.txt" }]
}
```

### Mathematical symbol (infinity)
```json
{
  "character": "∞",
  "code": "U+221E",
  "name": "INFINITY",
  "addedOn": "Unicode 1.1",
  "category": { "general": "Sm", "browsing": "Mathematical Symbols" },
  "scripts": ["Zyyy"],
  "block": "Mathematical Operators",
  "detail": "Represents an unbounded quantity or the concept of infinity. Introduced in Unicode 1.1; common in calculus and set theory.",
  "image": { "url": "images/blocks/2200-22FF/U+221E.svg", "source": "Wikimedia Commons Unicode_data/images", "attribution": "Wikimedia Commons contributors", "type": "svg", "fallback": false },
  "type": "assigned",
  "sources": [{ "name": "UCD UnicodeData.txt", "version": "Unicode 18.0.0", "url": "https://www.unicode.org/Public/18.0.0/ucd/UnicodeData.txt" }]
}
```

### Historical character (Linear B syllable A)
```json
{
  "character": "𐀀",
  "code": "U+10000",
  "name": "LINEAR B SYLLABLE A001",
  "addedOn": "Unicode 4.0",
  "category": { "general": "Lo", "browsing": "Historic Scripts" },
  "scripts": ["Linb"],
  "block": "Aegean Numbers",
  "detail": "First sign of the Linear B syllabary used for Mycenaean Greek (c. 1450–1200 BCE). Deciphered by Michael Ventris in 1952. Most system fonts cannot render it.",
  "image": { "url": "images/blocks/10000-1007F/U+10000.svg", "source": "Wikimedia Commons Unicode_data/images", "attribution": "Wikimedia Commons contributors", "type": "svg", "fallback": false },
  "type": "assigned",
  "sources": [{ "name": "UCD UnicodeData.txt", "version": "Unicode 18.0.0", "url": "https://www.unicode.org/Public/18.0.0/ucd/UnicodeData.txt" }]
}
```

### Combining character (combining acute accent)
```json
{
  "character": "́",
  "code": "U+0301",
  "name": "COMBINING ACUTE ACCENT",
  "addedOn": "Unicode 1.1",
  "category": { "general": "Mn", "browsing": "Combining Marks" },
  "scripts": ["Zinh"],
  "block": "Combining Diacritical Marks",
  "detail": "A nonspacing diacritic that combines with the preceding base character to indicate acute stress or tone (e.g. A + U+0301 → Á).",
  "image": { "url": "images/blocks/0300-036F/U+0301.svg", "source": "Wikimedia Commons Unicode_data/images", "attribution": "Wikimedia Commons contributors", "type": "svg", "fallback": false },
  "type": "assigned",
  "sources": [{ "name": "UCD UnicodeData.txt", "version": "Unicode 18.0.0", "url": "https://www.unicode.org/Public/18.0.0/ucd/UnicodeData.txt" }]
}
```

### Supplementary-plane character (musical symbol G clef)
```json
{
  "character": "𝄞",
  "code": "U+1D11E",
  "name": "MUSICAL SYMBOL G CLEF",
  "addedOn": "Unicode 3.1",
  "category": { "general": "So", "browsing": "Musical Symbols" },
  "scripts": ["Zyyy"],
  "block": "Musical Symbols",
  "detail": "The treble clef, indicating that the second line of the staff represents G above middle C. First encoded beyond the BMP in Unicode 3.1.",
  "image": { "url": "images/blocks/1D100-1D1FF/U+1D11E.svg", "source": "Wikimedia Commons Unicode_data/images", "attribution": "Wikimedia Commons contributors", "type": "svg", "fallback": false },
  "type": "assigned",
  "sources": [{ "name": "UCD UnicodeData.txt", "version": "Unicode 18.0.0", "url": "https://www.unicode.org/Public/18.0.0/ucd/UnicodeData.txt" }]
}
```

### Multi-code-point sequence (flag: United States)
```json
{
  "character": "🇺🇸",
  "code": "U+1F1FA U+1F1F8",
  "sequence": true,
  "codePoints": ["U+1F1FA", "U+1F1F8"],
  "name": "REGIONAL INDICATOR SYMBOL LETTERS U S",
  "aliases": ["flag: United States"],
  "addedOn": "Unicode 6.0",
  "category": { "general": "So", "browsing": "Emoji" },
  "scripts": ["Zsye"],
  "block": "Enclosed Alphanumeric Supplement",
  "detail": "Emoji sequence: regional indicator U (U+1F1FA) + regional indicator S (U+1F1F8), rendered as the United States flag by supporting systems.",
  "image": null,
  "type": "assigned",
  "sources": [{ "name": "UCD UnicodeData.txt", "version": "Unicode 18.0.0", "url": "https://www.unicode.org/Public/18.0.0/ucd/UnicodeData.txt" }]
}
```

### Character without an available image (CJK ideograph)
```json
{
  "character": "𠮟",
  "code": "U+20B9F",
  "name": "CJK UNIFIED IDEOGRAPH-20B9F",
  "addedOn": "Unicode 3.1",
  "category": { "general": "Lo", "browsing": "CJK Ideographs" },
  "scripts": ["Hani"],
  "block": "CJK Unified Ideographs Extension B",
  "detail": "A rare CJK unified ideograph. Glyph coverage varies widely by system font; no reference image acquired yet.",
  "image": null,
  "type": "assigned",
  "sources": [{ "name": "UCD UnicodeData.txt", "version": "Unicode 18.0.0", "url": "https://www.unicode.org/Public/18.0.0/ucd/UnicodeData.txt" }]
}
```

### Unassigned code point (reserved)
```json
{
  "character": null,
  "code": "U+0080",
  "name": null,
  "addedOn": null,
  "category": { "general": "Cn", "browsing": "Unassigned" },
  "detail": null,
  "image": null,
  "type": "reserved",
  "sources": [{ "name": "UCD UnicodeData.txt / Blocks.txt", "version": "Unicode 18.0.0", "url": "https://www.unicode.org/Public/18.0.0/ucd/" }]
}
```

### Private-use character
```json
{
  "character": "",
  "code": "U+E000",
  "name": null,
  "addedOn": null,
  "category": { "general": "Co", "browsing": "Private Use" },
  "detail": "Start of the Private Use Area. Assigned for private/internal use; no standard name or meaning.",
  "image": null,
  "type": "private-use",
  "sources": [{ "name": "UCD UnicodeData.txt", "version": "Unicode 18.0.0", "url": "https://www.unicode.org/Public/18.0.0/ucd/UnicodeData.txt" }]
}
```

### Noncharacter
```json
{
  "character": null,
  "code": "U+FDD0",
  "name": null,
  "addedOn": null,
  "category": { "general": "Cn", "browsing": "Noncharacter" },
  "detail": "A permanent noncharacter code point; reserved for internal use and must never be interchanged.",
  "image": null,
  "type": "noncharacter",
  "sources": [{ "name": "UCD DerivedCoreProperties.txt", "version": "Unicode 18.0.0", "url": "https://www.unicode.org/Public/18.0.0/ucd/DerivedCoreProperties.txt" }]
}
```

### Control character
```json
{
  "character": null,
  "code": "U+0000",
  "name": "NULL",
  "addedOn": "Unicode 1.1",
  "category": { "general": "Cc", "browsing": "Control Characters" },
  "detail": "Null control character (NUL).",
  "image": null,
  "type": "control",
  "sources": [{ "name": "UCD UnicodeData.txt", "version": "Unicode 18.0.0", "url": "https://www.unicode.org/Public/18.0.0/ucd/UnicodeData.txt" }]
}
```

---

## 4. Recommended Directory Structure

```
tools/character-map/                 # new tool page (Phase 2, not this phase)
catalogue/                           # JSON catalogue root
  manifest.json                      # central manifest: files, blocks, versions, counts
  blocks/                            # one JSON file per Unicode block
    0000-007F.json                   # Basic Latin
    0080-00FF.json                   # Latin-1 Supplement
    ...
    10000-1007F.json                 # Aegean Numbers (supplementary plane)
  images/                            # glyph reference images
    blocks/
      0000-007F/
        U+0041.svg
      ...
  index/                             # pre-built search indexes (optional, generated)
    by-code.json
    by-name.json
    by-block.json
scripts/                             # data acquisition & processing scripts (not shipped)
  fetch-ucd.js
  build-catalogue.js
  validate.js
  fetch-images.js
```

Rationale: one file per block keeps individual downloads small (most blocks < 50 KB JSON), enables lazy loading per block, and maps naturally to the code-chart browsing model users expect.

---

## 5. Unicode Block Organization Strategy

- **Primary grouping:** one JSON file per Unicode block (from `Blocks.txt`). Block boundaries are fixed multiples of 16 and never change between versions, so file boundaries are stable.
- **Manifest:** `manifest.json` lists every block file with: block name, start/end code point, file path, record count, assigned count, Unicode version first introduced, and a SHA-256 for integrity.
- **Cross-block browsing:** records also carry `scripts[]` and `category.browsing` tags, so users can browse by script or category independently of block. A single character can appear under multiple browsing categories (e.g. a currency symbol under both "Symbols" and "Currency").
- **Supplementary planes:** plane 1+ blocks get their own files under `blocks/` (e.g. `10000-1007F.json`), named by hex range.
- **Reserved/unassigned:** unassigned and reserved code points within a block are included as minimal records (`type: "reserved"`/`"unassigned"`, `name: null`) so the catalogue is complete per block and gaps are visible. They are excluded from "usable character" views.
- **CJK ideographs:** the very large Han blocks (Extension B–I, ~75k characters) are split into per-block files; each file remains manageable. Consider an optional `cjk/` subdirectory if file size becomes a concern.
- **Browsing categories (independent of block):** Latin Letters, Greek & Coptic, Cyrillic, Arabic, Hebrew, Armenian, Georgian, CJK Ideographs, Hangul, Kana, Mathematical Symbols, Currency Symbols, Arrows, Technical Symbols, Punctuation, Number Forms, Geometric Shapes, Dingbats, Emoji, Historic Scripts, Combining Marks, Control Characters, Private Use, Noncharacters, Symbols & Pictographs.

---

## 6. Image-Reference Acquisition Strategy

**Priority order:**
1. Wikimedia Commons `Data:Unicode_data/images/` — per-code-point SVG/PNG glyph images, community-maintained, CC0/CC-BY-SA. Best coverage for common and historic scripts. Attribution stored in `image.attribution`.
2. Rebuild from free fonts (Google Noto, SIL OFL) using a headless browser/canvas render — for code points lacking a Commons image, especially historic/obscure glyphs. Noto covers the full Unicode repertoire.
3. Fallback: a generic placeholder SVG showing "U+XXXX" (no glyph) when no image exists; `image.fallback = true`.

**Process:**
- Map each record's code point to `U+XXXX.svg` (lowercase hex) per the Commons `000.tab` pattern.
- Download SVGs for all assigned characters in scope; record `source: "Wikimedia Commons"`, `attribution` per file license.
- For missing images, render via Noto fonts at a fixed size (e.g. 64×64) and store locally under `images/blocks/<block>/U+XXXX.svg`, source `Noto Fonts`, no attribution beyond font license notice in repo.
- Do NOT bundle images extracted from Unicode code-chart PDFs (proprietary fonts).
- Store images locally (relative paths) for offline capability and GitHub Pages compatibility. External URLs only as a secondary fallback.
- Image naming: `images/blocks/<hex-start>-<hex-end>/U+<codepoint>.svg`. Multi-code-point sequences use `U+<cp1>-<cp2>.svg`.

**Licensing:** include an `ATTRIBUTION.md` or per-image credit file; verify each image's license before bundling.

---

## 7. Data Acquisition & Processing Workflow

Reproducible, script-driven (Node.js, no build step required at runtime):

1. **Pin version:** set `TARGET_VERSION=18.0.0`.
2. **Fetch UCD files:** download `UnicodeData.txt`, `Blocks.txt`, `DerivedAge.txt`, `Scripts.txt`, `ScriptExtensions.txt`, `DerivedGeneralCategory.txt`, `DerivedCoreProperties.txt` from `https://www.unicode.org/Public/18.0.0/ucd/`.
3. **Parse:** `UnicodeData.txt` → one record per assigned code point (fields: code point, name, general category, etc.). Derive `type` (assigned/control/private-use/noncharacter/deprecated) from category + `DerivedCoreProperties.txt`.
4. **Enrich:** join `DerivedAge.txt` (addedOn), `Blocks.txt` (block), `Scripts.txt` (scripts), `NamesList.txt` (aliases/annotations).
5. **Include gaps:** iterate each block's full range; emit minimal records for unassigned/reserved code points (`type`, `name: null`).
6. **Generate images map:** match code points to local/Commons image files; mark missing.
7. **Write per-block JSON:** stream-write one file per block under `catalogue/blocks/`.
8. **Generate manifest:** `catalogue/manifest.json` with block inventory, counts, versions, hashes.
9. **Validate:** JSON validity, required fields, `U+XXXX` code format, no duplicate code points, `type` consistency, image paths exist.
10. **Update:** to move to a new Unicode version, re-run steps 2–9 against the new versioned directory and diff manifests to detect changed/new characters.

No manual fabrication of thousands of records; every field traces to a source file.

---

## 8. Search & Filtering Architecture

**Goal:** efficient search without loading the entire catalogue into memory.

- **Manifest-first:** load `manifest.json` (~tens of KB) to discover block files and their metadata (name, range, counts).
- **Per-block lazy loading:** fetch only the block file(s) matching the user's filter (e.g. a selected block, or all blocks when searching across the catalogue). Results are merged client-side.
- **Indexes (optional, generated):** `index/by-code.json` (code → block file), `index/by-name.json` (name token → list of codes), `index/by-block.json`. Small enough to load up front; used to route queries to the right block file(s).
- **Supported lookups/filters:**
  - Character lookup (paste a character → find its record)
  - Official name / alternative name search (substring, case-insensitive)
  - Code point lookup (`U+XXXX` or `XXXX`)
  - Hexadecimal range lookup
  - Category filtering (general category and/or browsing category)
  - Block filtering
  - Script filtering
  - Unicode version filtering (`addedOn`)
- **Search UI flow (Phase 2):** user types → query index → fetch matching block files → render results. Debounce input; show "loading" state; cache fetched blocks in `sessionStorage`.

---

## 9. Storage Size Estimates (Unicode 18.0.0)

| Item | Estimate | Basis |
|---|---|---|
| Named characters (graphic + format) | 172,808 | Unicode 18.0.0 stats |
| Total records (incl. unassigned/reserved per block) | ~295,000 | All designated + reserved within defined blocks (per 16.0 model: 294,645 designated) |
| JSON files | ~346 | One per block (17.0 block count) |
| JSON per record | ~300–500 bytes | With sources, image ref, scripts |
| Total JSON | ~90–150 MB uncompressed | Upper bound; compresses well (~20–40 MB gzipped) |
| Images (SVG per assigned char) | ~170k files | One per named character |
| Image storage | highly variable | SVG ~1–5 KB each → ~170–850 MB; consider on-demand/external |
| Initial page load | manifest + index only | < 200 KB; block JSON fetched lazily |
| GitHub repo size | tens of MB (text) + images | Images may exceed practical Git limits; consider external image host or LFS |

**Recommendation:** keep catalogue JSON in the repo; store images externally (Wikimedia Commons URLs) or generate on demand, to keep the repo cloneable. If bundling images, use Git LFS or split images into a separate repo/release.

---

## 10. Performance Considerations

- Lazy-load per-block JSON; never load all blocks at once.
- Cache fetched block files in `sessionStorage` keyed by block range.
- Use `manifest.json` to avoid scanning files.
- Debounce search input (250 ms).
- Render results in batches (virtual scrolling if the result list is long).
- Offline-capable: manifest + indexes cached via service worker or `sessionStorage`; block files fetched on demand and cached.
- GitHub Pages compatible: static file serving only, no backend, no build step.
- Correct Unicode handling: JS strings are UTF-16; supplementary-plane characters (e.g. U+10000) are surrogate pairs — handle `.codePointAt()` / `String.fromCodePoint()` and grapheme awareness for multi-code-point sequences.
- Responsive: catalogue architecture is data-driven; UI (Phase 2) adapts to screen size.

---

## 11. Known Limitations & Potential Issues

1. **Image licensing:** Unicode code-chart PDFs use proprietary fonts — images extracted from them cannot be redistributed. Must use Wikimedia Commons (attribution required) or render from free fonts (Noto). Verify each image license.
2. **Image volume:** ~170k potential images is impractical to bundle in a Git repo. Start with images for high-priority blocks only; use null image + fallback elsewhere.
3. **Supplementary-plane handling:** JavaScript UTF-16 surrogate pairs must be handled correctly when computing/displaying code points and sequences.
4. **NamesList.txt not machine-parsable:** per its header, it is for human readability; aliases should be cross-checked or sourced from `UnicodeData.txt` field 10/11 (alternate names) where available rather than parsed from NamesList.
5. **Deprecated characters:** UCD marks some characters deprecated; catalogue must flag them without removing them.
6. **CJK size:** Han extensions contain tens of thousands of ideographs; per-block files remain large but manageable; consider on-demand loading.
7. **GitHub Pages file limits:** no hard file-count limit, but very large repos are slow to clone. External image storage recommended.
8. **Version pinning:** catalogue is tied to one UCD version; upgrades require re-running the processing workflow and diffing.

---

## 12. Step-by-Step Implementation Roadmap

### Phase 1 (this document) — complete
- Research data sources, design schema, directory structure, block strategy, image strategy, workflow, search architecture, size estimates, limitations.

### Phase 2 — Processing scripts
1. Create `scripts/fetch-ucd.js` to download UCD files for Unicode 18.0.0.
2. Create `scripts/build-catalogue.js` to parse UCD, enrich with age/scripts/blocks, emit per-block JSON + manifest.
3. Create `scripts/validate.js` to validate JSON schema, code format, duplicates, and image paths.
4. Run workflow; inspect output for a few sample blocks.

### Phase 3 — Image acquisition
5. Map code points to Wikimedia Commons `Unicode_data/images` SVGs; download priority blocks.
6. Create `scripts/fetch-images.js`; render missing glyphs from Noto fonts as fallback.
7. Add attribution file.

### Phase 4 — Search index
8. Generate `index/by-code.json`, `index/by-name.json`, `index/by-block.json` from the catalogue.
9. Prototype the lazy-loading search routing in plain JS.

### Phase 5 — UI (Character Map tool)
10. Create `tools/character-map.html` (plain HTML/CSS/JS, registered in `tools.json`).
11. Two-frame display: character frame (system render) + image frame (reference).
12. Browse by block/script/category/version; search with lazy-loaded block files.
13. Register tool in `tools.json`; verify offline/GitHub Pages behavior.

### Ongoing
- Re-run workflow for each new Unicode version; diff manifest to detect new/changed characters.
