---
tags:
  - kind/component
  - layer/frontend
  - topic/state
---

> Up: [[README.md]] · [[uix.component.md]]

# Skeleton Standard

> [!note]
> A grey block shaped like the content about to replace it. The loading state for a component whose layout is already known.

## Core Requirement

A skeleton is the loading state for **a component whose layout is already known**: a table, a list, a card grid, a stat row, a chart panel.

**A component that is loading shows a skeleton in its own place. It never hands the wait up to the page.** The route gate in [[loading.component.md]] holds the entire viewport and exists for exactly one thing, checking the session before the first paint. Using it for a table that is fetching blanks a page the reader could have been reading.

This standard extends [[uix.component.md]] and does not redefine a token.

## Workflow

```mermaid
flowchart TD
  A["A component fetching"] --> B{"Layout known before the data?"}
  B -->|No| SP["Spinner with text"]
  B -->|Yes| C{"First load?"}
  C -->|Yes| SK["HeroUI Skeleton shaped like the content"]
  C -->|No, a refetch or page change| K["Keep the rows on screen, loading drawn over them"]
```

## Built On HeroUI

This is HeroUI's `Skeleton`, a single element with no parts. Its `animationType` is `"shimmer"` (the default), `"pulse"`, or `"none"`, and `--skeleton-animation` sets the default for every skeleton in the app. HeroUI owns the animation and the theme-aware color; this standard owns the decisions HeroUI leaves to the project. Exact props come from the HeroUI MCP server, per [[stacks.rules.md]].

**HeroUI's appearance is the default.** Where this file shows HTML or CSS, read it for the behaviour, the content, and the measurements to check against. Where HeroUI's own rendering differs in appearance, HeroUI's wins; every rule here about behaviour, content, and accessibility still applies.

## When a Skeleton, and When Not

| The wait | Use | Why |
| :- | :- | :- |
| A table, list, card grid, or chart whose layout is known | Skeleton | The final shape is predictable, so the page does not jump when the data lands |
| A section whose result could be one row or forty | Inline loader, per [[loading.component.md]] | A skeleton would promise a layout the app then breaks |
| The session is being checked on first paint | Route gate | Nothing can be drawn yet, and the wrong screen must not flash |
| A form the user just submitted | Button loading | The wait belongs to the control the user pressed |

The test is whether the shape is genuinely known before the data arrives. A table with fixed columns and a known page size passes it. A search result that might return nothing does not.

> [!warning]
> A skeleton that does not match what arrives is worse than a spinner. It states a layout as fact, the reader starts reading the page around it, and then the page reflows underneath them. A spinner promises nothing and is honest when the shape is unknown.

## The Component

```tsx
import { Skeleton } from "@heroui/react";

<Skeleton className="h-3.5 w-3/5 rounded-lg" />
```

- `Skeleton` carries the background and the animation. **The size comes from where it is used**, as a `className` such as `h-3.5 w-3/5`, never from a wrapper component. One component, many shapes.
- **The corner is `rounded-lg`**, which is `8px`, the same as a button or an input, per [[uix.component.md]]. A skeleton stands in for a real box, so it must carry that box's corner exactly or the swap is visible. A skeleton for a mark under about 12px, or an avatar, takes the mark's shape.
- **Do not add a second grey, a second radius, or a second animation.** Set `--skeleton-animation` once in the CSS and leave `animationType` off every skeleton, so every skeleton in a project animates at one speed and two loading regions on one screen never look like two different states. Where one shimmer should pass over a whole grid at once, HeroUI's documented form is the `skeleton--shimmer` class on the parent with `animationType="none"` on each child.

## Per Component

### Table

A table skeleton renders the **real header** and skeleton rows beneath it. The header is already known, so drawing it as grey blocks throws away information the reader could have used.

```tsx
import { Skeleton, Table } from "@heroui/react";

<Table>
  <Table.ScrollContainer>
    <Table.Content aria-label="Loading the client list" className="min-w-[600px]">
      <Table.Header>
        <Table.Column isRowHeader>Name</Table.Column>
        <Table.Column>Team</Table.Column>
        <Table.Column>Status</Table.Column>
      </Table.Header>
      <Table.Body>
        {Array.from({ length: 10 }, (_, i) => (
          <Table.Row key={i} id={i}>
            <Table.Cell><Skeleton className="h-3.5 w-3/5 rounded-lg" /></Table.Cell>
            <Table.Cell><Skeleton className="h-3.5 w-2/5 rounded-lg" /></Table.Cell>
            <Table.Cell><Skeleton className="h-3.5 w-18 rounded-lg" /></Table.Cell>
          </Table.Row>
        ))}
      </Table.Body>
    </Table.Content>
  </Table.ScrollContainer>
</Table>
```

