# Component Inventory

This document inventories all UI components in the Minerva design system.

## Primitive Components

All located in `src/components/ui/`.

### Button (`button.tsx`)

A versatile action button with multiple variants and sizes.

- **Variants:** `primary`, `secondary`, `destructive`, `outline`, `ghost`, `link`
- **Sizes:** `sm`, `md`, `lg`, `icon`
- **States:** default, hover, focus-visible, disabled
- **Animation:** `transition-colors duration-150`

```tsx
<Button variant="primary" size="md" onClick={handleClick}>
  Click Me
</Button>
```

### Card (`card.tsx`)

A container for grouping related content.

- **Variants:** `default` (bg-card + border), `outline` (transparent + border), `elevated` (bg-card + border + shadow)
- **Sub-components:** `CardHeader`, `CardTitle`, `CardDescription`, `CardContent`, `CardFooter`

### Badge (`badge.tsx`)

A small label for status, tags, and categorical indicators.

- **Variants:** `default`, `secondary`, `success`, `warning`, `error`, `outline`

### Input (`input.tsx`)

A styled text input with error state support.

- **States:** default, focus-visible, disabled, error
- **Error display:** Shows error text below the input when `error` prop is provided.

### Textarea (`textarea.tsx`)

A styled multi-line text input with error state support.

### Select (`select.tsx`)

A dropdown select with error state and placeholder support.

### Dialog (`dialog.tsx`)

A modal overlay for focused interactions.

- **Sub-components:** `DialogFooter`
- **Features:** Backdrop blur, close button, keyboard dismiss (on backdrop click)

### Tabs (`tabs.tsx`)

A tab navigation component for segmenting content.

- **Variants:** `line` (underlined active tab), `pill` (filled active tab)
- **Usage:** `Tabs` for navigation, `TabContent` for panel visibility

### EmptyState (`empty-state.tsx`)

A placeholder for when no data is available.

- **Props:** `icon` (LucideIcon), `title`, `description`, `action` (optional button with label + onClick)

### LoadingSkeleton (`loading-skeleton.tsx`)

A skeleton placeholder for loading states.

- **Variants:** `text` (multiple lines), `card` (card skeleton), `circle` (avatar + text), `table-row` (table row skeleton)
- **Customization:** `lines` prop for text variant

### ScoreGauge (`score-gauge.tsx`)

A circular SVG gauge for displaying scores.

- **Sizes:** `sm` (80px), `md` (120px), `lg` (160px)
- **Color logic:** >= 80 success, >= 50 warning, < 50 error
- **Clipping:** Score is clamped to 0-maxScore range

### SkillsMatrix (`skills-matrix.tsx`)

A two-column grid showing matched and missing skills.

- **Props:** `matched` (string[]), `missing` (string[])
- **Styling:** Matched shows success color, missing shows error color

### KanbanCard (`kanban-card.tsx`)

A draggable card for the Kanban board.

- **Features:** Drag handle via dnd-kit, ATS score display, hover shadow effect

### KanbanColumn (`kanban-column.tsx`)

A droppable column for the Kanban board.

- **Features:** dnd-kit droppable, title with count badge, color-coded left border
- **Column colors:** saved=blue, applied=yellow, screening=orange, interview=purple, offer=green, rejected=red

### Sidebar (`sidebar.tsx`)

The main navigation panel.

- **Features:** Collapsible (64px → 256px), icon + label per item, active state highlighting
- **Items:** Dashboard, Resume, Jobs, Applications, Interviews, Analytics, Settings
- **Animation:** `transition-all duration-200`

### Header (`header.tsx`)

The top navigation bar.

- **Features:** Theme toggle (sun/moon icon), user avatar placeholder
- **Animation:** `transition-all` for theme icon rotation

### ThemeProvider (`theme-provider.tsx`)

Wraps the application with `next-themes` for theme switching.

## Layout Patterns

All pages use Tailwind's responsive grid utilities for layout:
- `grid grid-cols-1 lg:grid-cols-3` for three-panel layouts
- `grid grid-cols-1 lg:grid-cols-2` for split layouts
- `grid grid-cols-4 gap-4` for stat cards
- `flex gap-4 overflow-x-auto` for horizontal scrollable containers (Kanban)
