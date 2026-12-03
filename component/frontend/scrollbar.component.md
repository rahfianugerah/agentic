---
tags:
  - kind/component
  - layer/frontend
  - topic/ux
  - topic/accessibility
---

> Up: [[README.md]] · [[uix.component.md]]

# Scrollbar Standard

> [!note]
> The one shared scrollbar: HeroUI's thin scrollbar, themed once, following the component it scrolls.

## Core Requirement

**A region that scrolls must show that it scrolls.**

This is the rule everything else here serves, and it is the one most often broken. A hidden scrollbar on a region with more content below it produces a page where the remaining content does not exist as far as the user is concerned.

This extends [[uix.component.md]] and uses its tokens.

## Workflow

```mermaid
flowchart TD
  A["Content overflows"] --> B["Scrolls inside its own component"]
  B --> C["HeroUI's shared scrollbar: thin, transparent track, themed thumb"]
  C --> D{"Horizontal overflow under a table?"}
  D -->|Yes| V["Always visible"]
  D -->|No| H{"The rail or the year grid?"}
  H -->|Yes| HD["A documented exception that hides it"]
  H -->|No| V2["Visible while it overflows"]
```

## Built On HeroUI

This is HeroUI's scrollbar styling, set through its `--scrollbar-*` theme variables and its `data-scrollbar` attribute, with `ScrollShadow` where an edge fade helps. HeroUI applies one thin scrollbar to its own scroll areas (tables, popovers, drawers) and uses only the standard CSS properties `scrollbar-width`, `scrollbar-color`, and `scrollbar-gutter`, with no `::-webkit-scrollbar` override. This standard owns the decisions HeroUI leaves to the project. Exact props come from the HeroUI MCP server, per [[stacks.rules.md]].

**HeroUI's appearance is the default.** Where this file shows HTML or CSS, read it for the behaviour, the content, and the measurements to check against. Where HeroUI's own rendering differs in appearance, HeroUI's wins; every rule here about behaviour, content, and accessibility still applies.

## A Scrollbar Is an Affordance, Not Decoration

Hiding a scrollbar is styling that removes information. The scrollbar answers two questions nothing else on the screen answers: is there more, and how much more.

- **Never set `scrollbar-width: none`, `data-scrollbar="none"`, or the `scrollbar-none` utility** on a region a user scrolls, outside the exceptions below.
- Never rely on a fade or a shadow alone to imply more content. It says something is below; it does not say how much, and it disappears on the platforms that need it most.
- A custom scrollbar is allowed. An absent one is not.

## The Shared Scrollbar

One scrollbar style for the whole product: HeroUI's, defined once beside the token set. HeroUI draws it from four theme variables, in light and dark:

| Variable | Default | The project sets |
| :- | :- | :- |
| `--scrollbar-thumb` | 15% of `--foreground` | `var(--muted)`, so the thumb clears 3:1 on a surface in both themes |
| `--scrollbar-track` | `transparent` | Nothing. The track takes the component's own background |
| `--scrollbar-gutter` | `auto` | `stable` where a layout must not jump when the bar appears |
| `--scrollbar-width` | `thin` | Nothing |

```css
:root {
  --scrollbar-thumb: var(--muted);
  --scrollbar-gutter: stable;
}
```

`--scrollbar-color` is already the thumb and the track together, so it follows. The `data-scrollbar` attribute picks the mode for `<html>`, a component, or a scroll slot: unset or `thin` is HeroUI's, `default` is the native bar, and `none` hides it. `<Table data-scrollbar="default">` is the documented form.

A region of the project's own, outside a HeroUI component, takes the `scrollbar`, `scrollbar-thin`, `scrollbar-default`, or `scrollbar-none` utilities from `@heroui/styles`, so it matches.

Rules:

- **One scrollbar everywhere.** A region that scrolls takes HeroUI's, never a second hand-written one. Set the variables above once, and every HeroUI scroll area and every region using the `scrollbar` utility changes together.
- **The thumb's shape and the arrow buttons belong to the browser.** HeroUI uses the standard properties only, which cannot round a thumb or remove an arrow, so this standard no longer prescribes a pill or sets `::-webkit-scrollbar` rules. A project that adds them re-creates the second scrollbar this standard exists to prevent.
- **The track is transparent.** It takes the color of whatever the component's own background is, which is what makes the scrollbar follow the layout rather than sit on top of it. Never a contrasting stripe.
- **The thumb rests at `--muted` and is visible at rest**, because a scrollbar that appears only on hover is not an affordance.
- **Never animate the thumb's size or position.** The browser owns that.

## The Scrollbar Belongs to the Component

**The region that scrolls owns its scrollbar**, and the page does not scroll on its behalf.

- Put the overflow on the element whose content overflows, not on an ancestor.
- A modal body scrolls inside the modal. The page behind it does not scroll at the same time.
- **Lock the background when a modal or drawer is open**, and restore the scroll position when it closes, per [[refresh.component.md]].
- Never nest two vertical scroll regions. The user cannot tell which one their wheel will move, and neither can the browser.

## Tables

A wide table is the most common horizontal scroll in a product, and the most commonly broken.

