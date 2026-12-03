---
tags:
  - kind/component
  - layer/frontend
  - topic/ux
---

> Up: [[README.md]] · [[uix.component.md]]

# Calendar Standard

> [!note]
> Every date field: the field, the panel, and the day and year views.

## Core Requirement

Every date field follows this policy: the field that shows the chosen date, the panel that opens, and the day grid and year picker inside it.

This policy extends [[uix.component.md]] and reads every color, radius, and shadow from its token contract.

## Workflow

```mermaid
flowchart TD
  A["A date or a time to enter"] --> B{"A time of day?"}
  B -->|Yes| T["TimeField with hourCycle 24"]
  B -->|No| R{"A range?"}
  R -->|Yes| DR["DateRangePicker"]
  R -->|No| DP["DatePicker"]
  DP --> V["Machine value out, display format shown"]
  DR --> V
  V --> Y["Year range clamped, impossible dates unreachable"]
```

## Built On HeroUI

This is HeroUI's `DatePicker`, with `DateRangePicker`, `Calendar`, `RangeCalendar`, `DateField`, and `TimeField` for the cases this file names. HeroUI owns the markup, the keyboard handling, the focus ring, the popover, and the accessibility; this standard owns the decisions HeroUI leaves to the project. Exact props come from the HeroUI MCP server, per [[stacks.rules.md]].

`DatePicker` is composed from its parts, and its values are `@internationalized/date` types:

```tsx
import { Calendar, DateField, DatePicker, Label } from "@heroui/react";
import { parseDate } from "@internationalized/date";

<DatePicker name="startsOn" defaultValue={parseDate("2026-03-04")} minValue={parseDate("1990-01-01")} maxValue={parseDate("2099-12-31")}>
  <Label>Start Date</Label>
  <DateField.Group fullWidth>
    <DateField.Input>{(segment) => <DateField.Segment segment={segment} />}</DateField.Input>
    <DateField.Suffix>
      <DatePicker.Trigger>
        <DatePicker.TriggerIndicator />
      </DatePicker.Trigger>
    </DateField.Suffix>
  </DateField.Group>
  <DatePicker.Popover>
    <Calendar aria-label="Start date">
      <Calendar.Header>
        <Calendar.YearPickerTrigger>
          <Calendar.YearPickerTriggerHeading />
          <Calendar.YearPickerTriggerIndicator />
        </Calendar.YearPickerTrigger>
        <Calendar.NavButton slot="previous" />
        <Calendar.NavButton slot="next" />
      </Calendar.Header>
      <Calendar.Grid>
        <Calendar.GridHeader>{(day) => <Calendar.HeaderCell>{day}</Calendar.HeaderCell>}</Calendar.GridHeader>
        <Calendar.GridBody>{(date) => <Calendar.Cell date={date} />}</Calendar.GridBody>
      </Calendar.Grid>
      <Calendar.YearPickerGrid>
        <Calendar.YearPickerGridBody>{({ year }) => <Calendar.YearPickerCell year={year} />}</Calendar.YearPickerGridBody>
      </Calendar.YearPickerGrid>
    </Calendar>
  </DatePicker.Popover>
</DatePicker>
```

**HeroUI's appearance is the default.** Where this file gives a measurement, it is the one to check HeroUI's rendering against. A range is `DateRangePicker` with `RangeCalendar`: two `DateField.Input` parts with `slot="start"` and `slot="end"` inside `DateField.InputContainer`, `DateRangePicker.RangeSeparator` between them, and `startName` and `endName` for a form.

## Native Input or HeroUI Picker

A date field is a genuine judgement call. Decide with this table rather than by habit.

| Use `<input type="date">` when | Use HeroUI's `DatePicker` when |
| :- | :- |
| The form is simple and the design is flexible | The picker must match the design system |
| A locale-driven display format is acceptable | The display format must be the same for every user |
| Nothing beyond a single date is needed | You need a range, a minimum or maximum, an unavailable date, or a marker on a day |
| You want zero JavaScript | The field sits beside a themed select and must match it |

**A native date input** gives you keyboard entry and the platform picker on mobile. But its picker cannot be styled at all, and its **displayed format follows the machine's locale**, so the same field reads `03/04/2026` to one user and `04/03/2026` to another. On a form where that ambiguity matters, native is disqualified on correctness, not on looks.

**HeroUI's segmented field follows the locale as well.** To pin one order for every user, wrap the picker in `I18nProvider` from `react-aria-components` with a fixed `locale`, as the HeroUI `DatePicker` page does for its international example.

Do not try to split the difference. An `appearance` reset with `::-webkit-calendar-picker-indicator` styles the closed control and never the panel, and support diverges by platform. Pick one path.

## Value and Display Are Different Things

This is the rule that prevents the most bugs.

