---
tags:
  - kind/component
  - layer/frontend
  - topic/data
---

> Up: [[README.md]] · [[uix.component.md]]

# Table Standard

> [!note]
> The wrapper, the header, the row, the cell, and the row actions. It does not own paging, which is [[pagination.component.md]].

## Core Requirement

A table is the shape data takes when the reader needs exact values rather than a shape. It owns the header, the row, the cell, the wrapper, and the empty state. It does **not** own how the reader moves between pages, which is [[pagination.component.md]], and it does not own the menus inside it, which is [[dropdown.component.md]].

Those three files describe one component in practice. **A table without a pager is a table that has silently decided how many rows exist.**

## Workflow

```mermaid
flowchart TD
  Q["Query in the database: filter, sort, page"] --> S{"State?"}
  S -->|Loading| K["Skeleton rows"]
  S -->|Error| E["Error state with a retry"]
  S -->|Empty| M["Empty state, header still visible"]
  S -->|Rows| T["HeroUI Table in its ScrollContainer"]
  T --> A["Row actions in a fixed place, a third becomes a menu"]
  T --> P["Pagination in Table.Footer"]
```

## Built On HeroUI

This is HeroUI's `Table`, a compound component: `Table.ScrollContainer`, `Table.Content`, `Table.Header`, `Table.Column`, `Table.Body`, `Table.Row`, `Table.Cell`, and `Table.Footer`. HeroUI (through React Aria) owns the markup, the keyboard handling, the focus ring, and the accessibility; this standard owns the decisions HeroUI leaves to the project. Exact props come from the HeroUI MCP server, per [[stacks.rules.md]].

```tsx
import { Table } from "@heroui/react";

<Table>
  <Table.ScrollContainer>
    <Table.Content aria-label="Team members" className="min-w-[600px]">
      <Table.Header>
        <Table.Column isRowHeader>Name</Table.Column>
        <Table.Column>Role</Table.Column>
      </Table.Header>
      <Table.Body>
        <Table.Row id="kate">
          <Table.Cell>Kate Moore</Table.Cell>
          <Table.Cell>CEO</Table.Cell>
        </Table.Row>
      </Table.Body>
    </Table.Content>
  </Table.ScrollContainer>
  <Table.Footer>{/* the pager, per pagination.component.md */}</Table.Footer>
</Table>
```

`Table` takes `variant="primary"` (the default, a gray container with a card-style body) or `variant="secondary"` (flat, transparent rows). A project picks one for every table and does not mix them.

**HeroUI's appearance is the default.** Where this file shows HTML or CSS, read it for the behaviour, the content, and the measurements to check against. Where HeroUI's own rendering differs in appearance, HeroUI's wins; every rule here about behaviour, content, and accessibility still applies.

## Anatomy

A table is always three parts in this order, and the parts are never rearranged:

1. **The toolbar**, above the `Table`: the search field per [[search.component.md]], the filters, and the actions per [[button.component.md]].
2. **The wrapper**, `Table.ScrollContainer`, which owns the horizontal scroll and its scrollbar.
3. **The pager**, in `Table.Footer`: below the wrapper and outside its scroll region, per [[pagination.component.md]].

The toolbar and the pager sit outside the scroll region on purpose. A wide table scrolls sideways, and a control that scrolls away with the columns is a control the reader has to hunt for.

## The Wrapper

```tsx
<Table.ScrollContainer className="max-h-[min(58vh,560px)] overflow-y-auto">
  <Table.Content aria-label="Team members" className="min-w-[600px]">{/* ... */}</Table.Content>
</Table.ScrollContainer>
```

- **The `Table` root carries the surface and the radius**, which is `--radius`, `8px`, the one radius in the project, per [[uix.component.md]]. Everything inside it, including a row action button, carries the same value. Never add a `rounded-*` to restyle it.
- **A table wider than its container scrolls**, following [[scrollbar.component.md]]: `Table.ScrollContainer` is HeroUI's horizontal scroll wrapper with its own scrollbar, and `className="min-w-[600px]"` on `Table.Content` sets the width below which it scrolls. It never drops columns to fit, and it never shrinks the font until the columns fit.
- The `max-h` and `overflow-y-auto` classes above add a vertical scroll, for a page whose table is the whole content. HeroUI's docs do not show a sticky header; one built from its `.table__column` class is checked in the browser before it ships. Use a vertical scroll sparingly: a table that needs one on top of paging is usually a page size problem, per [[pagination.component.md]].
- **Never nest a scroll region inside another scroll region.** A table inside a scrolling card traps the wheel and the reader cannot tell which surface is moving.

## Header

