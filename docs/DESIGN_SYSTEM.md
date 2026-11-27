# RONA Design System (`docs/DESIGN_SYSTEM.md`)

## Philosophy: *Playful Editorial Commerce*
RONA treats every transaction as a human story. Its interface takes inspiration from editorial magazines, Mailchimp's warmth, Shopify's clarity, Amplitude's analytical depth, and Linear's keyboard efficiency—without reusing generic SaaS gradient templates or dark terminal themes.

## Typography
| Role | Font Family | CSS Variable | Usage |
| :--- | :--- | :--- | :--- |
| Editorial Display | `Fraunces` | `--font-editorial` | Landing masthead, section openers, editorial pull-quotes |
| UI & Analytical Prose | `Manrope` | `--font-sans` | Navigation, labels, cards, methodology notes, tables |
| Numerical & Technical | `DM Mono` | `--font-mono` | KPIs (`tabular-nums`), currencies, p-values, SQL, pseudo IDs |

## Color Tokens & WCAG 2.2 AA Contrast Pairing

### Core Surfaces & Text
| Token | Light Mode | Dark Mode | Role |
| :--- | :--- | :--- | :--- |
| `--bg-canvas` | `#FFF9F1` | `#20191E` | Primary warm cream / deep cocoa canvas |
| `--bg-surface` | `#FFFFFF` | `#2C232A` | Elevated panels, tables, chart frames |
| `--bg-secondary` | `#F8EFE7` | `#392D36` | Subtle band contrast, table headers, drawers |
| `--border-hairline` | `#EADFD6` | `#503E49` | `1px` crisp editorial structural borders |
| `--text-primary` | `#382A32` | `#F9EFE8` | Headlines, body, primary tabular numbers |
| `--text-secondary` | `#67595C` | `#CDBFC8` | Captions, axis ticks, provenance metadata |

### Brand & Module Identities
| Module / Brand Role | Pastel Surface | High-Contrast Ink (Light) | High-Contrast Accent (Dark) |
| :--- | :--- | :--- | :--- |
| Brand Primary (Tangerine) | `#F47748` | `#8F2D0B` (text on cream) / `#FFFFFF` (on `#C4481B` button) | `#FF9A73` |
| Brand Secondary (Raspberry) | `#E85C91` | `#8E1F4B` | `#F589B3` |
| Customer Analytics | Peach `#FFCCB4` | `#6E2C12` | `#FFCCB4` |
| Retention & Loyalty | Mint `#B8EBD1` | `#125438` | `#B8EBD1` |
| Sales & Growth | Butter `#FFE39A` | `#5C4305` | `#FFE39A` |
| Marketing & Growth | Blush/Raspberry `#F7BED5` | `#7A1A42` | `#F7BED5` |
| Machine Learning | Lavender `#DCC8FA` | `#432475` | `#DCC8FA` |
| Customer Experience / NLP | Blush Pink `#F7BED5` | `#7A1A42` | `#F7BED5` |
| Logistics & Operations | Pool Blue `#BCE2F3` | `#124863` | `#BCE2F3` |

> **Accessibility Rule**: Pastel fills (`#FFCCB4`, `#B8EBD1`, `#FFE39A`, `#DCC8FA`, `#F7BED5`, `#BCE2F3`) are paired exclusively with dark cocoa/ink text (`>= 7:1` contrast) in light mode, and translucent tinted borders + bright pastel ink in dark mode. Never place white text on pastel fills or rely on color alone without explicit text/icon indicators.

## Anti-AI-Slop Rules
- **No** full-width purple/blue gradient hero with white left headline and right mockup chart.
- **No** decorative glassmorphism (`backdrop-blur`), neon glow shadows, or emoji navigation.
- **No** identical 3-column bento grids on every route—use split panes, detail drawers, dense data tables, and asymmetric editorial layouts suited to the analytical task.
- **No** invented testimonials, fake company logos, or marketing fluff.
- **Every** chart has units, date coverage, provenance badge (`EMPIRICAL` / `SYNTHETIC` / `SIMULATED` / `EXPERIMENTAL` / `STALE` / `UNAVAILABLE`), and an accessible table view toggle.
