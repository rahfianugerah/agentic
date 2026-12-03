---
tags:
  - kind/component
  - layer/frontend
  - topic/ux
---

> Up: [[README.md]] · [[uix.component.md]]

# Sidebar Standard

> [!note]
> The whole rail: the grouped navigation, the two notification markers, the account footer, and the mobile drawer. The brand lives in the header bar, not here.

## Core Requirement

Every project whose navigation uses a sidebar follows this standard. A sidebar is the one surface a user sees on every screen, so it is the same on every screen and in every project that shares this system.

This standard extends [[uix.component.md]]. It does not redefine the token set; every color, radius, and size used here is a HeroUI theme variable or a project alias defined in that file.

[[dropdown.component.md]] owns the collapsible group itself, including the icon placement rule and the chevron. This file owns everything around it. Read both when working on a sidebar.

## Workflow

```mermaid
flowchart TD
  A["Navigation items"] --> P{"User has permission?"}
  P -->|No| NR["Not rendered"]
  P -->|Yes| G{"Part of a group?"}
  G -->|Yes| D["Collapsible group, text-only children"]
  G -->|No| L["Flat row with its icon"]
  D --> M["Markers: a count on a leaf, a dot on a closed group"]
  L --> M
  M --> F["Account footer pinned at the bottom"]
  F --> W{"Below the breakpoint?"}
  W -->|Yes| DR["HeroUI Drawer, placement left"]
```

## Built On HeroUI

HeroUI v3 has no navigation rail, no sidebar, and no navbar component. The rail is built from HeroUI's `Link` for each row, `Disclosure` for a group, `Chip` for a count, `Badge` for the pip, `Avatar` for the account, and `Drawer` for the rail below the breakpoint, with Tailwind classes that read HeroUI's theme variables, per [[uix.component.md]]. The result follows the light and dark theme with every HeroUI component around it.

```tsx
import { Link } from "@heroui/react";

<nav aria-label="Main" className="sticky top-0 hidden h-screen w-[236px] flex-col border-e border-separator bg-surface min-[900px]:flex">
  <div className="flex-1 overflow-y-auto px-2.5 py-2.5">{/* rows */}</div>
  <div className="border-t border-separator px-2.5 py-2">{/* account footer */}</div>
</nav>
```

A row is a `Link` with `href`; a router's link is styled with `linkVariants()` from `@heroui/styles` instead of wrapping it, as HeroUI's documentation shows. `Link` underlines on hover by default, so a row adds `no-underline`.

## Anatomy

The sidebar is a column of exactly two parts, under the header bar, in this order:

1. The scrolling region inside the `nav`, which takes the remaining height.
2. The footer, pinned at the bottom, holding the account link and the sign-out link.

**The brand is not in the rail.** It is drawn once, in the header bar across the top of the window, per [[header.bar.component.md]]; repeating it here spends the rail's top on a second logo.

**Nothing else goes in the rail.** No search box, no app switcher, no promotional block, no collapse-to-icons toggle.

## Navigation Rows

There are exactly three kinds of row, and no fourth.

| Row | Built from | Carries |
| :- | :- | :- |
| Flat link | `Link` | An icon, a label, and an optional count |
| Group title | `Disclosure` trigger `Button` | An icon, a label, an optional pip, and `Disclosure.Indicator` |
| Group child | `Link` inside `Disclosure.Body` | A label and an optional count, and no icon |

The icon placement rule is fixed by [[dropdown.component.md]]: **the icon belongs to the group title**, and a child inside `Disclosure.Body` is text only, because the indent and the `border-separator` rail already mark it as a child.

## Grouping

**A feature list in the sidebar is a dropdown group.** A flat list of every page is not acceptable once the project has more than a handful, because the rail becomes a wall of equally weighted links that has to be read top to bottom every time.

- Group related features under one collapsible title.
- A top-level destination that belongs to no group stays a flat link. A dashboard is the usual one.
- **Do not nest a group inside a group.** The sidebar is two levels: title and child. A third level means the grouping is wrong, not that the sidebar needs another level.
- **A group title is a label, never a destination.** It is `Disclosure`'s trigger `Button`, so pressing it opens or closes the group and navigates nowhere, per "Navigation Groups" in [[dropdown.component.md]].
- **Keep a group open when one of its children is the current route**, so a reload does not collapse the section the user is working in: `isExpanded` starts true for that group.
- Order groups by how often they are used, not alphabetically.

## Link States

A nav link has three states, and each one is carried by **both the icon and the label together**. A state that colors only the label leaves the icon reading as inactive next to text that says otherwise, and the row reads as half-lit.

| State | Background | Icon and label |
| :- | :- | :- |
| Rest | none | Label `--ink2`, icon `--ink3` |
| Hover | none | Both `--accent` |
| Active | `--accent-soft` | Label `--accent-soft-foreground`, icon `--accent` |