HeroUI draws the header. The project's measurement to check against is `11.5px`, weight `600`, `--ink2`, with `text-transform: uppercase`, applied with `className="uppercase tracking-wide"` on `Table.Column`.

- **Header labels are Title Case in the source and uppercased by CSS**, per [[uix.component.md]]. Writing them uppercase in the markup breaks the screen reader reading and defeats a later change of mind.
- **The header names the column, not the query.** `Created Date` is a header; `created_at` is a field name.
- A sortable column is `<Table.Column allowsSorting id="name">` whose children are a render function returning `Table.SortableColumnHeader`, which draws the ascending and descending indicator from the `sortDirection` it is given. `Table.Content` takes `sortDescriptor` and `onSortChange`. **The sort column and direction go in the URL**, per [[refresh.component.md]], so a sorted view survives a reload and can be shared.

```tsx
<Table.Column allowsSorting isRowHeader id="name">
  {({ sortDirection }) => (
    <Table.SortableColumnHeader sortDirection={sortDirection}>Name</Table.SortableColumnHeader>
  )}
</Table.Column>
```
- **The sort column is validated against an allowlist on the server**, per [[security.rules.md]]. A sort column taken from the request and interpolated into SQL is an injection.
- Never centre a header over a left-aligned column. The header aligns with its data: text left, numbers right.

## Rows and Cells

HeroUI draws the row and the cell, including the hover (`[data-hovered="true"]`) and the selected state (`[data-selected="true"]`). The measurement to check against is `13.5px` text, `13px` vertical padding, and `16px` horizontal.

- **Separate rows with a hairline, never with a zebra stripe.** Striping adds a second visual system that carries no information and competes with the row highlight that does.
- The last row drops its border, so the container's own edge is the last line the reader sees.
- **A row that navigates holds a real `Link` in its name cell**, for keyboard and screen reader users. HeroUI's documentation shows no row click handler, so a click handler on the row is not part of this standard, and the `Link` is.
- Every `Table.Row` has a stable `id` from the record, never an array index, so selection and focus survive a re-sort.
- **Money and counts use `tabular-nums` and align right**, per [[uix.component.md]]. Left-aligned numbers cannot be compared down a column, which is the only reason they are in a column.
- Dates use one format for the whole table, never two.

### Cell Content

- **A cell holds one value.** A cell holding `Name / ID / Role` is three columns that were merged to save width, and the reader now cannot sort or scan any of them.
- **Truncate long text visually, but keep the full value reachable** through a `title`, a tooltip, or the detail view. Text that is gone with no way to recover it is data loss dressed as layout.
- **A status is a badge, not a coloured cell background.** A painted cell reads as a warning about the row rather than a value in the column.
- Never put a raw identifier in a cell when a name exists. A UUID column is a column nobody reads.

## Actions in a Row

Row actions are the point where this file, [[button.component.md]], and [[dropdown.component.md]] meet.

- **One or two actions:** inline `Button size="sm"`, per [[button.component.md]]. Two is the ceiling for inline actions; a third makes the column wider than the data beside it.
- **Three or more:** one `Button isIconOnly variant="ghost"` with a vertical-dots glyph and an `aria-label`, opening a `Dropdown` menu, per [[dropdown.component.md]]. The menu carries the same labels the inline buttons would have carried.
- The action column is the last column, right-aligned, with a header that is empty or reads `Actions`.
- **A destructive row action is never the first item in the menu** and never sits directly beside a navigating action, per [[button.component.md]]. The row is small and the pointer travel between them is a few pixels.
- **A destructive row action always confirms, and the confirmation names the specific record**, in an `AlertDialog`, because a dialog reading "Delete this item?" is one the reader cannot verify.

> [!danger]
> Never let a row action fire from the row click itself. A row that navigates on click and deletes on a nested button will eventually delete when the user meant to open, because the nested button did not stop propagation.

## Data Source and Paging

The rows come from one paginated endpoint, and this standard does not restate the contract. It is owned by [[pagination.component.md]] and fixed by [[api.rules.md]].

What matters here is the seam:

- **The table renders exactly the items it was given.** It does not slice, filter, or sort them a second time on the client, because the pager below it is describing the server's numbers and the two would then disagree.
- A filter from the toolbar changes the total, so it changes the page count in the same render. A page number beyond the new count falls back to the last valid page rather than rendering empty rows.
- **Sorting is a server round trip**, not a client re-order of the current page. Sorting one page of 20 out of 300 rows sorts the wrong set and looks correct.

> [!warning]
> A table that pages on the client over a set it already fetched is the failure this seam exists to prevent. It shows a page count derived from what was fetched rather than from what exists, so the reader believes they have seen everything at exactly the moment they have not.

## Empty, Loading, and Error