- **Render the number of rows the page size will actually produce**, capped at what the viewport shows. Ten skeleton rows for a page of twenty is fine; forty is animating content nobody can see.
- **Keep the real column widths.** A skeleton table whose columns shift when the data lands has caused the reflow it existed to prevent.
- **Vary the bar widths per column** so the block reads as text, not as a barcode. A name is longer than a status.
- The pager below is hidden or disabled while the skeleton shows, per [[pagination.component.md]]. A pager reading "Page 1 of 0" beside a skeleton is a contradiction the reader has to resolve.
- See [[table.component.md]] for how this state interacts with the empty and error states.

### List and Card Grid

- **One skeleton per card, at the real card size, in the real grid.** A single wide block where a grid will appear is not a skeleton, it is a grey rectangle.
- Render the number of cards one screen holds, not the number the request will return.

### Stat Row and Chart

- **A stat tile skeleton is two bars:** a short one for the label and a taller one for the value. Do not skeleton the whole tile as one block; the tile has internal structure and the reader already knows it.
- **A chart panel skeletons its plot area only.** The title and the axis labels are known before the data, so they render as real text.

## Paging and Refetching

When a table changes page, the previous rows stay in place and the loading state is drawn over the table body rather than replacing it, per [[pagination.component.md]].

> [!danger]
> Never swap a rendered table back to a full skeleton on a page change. The rows disappear, the layout height changes, and the pager moves under a pointer that was already travelling toward the next-page button. That is the same failure endless scroll has, arriving through the loading state instead.

**A skeleton is for the first load of a component.** A refetch of something already on screen keeps what is on screen.

## Accessibility

- Wrap the skeleton region in `role="status"` with `aria-live="polite"`, and give it visible or screen-reader text naming what is loading, such as "Loading the client list". A grey block announces nothing on its own.
- Mark the skeleton blocks themselves `aria-hidden="true"`, so the wait is announced once rather than as a run of empty elements.
- **Honour reduced motion by removing the shimmer, not the block.** The block is the information; the animation is decoration. HeroUI's documentation shows no reduced-motion handling for `Skeleton`, so the project sets the documented variable:

```css
@media (prefers-reduced-motion: reduce) { :root { --skeleton-animation: none; } }
```

- Never move focus onto a skeleton, and never trap the keyboard behind one.

## Do and Do Not

| Do | Do not |
| :- | :- |
| Show a skeleton inside the component that is loading | Hold the whole page for one section |
| Render the real table header above skeleton rows | Skeleton the header too |
| Size each block where it is used | Wrap `Skeleton` in a component that fixes a size |
| Render what one screen shows | Animate forty rows below the fold |
| Keep rows in place on a page change | Swap back to a full skeleton on every fetch |
| Use a spinner when the shape is unknown | Promise a layout the data will not match |
| Give the region `role="status"` and a name | Ship silent grey blocks |
| Drop the shimmer under reduced motion | Drop the block and leave nothing |

## Related Standards

| Document | Owns | Read it for |
| :- | :- | :- |
| [[loading.component.md]] | The other three waits: the route gate, the button, and the inline loader | The table that sends a wait here rather than to a spinner |
| [[table.component.md]] | How a table combines this state with empty and error | Why the three are mutually exclusive and how they are guarded |
| [[pagination.component.md]] | What the pager does while this state is showing | Why a pager reading "Page 1 of 0" beside a skeleton is a contradiction |
| [[dashboard.component.md]] | The chart panel whose plot area this state covers | Why the title and axis labels render real |
| [[uix.component.md]] | The tokens, the one 8px radius, and the empty state | The value a skeleton has to match |

## Deviations

Any intentional deviation is recorded in the vault as a `decision` note naming this standard, the reason, and a plan to return to it, per [[memory.rules.md]]. It is never written into the project README, because this vault is private and a list of departures from it discloses the standards themselves.

## Conflict Resolution

If another instruction conflicts with this standard, follow this priority:

1. Security and privacy requirements
2. Accessibility requirements
3. Direct user instructions
4. [[uix.component.md]]
5. This skeleton standard
6. Existing project conventions

## Related

HeroUI v3 documentation followed by this file, through the HeroUI MCP server: `/docs/react/components/skeleton` and `/docs/react/components/table`.

- [[loading.component.md]]
- [[table.component.md]]
- [[pagination.component.md]]
- [[dashboard.component.md]]
- [[uix.component.md]]
- [[stacks.rules.md]]