```tsx
<Link
  href="/reports"
  aria-current={active ? "page" : undefined}
  className={`group flex items-center gap-2.5 rounded-lg px-2.5 py-[5px] text-[13.5px] font-medium no-underline max-[900px]:min-h-11
    ${active ? "bg-accent-soft text-accent-soft-foreground" : "text-muted hover:text-accent"}`}
>
  <IconChartBar size={18} className={active ? "text-accent" : "text-muted group-hover:text-accent"} />
  Reports
</Link>
```

- **Hover moves the icon as well as the label.** The icon sets its own color, so it does not inherit the hover color from the row and stays grey without the `group-hover` class.

> [!warning]
> **Hover paints no background.** Only the label and the icon change color. The filled block is reserved for the active row, so at any moment exactly one row in the rail carries a background, and it is always the page the user is on. A rail where the hovered row and the current row are both filled makes the user check the shade to find out where they are.

- Hover uses `--accent` while active uses `--accent-soft-foreground`. That difference carries the whole distinction on its own, which is why the two must not be collapsed into one token.
- A group title behaves exactly as a flat link on hover, chevron included. The chevron is excluded only in the open state, where it would compete with the title's own emphasis.

> [!note]
> The rail is one column, with groups that expand in place. A two-column layout, where a narrow icon strip sits beside a second panel of links, is not part of this standard. Two levels of navigation chrome make the user read two things to find one.

## Notification Markers

The sidebar carries exactly two markers. Both are `danger`, and there is no third form.

| Marker | Built from | Sits on | Shows |
| :- | :- | :- | :- |
| Count | `Chip` `size="sm"` `color="danger"` `variant="primary"` | A flat link or a group child | A number, capped at `99+` |
| Pip | `Badge` with no children, inside `Badge.Anchor` | The icon of a group title, only while the group is closed | Nothing, it is a dot |

```tsx
import { Badge, Chip } from "@heroui/react";

// Count, at the end of a row
{count > 0 ? (
  <Chip size="sm" color="danger" variant="primary" className="ms-auto">
    {count > 99 ? "99+" : count}
    <span className="sr-only"> awaiting action</span>
  </Chip>
) : null}

// Pip, on the group icon while the group is closed
<Badge.Anchor>
  <IconChartBar size={18} />
  {!open && total > 0 ? <Badge color="danger" size="sm" /> : null}
</Badge.Anchor>
{!open && total > 0 ? <span className="sr-only">{total} awaiting action</span> : null}
```

HeroUI's documentation says `Badge` is for a mark positioned on another element, and `Chip` is for a standalone label, so a count at the end of a row is a `Chip` and the pip is a `Badge` dot with `Badge.Anchor`.

- **Never render a badge at zero.** A zero badge is noise: it pulls the eye toward the one menu that needs nothing. The component returns nothing rather than rendering an empty chip.
- **Cap the number at `99+`**, so a large count cannot widen the chip and push the label out of the row.
- **The count is a pill**, which is HeroUI's `Chip` shape; the pill is one of the fixed shapes in [[uix.component.md]], so the 8px maximum does not reach it.
- **The pip appears on a group title only while that group is closed**, and only when its children have a non-zero total. Once the group is open the numbers are visible on the children themselves, so the pip would repeat what the user can already see.
- The marker on a group title is a dot rather than a number on purpose. [[dropdown.component.md]] fixes the title row at exactly two icons, the title icon and the chevron, so the marker is kept as small as it can be, and sits on the title icon rather than adding a third element to the row: it says "there is something inside", and the number follows on the child.
- **Give every marker an accessible name stating what it counts**, such as "3 awaiting action", as the visually hidden text above does. [[uix.component.md]] forbids relying on color alone, and a bare red dot says nothing to a screen reader.

The notification bell in [[header.bar.component.md]] uses the same `Badge` dot. Keep the two consistent; this is one marker vocabulary across the project, not two.

### Where the Counts Come From

- **Fetch every count in one request** for the whole sidebar, returning an object keyed by menu key. Never fetch a count per menu; a sidebar with ten badges must not make ten requests on every page load.
- **A group's pip is the sum of its children's counts, computed in the component.** Do not ask the backend for a separate group total.
- **A count is a number of things waiting for the signed-in user to act**, not a number of records that exist. `12` next to a menu means twelve items awaiting this user, not twelve rows in the table.
- **Treat a missing key as zero**, so a backend that has not shipped a counter yet renders nothing rather than `undefined`.

## Section Labels

A section label renders a small uppercase label above a run of rows, for a project with enough groups that they need dividing further. It is a plain element; HeroUI has no component for it.