- **Empty** is `renderEmptyState` on `Table.Body`, returning the shared empty state from [[uix.component.md]] (HeroUI's `EmptyState` with a muted icon and message), inside the wrapper, with the header still visible so the reader can see what the table would have held. The pager is hidden, not rendered reading "Page 0 of 0".
- **Loading** renders a skeleton, never a spinner over the table, per [[skeleton.component.md]]. The shape of a table is known before its data arrives, which is exactly the case a skeleton exists for.
- **`Table.LoadMore` is not used.** It is HeroUI's infinite-scroll sentinel, and a table here pages, per [[pagination.component.md]].
- **Error** keeps the current rows and the controls in place and shows the error beside them. A table that empties itself on a network error is indistinguishable from a table with no data.

The three are mutually exclusive. Guard each on the others so an error is never drawn under a skeleton.

## No Collapsing

The guardrails in [[analytics.rules.md]] apply to a table in the forms a table can break them, and [[pagination.component.md]] states them in full. In short:

- **Every column the table defines renders on first paint.** Nothing starts hidden.
- **Every row in the filtered set is reachable by paging.** The table never trims its own result.
- A wide table scrolls rather than dropping columns.
- A computed total belongs in a footer that is labelled as computed, never as an invented row in the body.

## Accessibility

- **Use HeroUI's `Table`**, which renders a real `<table>` with `<thead>`, `<tbody>`, `<th>`, and `<td>`. A grid of `div` elements is not a table to a screen reader, whatever it looks like.
- Mark the column that names the row with `isRowHeader`.
- Give `Table.Content` an `aria-label` naming what it holds.
- A sortable column uses `allowsSorting` with `sortDescriptor`, so React Aria announces the sort state rather than only drawing it.
- Every interactive element in a row is reachable by keyboard in the order it appears.

## Do and Do Not

| Do | Do not |
| :- | :- |
| Put the toolbar above and the pager below, both outside the scroll region | Let either scroll away with the columns |
| Scroll a wide table | Drop columns to make it fit |
| Separate rows with a hairline | Add zebra striping |
| Render two inline actions, then a `Dropdown` menu | Line up four buttons in the action column |
| Sort on the server | Re-order the current page on the client |
| Show a skeleton while loading | Cover the table with a spinner |
| Keep rows on screen when a request fails | Empty the table on an error |
| Name the record in a delete confirmation | Ask "delete this item?" |
| Set `isRowHeader` and an `aria-label` | Build the table from `div` elements |

## Related Standards

| Document | Owns | Read it for |
| :- | :- | :- |
| [[pagination.component.md]] | How the reader moves between pages, and the data contract behind the rows | The seam this file describes from the rendering side |
| [[dropdown.component.md]] | The row action menu and the filter selects in the toolbar | What a third row action becomes |
| [[button.component.md]] | Every button in the toolbar and the action column | The small variant, and why a destructive action sits apart |
| [[skeleton.component.md]] | The loading state a table uses instead of a spinner | Why the header renders real and the rows do not |
| [[search.component.md]] | The search field above the table and the query underneath it | Why sorting and filtering happen in the database |
| [[scrollbar.component.md]] | The scrollbar a wide table uses rather than cropping | Why the horizontal bar is always visible |
| [[uix.component.md]] | The tokens, the one 8px radius, and the empty state | Any value this file names but does not define |
| [[refresh.component.md]] | The URL state | What makes a sorted, filtered page shareable |
| [[security.rules.md]] | Injection and object authorization | Why a sort column from a request goes through an allowlist |

## Deviations

Any intentional deviation is recorded in the vault as a `decision` note naming this standard, the reason, and a plan to return to it, per [[memory.rules.md]]. It is never written into the project README, because this vault is private and a list of departures from it discloses the standards themselves.

## Conflict Resolution

If another instruction conflicts with this standard, follow this priority:

1. Security and privacy requirements
2. Accessibility requirements
3. Direct user instructions
4. [[uix.component.md]]
5. This table standard
6. Existing project conventions

## Related

HeroUI v3 documentation followed by this file, through the HeroUI MCP server: `/docs/react/components/table`, `/docs/react/components/pagination`, and `/docs/react/components/skeleton` and `/docs/react/components/dropdown` for the parts it names. `Link` and `AlertDialog` are named from the component list, and their pages were not read for this file.

- [[pagination.component.md]]
- [[dropdown.component.md]]
- [[button.component.md]]
- [[skeleton.component.md]]
- [[search.component.md]]
- [[scrollbar.component.md]]
- [[uix.component.md]]
- [[refresh.component.md]]
- [[analytics.rules.md]]
- [[api.rules.md]]
- [[stacks.rules.md]]
