# Theme & Component Tokens

This document catalogues the CSS custom properties (tokens) that define the Minerva design system.

## CSS Custom Properties

Defined in `src/styles/globals.css`. Values are HSL (hue saturation lightness) for dynamic theme switching.

### Light Theme (`:root`)

```css
--background: 40 14% 97%;   /* #F8F7F4 */
--surface: 0 0% 100%;       /* #FFFFFF */
--foreground: 0 0% 11%;     /* #1D1D1D */

--card: 0 0% 100%;          /* #FFFFFF */
--card-foreground: 0 0% 11%;

--primary: 38 27% 43%;      /* #8B7355 */
--primary-foreground: 0 0% 100%;

--secondary: 0 0% 40%;      /* #666666 */
--secondary-foreground: 0 0% 95%;

--muted: 0 0% 40%;
--muted-foreground: 0 0% 50%;

--accent: 38 27% 43%;
--accent-foreground: 0 0% 100%;

--destructive: 3 46% 47%;   /* #A84A44 */
--destructive-foreground: 0 0% 100%;

--success: 132 20% 30%;     /* #3F5D45 */
--warning: 33 58% 38%;      /* #9A6A2A */
--error: 3 46% 47%;         /* #A84A44 */

--border: 45 20% 90%;       /* #E8E6E1 */
--input: 45 20% 90%;
--ring: 38 27% 43%;

--radius: 0.5rem;
```

### Dark Theme (`.dark`)

```css
--background: 0 0% 7%;      /* #111111 */
--surface: 0 0% 9%;         /* #171717 */
--foreground: 0 0% 95%;     /* #F2F2F2 */

--card: 0 0% 11%;           /* #1C1C1C */
--card-foreground: 0 0% 95%;

--primary: 41 24% 52%;      /* #A08A6A */
--primary-foreground: 0 0% 7%;

--secondary: 0 0% 60%;      /* #9A9A9A */
--secondary-foreground: 0 0% 7%;

--muted: 0 0% 60%;
--muted-foreground: 0 0% 50%;

--accent: 41 24% 52%;
--accent-foreground: 0 0% 7%;

--destructive: 4 50% 58%;   /* #C46A63 */
--destructive-foreground: 0 0% 7%;

--success: 128 19% 45%;     /* #5E8A63 */
--warning: 35 48% 50%;      /* #B88A4A */
--error: 4 50% 58%;         /* #C46A63 */

--border: 0 0% 16%;         /* #2A2A2A */
--input: 0 0% 16%;
--ring: 41 24% 52%;
```

## Tailwind CSS Configuration

The `tailwind.config.ts` maps all CSS variables to Tailwind utility classes:

- `bg-background` → `hsl(var(--background))`
- `bg-surface` → `hsl(var(--surface))`
- `text-foreground` → `hsl(var(--foreground))`
- `text-secondary` → `hsl(var(--secondary))`
- `border-border` → `hsl(var(--border))`
- `bg-card` → `hsl(var(--card))`
- `ring-ring` → `hsl(var(--ring))`

## Component Tokens

### Button

```tsx
// Variant classes
primary:   "bg-primary text-primary-foreground hover:bg-primary/90"
secondary: "bg-secondary text-secondary-foreground hover:bg-secondary/80"
outline:   "border border-input bg-background hover:bg-muted/10"
ghost:     "hover:bg-muted/10 hover:text-foreground"
link:      "text-primary underline-offset-4 hover:underline"
destructive: "bg-error text-error-foreground hover:bg-error/90"

// Size classes
sm:   "h-8 px-3 text-xs"
md:   "h-10 px-4 text-sm"
lg:   "h-12 px-6 text-base"
icon: "h-10 w-10"
```

### Card

```tsx
// Variant classes
default:  "bg-card border border-border"
outline:  "border border-border bg-transparent"
elevated: "bg-card border border-border shadow-lg"
```

### Badge

```tsx
default:  "bg-primary/10 text-primary border border-primary/20"
secondary:"bg-secondary/10 text-secondary border border-secondary/20"
success:  "bg-success/10 text-success border border-success/20"
warning:  "bg-warning/10 text-warning border border-warning/20"
error:    "bg-error/10 text-error border border-error/20"
outline:  "border border-border text-secondary"
```

## Animation Tokens

```css
/* Interactive elements */
transition-colors duration-150

/* Layout changes */
transition-all duration-200

/* Skeleton loading */
animate-pulse

/* Accordion (Radix) */
accordion-down: accordion-down 0.2s ease-out
accordion-up: accordion-up 0.2s ease-out
```
