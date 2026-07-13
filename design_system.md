# Design System: Minerva

This document defines the foundational design system for the AutomatedJobApplier (Career OS) application, codenamed "Minerva."

## Core Principles

- **Professional Focus:** The UI must feel like a professional operating system for career management — not a consumer-grade AI tool.
- **Calm & Productive:** The design reduces cognitive load, promotes focus, and facilitates a state of flow.
- **Speed & Precision:** Interactions are fast, responsive, and predictable. Every element has a clear purpose.
- **Minimalism:** Clarity and function are prioritized over decoration. No trends that don't serve the user's goals.

## Color System

The palette is designed for low-contrast, comfortable long-term use in both environments.

### Light Theme

| Token         | Hex       | Usage                              |
|---------------|-----------|------------------------------------|
| `background`  | `#F8F7F4` | Main app background (warm canvas)  |
| `surface`     | `#FFFFFF` | Elevated surfaces (panels, cards)  |
| `border`      | `#E8E6E1` | Borders and dividers               |
| `text-primary`| `#1D1D1D` | Primary content and headings       |
| `text-secondary`| `#666666`| Secondary text, hints, disabled    |
| `accent`      | `#8B7355` | Primary actions, focus states      |
| `success`     | `#3F5D45` | Confirmations, positive outcomes   |
| `warning`     | `#9A6A2A` | Non-critical alerts                |
| `error`       | `#A84A44` | Critical errors, destructive       |

### Dark Theme

| Token         | Hex       | Usage                              |
|---------------|-----------|------------------------------------|
| `background`  | `#111111` | Main app background                |
| `surface`     | `#171717` | Primary surfaces (panels, content) |
| `card`        | `#1C1C1C` | Elevated surfaces for cards        |
| `border`      | `#2A2A2A` | Borders and dividers               |
| `text-primary`| `#F2F2F2` | Primary content and headings       |
| `text-secondary`| `#9A9A9A`| Secondary text, hints, disabled    |
| `accent`      | `#A08A6A` | Primary actions, focus states      |
| `success`     | `#5E8A63` | Confirmations, positive outcomes   |
| `warning`     | `#B88A4A` | Non-critical alerts                |
| `error`       | `#C46A63` | Critical errors, destructive       |

## Typography

- **Primary Font:** Geist Sans (display and body text)
- **Monospace Font:** Geist Mono (code and data)
- **Scale:** Uses a compact, utility-driven scale built into Tailwind CSS (text-xs through text-2xl). No oversized marketing typography.
- **Weights:** Regular (400) for body, Medium (500) for emphasized text, Semibold (600) for headings.
- **Line Height:** Comfortable reading with `leading-relaxed` for long-form content.

## Layout

- **Grid System:** 12-column responsive grid via Tailwind's grid utilities.
- **Breakpoints:** Standard Tailwind breakpoints (sm: 640px, md: 768px, lg: 1024px, xl: 1280px, 2xl: 1440px).
- **Max Width:** Container is capped at 1440px, content area at 1280px.
- **Spacing Scale:** Uses Tailwind's default spacing scale (4px base unit).

## Navigation

- **Sidebar-based navigation** with collapsible behavior.
- **Items:** Dashboard, Resume, Jobs, Applications, Interview Prep, Analytics, Settings.
- **Active state:** Indicated with `bg-secondary` and primary-colored left border.

## Component Design

- All components are built with Tailwind CSS utility classes.
- Variant-based components use a simple mapping pattern (no external variant library).
- Animations use `transition-all duration-150` (150ms) for interactive elements and `transition-all duration-200` (200ms) for layout changes.
- No glow, floating, or decorative effects.

## Accessibility

- All interactive elements are keyboard-accessible with visible focus rings.
- Focus ring uses `ring-2 ring-ring ring-offset-2`.
- Color contrast exceeds WCAG AA standards.
- Semantic HTML is used throughout.

## Performance

- Components are tree-shakable via direct imports from `@/components/ui/`.
- Charts use `next/dynamic` for lazy loading.
- No unnecessary re-renders; minimal state is lifted to the page level.
