---
name: frontend-design
description: Redesign a Vue 3 application's UI into a modern SaaS-style interface with a vertical left sidebar instead of a top nav bar, consistent spacing, clean card layouts, and a polished professional look. Use when asked to redesign, restyle, modernize, or polish the UI, add a sidebar, or apply a SaaS aesthetic.
---

# Frontend Design: Modern SaaS Interface for Vue 3

Turn an existing Vue 3 app into a cohesive SaaS-style UI. This is a visual change only: never alter data loading, API calls, routing paths, or business logic.

## Workflow

1. **Audit.** Read the app shell (`App.vue`), the shared styles, and 2-3 representative views. List hardcoded colors, spacing values, and duplicated card/table/button styles.
2. **Define tokens.** Put CSS variables in one `:root` block in the shell (see Tokens). All views consume tokens; no new hardcoded colors or one-off pixel values.
3. **Build the shell.** Replace the top nav with the sidebar layout (see Layout).
4. **Unify shared components.** Define page header, card, stat card, table, badge, button, and form control styles once (global in the shell), then delete per-view duplicates.
5. **Migrate views one at a time.** Swap hardcoded values for tokens. Keep markup and logic intact.
6. **Verify.** Run the checklist at the end, in every language the app supports.

If the project has a `.vue` delegation rule (for example in `CLAUDE.md`), follow it for every `.vue` edit.

## Tokens

Define once in the shell stylesheet. Adapt the palette to the project's design system if it has one; the values below match a slate/gray system.

```css
:root {
  /* Color */
  --color-bg: #f8fafc;
  --color-surface: #ffffff;
  --color-border: #e2e8f0;
  --color-text: #0f172a;
  --color-text-muted: #64748b;
  --color-sidebar-bg: #0f172a;
  --color-sidebar-text: #cbd5e1;
  --color-sidebar-active: #1e293b;
  --color-accent: #2563eb;
  --color-success: #16a34a;
  --color-info: #2563eb;
  --color-warning: #ca8a04;
  --color-danger: #dc2626;

  /* Spacing scale (use only these) */
  --space-1: 4px;  --space-2: 8px;  --space-3: 12px;
  --space-4: 16px; --space-6: 24px; --space-8: 32px;

  /* Shape and depth */
  --radius-sm: 6px; --radius-md: 10px;
  --shadow-card: 0 1px 2px rgba(15, 23, 42, 0.06);
  --shadow-raised: 0 4px 12px rgba(15, 23, 42, 0.08);

  /* Layout */
  --sidebar-width: 240px;
  --sidebar-width-collapsed: 72px;
}
```

Typography: system font stack; page title 24px/600, card title 16px/600, body 14px, labels and table headers 12px uppercase with letter spacing, muted color. Use at most one accent color; status colors only for status.

## Layout

- **Sidebar:** fixed, full height, `var(--sidebar-width)` wide, dark surface. Top: logo and product name. Middle: nav links as a vertical list (icon optional, label required, 40px rows, `--radius-sm`, clear hover and active states using `router-link-active`). Bottom: language switcher and profile menu.
- **Main area:** `margin-left: var(--sidebar-width)`, background `--color-bg`. Content in a centered container (max about 1280px) with `--space-6` to `--space-8` padding. The shared filter bar sits in a slim bar at the top of the main area, not inside the sidebar.
- **Responsive:** below about 900px the sidebar collapses to icon-width or becomes an off-canvas drawer toggled by a menu button; content takes the full width. Nothing may overflow horizontally.
- Keep every existing route reachable from the sidebar, including newly added ones.

## Component patterns

- **Page header:** title, one-line muted description, optional right-aligned actions; `--space-6` below.
- **Card:** `--color-surface`, 1px `--color-border`, `--radius-md`, `--shadow-card`, `--space-6` padding. Card header row with title left and actions right. Cards never nest more than one level.
- **Stat card:** muted uppercase label, large 28px/600 value, optional small delta in a status color. Lay out with CSS Grid (`repeat(auto-fit, minmax(220px, 1fr))`) and `--space-4` gaps.
- **Table:** full width inside a card, no outer border, 12px uppercase muted headers, 1px row dividers, `--space-3` x `--space-4` cell padding, subtle row hover, right-align numbers, horizontal scroll wrapper on small screens.
- **Badge:** small pill, tinted background with matching darker text per status color.
- **Buttons:** primary (accent fill), secondary (border only), 36px height, `--radius-sm`, visible focus ring, disabled state.
- **Form controls:** consistent height and border with the buttons; labels above inputs.
- **States:** every data view keeps loading, error, and empty states, styled consistently.

## Rules

- Scoped styles in components; shared, reusable classes and tokens live in the shell.
- No emojis anywhere in the UI. Use text or inline SVG for icons.
- Consistent spacing: only the scale above. Same card padding, same gap between cards, same page margins on every view.
- Do not change props, emits, API calls, filters, i18n keys, or route paths. Do not change data or backend code.
- Keep accessible contrast (text on surfaces at least 4.5:1), visible focus styles, and real `<nav>`, `<main>`, `<button>` elements.
- Charts stay custom SVG; recolor them with tokens rather than replacing them.
- Do not add UI libraries or fonts that need network access unless the user asks.
- Public repo: do not commit credentials, internal URLs, or lockfile or registry changes.

## Verification checklist

- [ ] Sidebar visible on every route; active link highlighted; every route reachable
- [ ] No top nav remains; no horizontal scroll at 1440px, 1024px, and 768px
- [ ] No hardcoded hex colors or off-scale spacing left in migrated views (grep for them)
- [ ] Cards, tables, stat cards, and page headers look identical across views
- [ ] Loading, error, and empty states still render
- [ ] Filters, modals, language switch, and profile menu still work
- [ ] Long text in other languages (for example Japanese) does not break the sidebar or cards
- [ ] No browser console errors; the production build succeeds
