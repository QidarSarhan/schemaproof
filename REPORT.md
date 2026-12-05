# SchemaProof site v3

The English and Arabic pages use a near-black canvas, lime additions, red removals, and a full-width contract diff. The diff shows the renamed property from the bundled orders fixtures. A recorded finding, its client references, and the suggested fix sit directly beneath it. Diff gutters and a connected sequence of pull-request blocks carry the code review layout through the workflow, adapters, installation, evidence, and limits. English uses system monospace. Arabic uses a system Arabic-capable stack, with English code and output isolated left-to-right. At widths up to 560 px, the before and after panes stack in that order.

## Contrast

Computed using WCAG sRGB relative luminance and the contrast formula (lighter + 0.05) / (darker + 0.05). The AA threshold for normal text is 4.50:1.

| Surface | Body `#f0f4ed` | Muted `#b4bfb0` | Link `#e6ffb0` |
| --- | ---: | ---: | ---: |
| canvas `#080a07` | 17.85:1 | 10.43:1 | 18.26:1 |
| panel `#171c15` | 15.55:1 | 9.08:1 | 15.90:1 |
| terminal `#10140f` | 16.71:1 | 9.76:1 | 17.09:1 |

Removed diff text on its red surface measures **8.64:1**, added diff text on its green surface **11.65:1**, dark button text on lime **14.95:1**, and the highlighted finding heading on the terminal surface **9.28:1**.

## Sibling comparison

HSL hue and lightness were calculated from each page’s canvas token. The second Archwright value is the alternate endpoint specified by the brief. SchemaProof differs from every listed sibling in both numeric attributes and hero composition.

| Product | Canvas | Hue | Lightness | Hero layout | Source |
| --- | --- | ---: | ---: | --- | --- |
| SchemaProof | `#080a07` | 100.00° | 3.33% | Full-width side-by-side contract diff | Implemented |
| Archwright | `#0b3a8f` | 218.64° | 30.20% | Blueprint drawing sheet with horizontal pipeline | v3 HTML and brief |
| Archwright (dark end) | `#0a2f73` | 218.86° | 24.51% | Blueprint drawing sheet with horizontal pipeline | v3 brief |
| MaskKeep | `#190c16` | 313.85° | 7.25% | Centered redaction headline with stacked panels | v3 HTML and brief |
| MENA PayOps | `#f4ecd8` | 42.86° | 90.20% | Arabic-first ledger table | v3 HTML and brief |
| SheetMorph | `#fbf7f2` | 33.33° | 96.67% | Live morphing spreadsheet table | v3 HTML and brief |
| LockShield | `#080c18` | 225.00° | 6.27% | Copy beside terminal | Approved v2 HTML |

## Content and behavior checks

- Both pages contain the **32-line** recorded transcript from `Products/schemaproof/docs/demo/schemaproof-output.txt`. The displayed excerpt uses the recorded SS-09 finding and final summary, and the before and after property excerpts were checked against `examples/v1/openapi.json` and `examples/v2/openapi.json`. The snapshot reports **5 breaking, 0 warnings, 0 info**.
- The **13 rules**, **1 standard-library script**, and **0 runtime dependencies** match `product.json`. A source count across the **8 Python test modules** found **144** test methods.
- Installation content carries forward the v2 steps and `QidarSarhan` placeholder. The plugin and skills CLI command strings match the product README.
- In each locale, all **23 IDs** are unique and all local fragment and ARIA ID references resolve. The **8 install tabs** passed JavaScript checks for click, Home, End, arrow direction, wraparound, focus, and a single selected tab and visible panel. Those checks used a simulated DOM.
- Both pages include **2 hreflang alternates**, canonical placeholders, inline favicon data, Open Graph metadata, and parseable SoftwareSourceCode JSON-LD. The social card is **1200 × 630**. All **7 v2 file** SHA-256 hashes match their pre-edit values.

## Verification limits

The local Python launcher reported that no interpreter was installed, so the demo and product tests could not be rerun. Headless Chrome exited before rendering in the workspace environment, so visual layout and real-browser keyboard behavior remain unverified.