```tsx
<p className="px-2.5 pb-1 pt-2.5 text-[10.5px] font-semibold uppercase tracking-wider text-muted">Operations</p>
```

The label is **uppercased in CSS and kept in Title Case in the source**, per the capitalization rule in [[uix.component.md]], so a screen reader and the code both read it normally.

## Row Density

The rail is compact. A nav row takes `5px` of vertical padding, a subnav row `4px`, and a section label `10px` above and `4px` below. Horizontal padding stays at `10px` throughout, so an icon never sits against the rail edge.

**Density is the point, not an accident of the numbers.** The sidebar is chrome, not content: every pixel it spends on air is a pixel the page beneath it does not get, and the spacing above a section label repeats for every group and so accumulates down the whole rail.

The one exception is touch. Below the breakpoint every nav row returns to a `44px` minimum height, the same floor [[uix.component.md]] sets for any clickable row, because a 30px target is comfortable for a cursor and not for a thumb. The row classes carry both: `max-[900px]:min-h-11` applies below 900px, and the compact padding applies at every width.

**Accessibility outranks density.** Never remove the touch height to make the mobile rail shorter.

## Permission Filtering

The sidebar shows only what the signed-in user may open. **This is presentation, not a control**; the server still enforces the permission, per [[security.rules.md]].

- Give every destination a stable key, and match it against the menu list the backend returns.
- **A destination the user has no right to is never rendered.** Do not render it disabled, and do not render it and fail on click.
- **A group whose children are all filtered out disappears entirely.** It must never render as a dropdown that opens onto nothing.
- **Recompute the visible rows from the permission list** rather than hardcoding a per-role sidebar, so a permission change takes effect without a frontend release.

## Account Footer

The footer is pinned below the scrolling region and holds two rows: the account link with a small avatar, and the sign-out link in `danger`.

```tsx
import { Avatar, Link } from "@heroui/react";

<Link href="/account" className="flex items-center gap-2.5 rounded-lg px-2.5 py-2 no-underline">
  <Avatar size="sm" color="accent">
    <Avatar.Fallback>RA</Avatar.Fallback>
  </Avatar>
  <span className="flex flex-col leading-tight">
    <span className="text-[13px] font-semibold">Rahfi Anugerah</span>
    <span className="text-[11px] text-muted">rahfi</span>
  </span>
</Link>
<Link href="/sign-out" className="px-2.5 py-2 text-[13px] text-danger">Sign Out</Link>
```

- **The avatar is the user's initials, at most two letters**, in `Avatar.Fallback`, with `color="accent"`. Never `Avatar.Image` here, and never load a photo.
- The footer shows the name and the identity key the project signs in with, per [[login.component.md]].
- **Sign-out is the only red text in the rail.** It is a text `Link` in `text-danger`, not a danger button.

## Mobile Drawer

Below the breakpoint the rail becomes a drawer over the content: HeroUI's `Drawer`, which draws its own backdrop, slides from the edge, traps focus, and closes on `Escape`. The rail's contents are the same component in both places.

```tsx
import { Button, Drawer, useOverlayState } from "@heroui/react";
import { IconMenu2 } from "@tabler/icons-react";

const state = useOverlayState();

<Button isIconOnly variant="ghost" aria-label="Open navigation" onPress={state.open} className="min-[900px]:hidden">
  <IconMenu2 size={18} />
</Button>
<Drawer state={state}>
  <Drawer.Backdrop>
    <Drawer.Content placement="left">
      <Drawer.Dialog aria-label="Navigation" className="w-[236px]">
        <Drawer.Body>{/* the same rows, each Link with onPress={state.close} */}</Drawer.Body>
      </Drawer.Dialog>
    </Drawer.Content>
  </Drawer.Backdrop>
</Drawer>
```

- **Never animate `left`.** HeroUI's `Drawer` owns the slide, so the project writes no transition of its own.
- **The drawer closes when a link inside it is clicked, when the backdrop is clicked, and whenever the route changes.** All three, not one of them. The backdrop is HeroUI's, dismissable by default (`isDismissable`), and the link (`onPress={state.close}` on each `Link`) and the route change call `state.close()`.
- Scroll the content back to the top on a route change, so a new page does not open halfway down.
- The hamburger lives in the header bar, per [[header.bar.component.md]], and appears only below the breakpoint.

The drawer uses the single 900px breakpoint from [[uix.component.md]], written as the Tailwind variant `min-[900px]:`. A project that inherits a different value from an older stylesheet reconciles the two rather than carrying both.

## Sizing Reference

