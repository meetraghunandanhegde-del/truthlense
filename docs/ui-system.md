# TruthLens UI & Design System

TruthLens follows a calm, analytical, research-oriented design language designed to communicate evidence and uncertainty clearly without sensationalism.

---

## 1. Color Palette

- **Light Mode (Default)**:
  - Page canvas: `#f7f8fa` (warm off-white)
  - Card surfaces: `#ffffff` with subtle `slate-200` borders
  - Primary typography: `slate-900` / `slate-800`
  - Primary accent: Indigo / Blue (`primary-600` `#2563eb`)
- **Dark Mode** (`class="dark"` via persistent `useTheme` hook):
  - Page canvas: `slate-950`, cards `slate-900`, borders `slate-800`
- **Semantic Verdict Colors (Always paired with text labels & icons)**:
  - `Supported`: Green (`bg-green-100 text-green-800`)
  - `Mostly supported`: Emerald (`bg-emerald-50 text-emerald-700`)
  - `Partially supported`: Amber/Yellow (`bg-yellow-100 text-yellow-800`)
  - `Disputed`: Red (`bg-red-100 text-red-800`)
  - `Opinion`: Violet (`bg-violet-100 text-violet-800`)
  - `Prediction`: Blue (`bg-blue-100 text-blue-700`)
  - `Unverified / Insufficient evidence`: Neutral Gray (`bg-slate-100 text-slate-600`)

---

## 2. Typography & Spacing

- **Font Family**: `Inter` with system sans-serif fallbacks.
- **Spacing**: Tailwind 8px-aligned scale (`p-4`, `p-5`, `p-6`, `gap-4`, `space-y-6`), max workspace container width `max-w-6xl` / `1440px`.
- **Visual Priority on Results**:
  1. Exact Claim Text
  2. Verdict & Importance Badges
  3. Confidence Estimate Meter & Supporting/Contradicting Counts
  4. Plain-Language Explanation
  5. Evidence Snippets & Slide-Over Evidence Drawer

---

## 3. Core Reusable Components

- **Primitives (`src/components/ui/`)**: `Button`, `Badge`, `Card`, `Progress`, `Skeleton`, `Spinner`.
- **Layout (`src/components/layout/`)**: `AppShell`, `Sidebar` (responsive drawer on mobile), `TopBar` (live status dot + persistent theme toggle + help link).
- **Domain Components (`src/components/`)**:
  - `AnalysisSummary` — non-binary overall assessment & breakdown grid
  - `ClaimDistributionChart` — Recharts Pie + horizontal Bar chart with text labels
  - `ClaimCard` — expandable claim card with `aria-expanded`, subtle left border on `high` importance claims, and `"View evidence"` drawer trigger
  - `EvidenceDrawer` — desktop side drawer / mobile full-screen sheet with citation IDs, category badges, retrieved dates, and `Escape` close support
  - `SourcesExplorer` — search, relationship/category filters, sorting, and clickable affected-claim pills
  - `LanguageAnalysisSection` — 12-signal presentation analysis with prominent *"Emotional language does not prove that an article is false"* banner

---

## 4. Accessibility & Print Support

- Keyboard-accessible buttons/links, `aria-expanded` on expandable claim sections, `role="dialog"` + `aria-modal="true"` + `Escape` support on `EvidenceDrawer`.
- `@media (prefers-reduced-motion: reduce)` rule disables transitions/animations for motion-sensitive users.
- `@media print` `.no-print` utility hides navigation chrome and filter toolbars when printing or saving to PDF.