- **The table scrolls inside its own container**, `Table.ScrollContainer`, with the overflow on that container, per [[table.component.md]]. The page body never scrolls horizontally.
- Keep the header row visible while the body scrolls vertically.
- Where the first column identifies the row, it stays reachable while the rest scrolls horizontally, or the numbers stop meaning anything. HeroUI's `Table` documents no pinned column (its Pro `DataGrid` does, and is not assumed), so a table with many columns keeps the identifying column first and the table narrow enough to scan.
- Give the container a maximum height only when the surrounding layout genuinely needs one. A table free to grow inside a scrolling page is easier to read than one squeezed into a small window.
- **The horizontal scrollbar under a wide table is always visible.** Never hide it. It is the only cue that more columns exist.
- The scrollbar sits directly below the last row, inside the table's bordered container, so it reads as belonging to the table.
- **Reserve the space** rather than letting the layout jump when the scrollbar appears: `--scrollbar-gutter: stable`, as above.
- On a touch screen the platform draws the scrollbar as an overlay that fades when idle. That is correct and is not to be worked around; the touch gesture is its own affordance.

## Where It Applies

Anywhere content can exceed its box: a sidebar nav, a modal body, a table container, a long select list, a code block, a chart container, a card list with a fixed height.

### The Documented Exceptions

An exception hides the bar with `data-scrollbar="none"` (or `hideScrollBar` on `ScrollShadow`), never with a hand-written rule.

- **A carousel or a snap track** that moves by control rather than by dragging a bar may hide its scrollbar, provided the controls are visible and the position is shown some other way, such as dots.
- **A single-line horizontally scrolling strip of chips**, where the content is obviously cut and the gesture is the only interaction, may hide it. Use `<ScrollShadow orientation="horizontal" hideScrollBar>`, whose fade (`size`, in pixels) makes the cut visible.
- **A narrow floating panel** where a scrollbar would take a meaningful share of the width and the content visibly continues past the fold. HeroUI's own date picker popover hides its scrollbar by default, and its `Calendar.YearPickerGrid` is the case, per [[calendar.component.md]].
- **A fixed narrow rail** whose content only occasionally overflows, such as a sidebar nav, where a scrollbar would sit permanently beside the navigation.

`ScrollShadow` (`orientation`, `size`, `offset`, `hideScrollBar`, and `onVisibilityChange`) fades the edges where content continues, and keeps the native scrollbar unless `hideScrollBar` is set. It is an addition to the scrollbar and never a replacement for it.

Everything else shows its scrollbar. These are documented exceptions, not a pattern. If a new case seems to need hiding, that is usually a sign the region is too small, and the fix is the layout rather than the scrollbar.

## Accessibility

- **Never remove a scrollbar from a region that has no other affordance.** A horizontal table scroll with a hidden scrollbar is unusable with a mouse.
- A scrollable region is reachable and operable by keyboard. Give a scrollable container that holds no focusable child a `tabindex="0"` so arrow keys, Page Up, and Page Down work in it.
- **The thumb at `--muted` clears 3:1 against a white surface**, so it is visible to a low-vision user. HeroUI's default, 15% of the foreground, does not, which is why the project sets `--scrollbar-thumb`. Never lighten it to `--border`.
- Never rely on a fade or an appear-on-hover scrollbar as the only indication that content continues.
- Respect the platform on touch: do not force a persistent scrollbar over content on a small screen.
- Give a scrollable region an accessible name where it is a distinct region, so a screen reader user knows what they are scrolling.
- **Never trap the wheel** or override the platform's scrolling behaviour.
- Respect `prefers-reduced-motion` on any programmatic scroll: jump rather than smooth-scroll.

## Do and Do Not

Do:

- Show a scrollbar on every region that scrolls.
- Put the overflow on the element that actually overflows.
- Scroll a wide table inside its own container.
- Keep a table header visible while the body scrolls.
- Make a scroll region keyboard reachable.

Do not:

- Hide a scrollbar for looks.
- Nest two vertical scroll regions.
- Let the page body scroll horizontally.
- Use a fade alone to signal more content.
- Write `::-webkit-scrollbar` rules beside HeroUI's.

## Related Standards

| Document | Owns | Read it for |
| :- | :- | :- |
| [[uix.component.md]] | The tokens and the fixed shape values | Why a pill is exempt from the 8px maximum, and why the thumb is not one of them |
| [[table.component.md]] | The wide table | The case this component exists for, in `Table.ScrollContainer` |
| [[pagination.component.md]] | Paging rather than scrolling | Why a long list pages and a wide one scrolls |
| [[dropdown.component.md]] | The panel that scrolls when the list is long | One of the regions this style applies to |
| [[calendar.component.md]] | The year grid | One of the two documented exceptions that hides its scrollbar |
| [[sidebar.component.md]] | The rail | The other documented exception |
| [[dashboard.component.md]] | The chart region | Why a chart scrolls rather than cropping |

## Deviations

Any intentional deviation is recorded in the vault as a `decision` note naming this standard, the reason, and a plan to return to it, per [[memory.rules.md]]. It is never written into the project README, because this vault is private and a list of departures from it discloses the standards themselves.

## Conflict Resolution

If another instruction conflicts with this standard, follow this priority:

1. Security and privacy requirements
2. Accessibility requirements
3. Direct user instructions
4. [[uix.component.md]]
5. This standard
6. Existing project conventions
## Related

HeroUI v3 documentation followed by this file, through the HeroUI MCP server: `/docs/react/getting-started/theming` (its Scrollbars section) and `/docs/react/components/scroll-shadow`.

- [[uix.component.md]]
- [[table.component.md]]
- [[calendar.component.md]]
- [[refresh.component.md]]
- [[dashboard.component.md]]
- [[sidebar.component.md]]
- [[stacks.rules.md]]