| Part | Property | Value |
| :- | :- | :- |
| Rail | Width, position, border | `236px`, `sticky`, `100vh`, `border-e border-separator` |
| Scrolling region | Padding | `10px 10px`, scrollbar per [[scrollbar.component.md]] |
| Flat link, group trigger | Padding, gap, font, radius | `5px 10px`, `11px`, `500` `13.5px`, `rounded-lg` (8px) |
| Row icon | Size, color | `18px`, `text-muted` |
| `Disclosure.Indicator` | Size | `15px` |
| `Disclosure.Body` | Margin, padding, rail | `ms-5`, `ps-3`, `border-s border-separator` |
| Group child | Padding, font, gap | `4px 10px`, `12.7px`, `8px` |
| Count `Chip` | Size, variant | `sm`, `primary` `danger` |
| Pip `Badge` | Size | `sm`, no children |
| Section label | Font, padding | `600` `10.5px` uppercase, `10px 10px 4px` |
| Footer `Avatar` | Size, font | `sm`, initials |
| Drawer | Width, breakpoint | `236px`, `900px` |

## Accessibility

- **The rail is a `nav` element**, and the current page's link carries `aria-current="page"` in addition to the active style.
- **A group title is reachable and operable by keyboard.** It is `Disclosure`'s trigger `Button`, which HeroUI wires to the panel with `aria-expanded`, Enter, and Space.
- Every marker has an accessible name saying what it counts. A red circle alone communicates nothing without sight.
- A nav row is at least 44px tall on mobile.
- **When the drawer opens, focus moves into it**, returns to the hamburger when it closes, and Escape closes it. HeroUI's `Drawer` does all three.
- Never remove the focus ring from a nav row or the hamburger.

## Do and Do Not

Do:

- Group features into collapsible dropdowns, with the icon on the group title and text-only children.
- Show a `Chip` count on a leaf row and a `Badge` pip on a closed group title, both `danger`.
- Hide a badge entirely at zero, and cap it at `99+`.
- Fetch every count in one request keyed by menu key.
- Remove a group whose children are all filtered out by permission.
- Close the drawer on link click, backdrop click, and route change.
- Keep the mobile 44px row height, whatever it costs in density.

Do not:

- Render a flat list of every page once the project has enough pages to group.
- Nest a group inside a group, or make a group title navigate somewhere.
- Render a zero badge, an empty circle, or a badge whose number can widen the row.
- Put a number on a group title, or leave the pip showing once the group is open.
- Add a third marker style, a second marker color, or an animated marker.
- Add a search box, an app switcher, or a collapse-to-icons toggle to the rail.
- Render a menu the user has no permission for, disabled or otherwise.
- Paint a hover background on a nav row.
- Hand-build the drawer, its backdrop, or its slide, or animate `left`.

## Related Standards

| Document | Owns | Read it for |
| :- | :- | :- |
| [[uix.component.md]] | The tokens, typography, spacing, shape, and elevation | Any value this file names but does not define |
| [[dropdown.component.md]] | The collapsible group itself | The icon placement rule, the chevron, and why a child carries no icon |
| [[login.component.md]] | The sign-in screen | The screen before this one, and the identity shown in the footer |
| [[loading.component.md]] | Loading states | The route gate that runs before the shell is drawn |
| [[title.header.component.md]] | The product name | Why the brand lives in the bar and never changes with the route |
| [[header.bar.component.md]] | The bar above the rail | The brand, the marker vocabulary, and where the hamburger lives |
| [[layout.component.md]] | The page shell | The `.app` grid this rail sits in, and the content area beside it |
| [[scrollbar.component.md]] | Where a scrollbar is visible | Why the rail is one of the documented exceptions |
| [[security.rules.md]] | Authorization | Why hiding a menu is presentation and never the permission itself |

## Deviations

Any intentional deviation is recorded in the vault as a `decision` note naming this standard, the reason, and a plan to return to it, per [[memory.rules.md]]. It is never written into the project README, because this vault is private and a list of departures from it discloses the standards themselves.

## Conflict Resolution

If another instruction conflicts with this standard, follow this priority:

1. Security and privacy requirements
2. Accessibility requirements
3. Direct user instructions
4. [[uix.component.md]]
5. [[dropdown.component.md]], for the collapsible group itself
6. This sidebar standard
7. Existing project conventions

A direct user instruction must not override security, privacy, or accessibility requirements.

## Related

HeroUI v3 documentation followed by this file, through the HeroUI MCP server: `/docs/react/components/link`, `/docs/react/components/disclosure`, `/docs/react/components/chip`, `/docs/react/components/badge`, `/docs/react/components/avatar`, and `/docs/react/components/drawer`.

- [[uix.component.md]]
- [[header.bar.component.md]]
- [[layout.component.md]]
- [[dropdown.component.md]]
- [[loading.component.md]]
- [[login.component.md]]
- [[title.header.component.md]]
- [[scrollbar.component.md]]
- [[security.rules.md]]