- **The value the component holds is a `CalendarDate`**, and the value that reaches the API and storage is an ISO date, `yyyy-mm-dd`. `parseDate("2026-03-04")` reads the API string, and `toString()` on the value writes it back. The conversion happens once, at the boundary, in one shared helper.
- **The value shown to the user is formatted**, by the field itself, and by one shared `Intl.DateTimeFormat` formatter wherever the date appears as text, never inline in a component.
- The two never mix. A component that sends a display-formatted string, or shows a raw ISO string to a user, is not following this policy.
- A `CalendarDate` has no time and no timezone, so the timezone trap of `new Date("2026-03-04")`, which parses as UTC midnight and is the *previous day* in a negative offset, never arises. **Never convert through `new Date`.**
- A date without a time is a calendar date, not an instant. Do not store it as a timestamp and do not apply a timezone to it.

## The Field and the Trigger

The field looks like every other form control, so a date field and a select in one row read as the same kind of thing. It is `DateField.Group` with a `DatePicker.Trigger` in its `DateField.Suffix`, and the trigger indicator draws HeroUI's calendar icon.

- **The segments show the format**, such as `dd/mm/yyyy`, because the field is segmented. There is no placeholder text to write, and none reading "Select a date".
- **A visible `Label` sits above the field**, and an optional `Description` or `FieldError` below it.
- **An invalid or out-of-range value is `isInvalid` with a `FieldError`**, never a silent reset.

## The Panel

The panel is `DatePicker.Popover`, HeroUI's popover, so it is an overlay under the rules in [[uix.component.md]]: it carries the overlay surface and overlay shadow, escapes a scrolling ancestor, and closes on `Escape` and on an outside press. **Never hand-build it, and never anchor a `position: absolute` panel inside a modal or a sheet**, which clips it.

- **The panel is at least as wide as its trigger.** HeroUI exposes the trigger's width as `--trigger-width`, so the popover takes `className="min-w-[var(--trigger-width)]"`. No JavaScript measures it, and no fixed or maximum width is set on it.
- **Cells divide whatever width they are given.** Never set a fixed cell width or add a media query to the panel.
- On mobile a form field is full width, so the calendar is full width and its day cells get *larger*. That is the behaviour this rule exists for.
- The popover flips and shifts to stay in the viewport. Never position it by hand.
- **The selected day, the focused day, and today are HeroUI's marks.** A project adds a marker on a day with `Calendar.CellIndicator`, and an unavailable day with `isDateUnavailable`, never with a custom cell.

## The Full-Card Month Grid

A month view that fills a card, with events in its cells, is a different surface. HeroUI v3 has no event calendar: its `Calendar` is a compact date picker, and the HeroUI Pro `Agenda` is not part of `@heroui/react`. So this section builds the grid from a `Card` and plain layout, and is the only place it is specified.

- **The grid runs to the card's edge**, with no padding between the outermost cells and the card border. Padding there would put a margin inside a card whose whole purpose is a continuous grid.
- Cells are square, separated by `--line2` hairlines, and the last column drops its right border so the card's own border is not doubled.
- **A cell at a corner of the grid takes the card's radius on that outward corner**, computed as the card radius minus the card's border width so the two curves are concentric. Every other cell stays square.
- **Only the corners the grid actually occupies are rounded.** Where a weekday header row sits above the grid, the grid owns the two bottom corners and the header owns the two top ones.
- **The card clips its content, and clipping alone is not enough.** A selected corner cell draws a fill and a ring, and a square ring cut by the card's curve reads as a rendering fault rather than as a corner, so the cell has to carry the radius itself.

```css
.cal-wrap { overflow: hidden; }
.cal-grid > .cal-sel:nth-last-child(-n + 7):nth-child(7n + 1) {
  border-bottom-left-radius: calc(var(--r-sm) - 1px);
}
.cal-grid > .cal-sel:last-child { border-bottom-right-radius: calc(var(--r-sm) - 1px); }
```

This is the worked example of the edge-to-edge case in the inset rule in [[uix.component.md]], where there is no inset to subtract and the border width is what separates the two curves instead.

- **The selected day uses `--accent-soft` with an inset `--accent` ring**, not a solid fill. A solid fill on a cell this large would dominate the card, and the cell also has to keep showing its contents.
- **Today is marked the same way as in the picker**, so the project carries one visual language for the current day rather than two.

## The Views

HeroUI's `Calendar` has two views: the day grid, and a year picker that the header's `Calendar.YearPickerTrigger` opens over it. There is no separate month view.

| View | Shown by | Title shows | Arrows move by |
| :- | :- | :- | :- |
| Day | `Calendar.Grid` | The month and year of the visible range | One month |
| Year | `Calendar.YearPickerGrid` | The year picker heading | The sliding window of years |

- Picking a year returns to the day grid. **The user is always walked back down to a day**, never left stranded in a year grid.
- The trigger carries `Calendar.YearPickerTriggerIndicator`, so the heading reads as openable rather than as a label.
- **Day names start on the week's first day for the locale.** `firstDayOfWeek` on `Calendar` overrides it where the product requires one, and hardcoding Sunday is wrong half the world.

## Clamp the Year Range

Clamp both the years a user can navigate to and the value the component starts from. `Calendar`, `DatePicker`, and `DateRangePicker` take `minValue` and `maxValue`; `Calendar` defaults them to `1900-01-01` and `2099-12-31`.

Two real failures make this necessary. Without a clamp a user can reach a year no record could hold, and such a date saves without anything rejecting it. Separately, a stored value with a broken year fails to parse, and the field then fails to render for the one record that most needs fixing.

- Pick a range the domain justifies. A birth date needs the past; a contract expiry needs the future. Do not leave the 1900 to 2099 default without checking.
- **Validate the incoming value before rendering.** If `parseDate` throws, fall back to `today(getLocalTimeZone())` so a bad record can still be opened and corrected.
- **`Calendar.YearPickerGrid` takes `visibleYears`**, which defaults to the span between `minValue` and `maxValue` when both are set.
- HeroUI disables a navigation button that has reached the edge. Keep that, so a button that still looks clickable but changes nothing never appears.

## Time Fields

A time of day, such as the start of opening hours or the hour of a scheduled task, is a HeroUI `TimeField` with `hourCycle={24}`, never a native `<input type="time">`.

```tsx
import { Label, TimeField } from "@heroui/react";
import { parseTime } from "@internationalized/date";

<TimeField name="opensAt" hourCycle={24} granularity="minute" defaultValue={parseTime("08:00")}>
  <Label>Opens At</Label>
  <TimeField.Group>
    <TimeField.Input>{(segment) => <TimeField.Segment segment={segment} />}</TimeField.Input>
  </TimeField.Group>
</TimeField>
```

- **The native control follows the operating system's language**, so one form shows `08:00` on one laptop and `8:00 AM` on another, and it looks different on every platform. HeroUI's segmented field is the same everywhere.
- **Always pass `hourCycle={24}`.** Without it HeroUI follows the locale, which is the native control's problem again.
- **The value held is a `Time`**, and the value in the data sent to the API is the 24-hour `HH:MM` string, `00:00` to `23:59`, converted at the boundary with `parseTime` and the shared helper. `granularity` defaults to `minute`; raise it only where seconds genuinely matter. `name` submits an ISO 8601 string.
- **An invalid time is `isInvalid` with a `FieldError`** under the field; use `minValue` and `maxValue` for a window such as opening hours.

## Accessibility

HeroUI's picker is built on React Aria, so the roles, the keyboard map, and the focus handling come with it. What a project still owes:

- **A visible `Label` on every field**, and an `aria-label` on every `Calendar`, such as `Start date`.
- **The keyboard map stays intact**: arrows move by day, `PageUp` and `PageDown` by month, `Enter` or `Space` picks, `Escape` closes, and focus returns to the trigger. Never wrap the picker in a handler that swallows keys.
- **Never rely on the accent fill alone** to show the selected day; HeroUI also exposes it as `isSelected` and `aria-selected`.
- An unavailable date is `isDateUnavailable`, not merely greyed out.
- The trigger is at least 44px tall on a touch screen.

## Do and Do Not

Do:

- Choose native or HeroUI deliberately, using the table, and write down which.
- Hold a `CalendarDate`, send `yyyy-mm-dd`, and format for display through one shared formatter.
- Compose `DatePicker` from `DateField` and `Calendar`, as HeroUI documents it.
- Let `--trigger-width` set the panel's minimum width.
- Set `minValue` and `maxValue`, and validate the incoming value.
- Use `TimeField` with `hourCycle={24}` for a time of day.

Do not:

- Mix native and HeroUI date fields in one project.
- Let a display-formatted string become the value.
- Convert a calendar date through `new Date("yyyy-mm-dd")`.
- Give the panel its own fixed or maximum width, or a fixed cell width.
- Hand-build a date panel, a portal, or a keyboard map.
- Hardcode Sunday as the first day of the week.

## Related Standards

| Document | Owns | Read it for |
| :- | :- | :- |
| [[uix.component.md]] | The tokens, the one 8px radius, and the overlay rules | Why a cell is a mark at `4px` rather than a surface at `8px` |
| [[dropdown.component.md]] | The pickers and the action menu | The other overlay controls that sit beside a date field in a form |
| [[search.component.md]] | Filters and the query underneath them | A date range used as a filter, and why a date is matched exactly |
| [[refresh.component.md]] | The URL state | Why a chosen date survives a reload |
| [[api.rules.md]] | The API contract | The ISO date format the component emits |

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

HeroUI v3 documentation followed by this file: `/docs/react/components/date-picker`, `/docs/react/components/date-range-picker`, `/docs/react/components/calendar`, `/docs/react/components/time-field`.

- [[uix.component.md]]
- [[dropdown.component.md]]
- [[search.component.md]]
- [[refresh.component.md]]
- [[stacks.rules.md]]
