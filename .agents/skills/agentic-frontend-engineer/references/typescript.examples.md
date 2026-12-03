> Up: [[../SKILL.md]]

# TypeScript Examples

An example of one standard's language rules: how a frontend written in TypeScript keeps impossible states out of its types, so the compiler catches what a review would miss. `frontend-engineer` follows it when the project's code is TypeScript, beside the procedure of its brief. The project's own `codes.rules.md` and `stacks.rules.md` win where they differ, and a pattern the project already uses wins over a new one.

The examples use an order screen, a React component, and zod as the schema library. Swap in whatever the project already uses.

## The Rules

| Rule | In short |
| :- | :- |
| One tag per variant | A value with several shapes is a union of object types that share one literal field, such as `kind`. Never one object whose optional fields can contradict each other |
| Brand what can be swapped | An ID or a unit that a plain `string` or `number` could stand in for gets a brand. Only a guard that checks the value creates one |
| Make the bad value unwritable | Choose the shape in which the illegal case cannot be built: a non-empty tuple, a start plus a duration |
| Strengthen only where it lies | Keep `T[]` while every use of it is total. Tighten it where the loose type forces a `!`, a cast, or a "cannot happen" throw |
| `unknown` at the edge | Data from outside the code is `unknown` until parsed. `any` is never written |
| The schema owns the shape | External data is parsed by the schema library the project already uses, and the type is inferred from the schema. No hand-written field-by-field guard beside it, and no new schema dependency for one guard |
| No `as` | A cast is a claim the compiler cannot check. Cast only what a parse has proven, and use `satisfies` to check a literal without widening it |
| Narrow in order | A tag `switch` first, then `in`, then `typeof` or `instanceof`, then a type guard, and `as` last |
| A guard checks what its name says | An `isX` or `hasX` guard returns true only when the value really is one. A guard that lies is worse than a cast, because its name says it is safe |
| Every case handled | A `switch` on a tag ends in a `default` that assigns the value to `never`, so a new variant fails the build |
| Parse once, at the boundary | The API client turns a response into a named type. Code past it trusts that type and never parses again |
| Derive before declaring | A shape the contract's types already hold is taken with `Pick`, `Omit`, `ReturnType`, or `Awaited`, never typed again by hand |
| Objects for arguments | Two arguments of one type go in one object, so a swap cannot compile. Not on a hot path, such as a per-frame render or a parser |
| No stray output | Shipped code writes no `console.log`. A diagnostic goes through the logger the project uses |

## A Screen's States

Every state the agent must build is one variant, so a screen cannot be loading and failed at once, and a ready list cannot be empty.

```ts
// Contradictions compile: loading with an error, ready with no rows.
type OrdersView = { loading: boolean; error?: string; orders?: Order[] };
```

```tsx
type NonEmpty<T> = [T, ...T[]];

type OrdersView =
  | { kind: "loading" }
  | { kind: "empty" }
  | { kind: "forbidden" }
  | { kind: "failed"; message: string }
  | { kind: "ready"; orders: NonEmpty<Order> };

function OrdersBody({ view }: { view: OrdersView }) {
  switch (view.kind) {
    case "loading":
      return <OrdersSkeleton />;
    case "empty":
      return <EmptyOrders />;
    case "forbidden":
      return <NoAccess />;
    case "failed":
      return <LoadError text={view.message} />;
    case "ready":
      return <OrderTable rows={view.orders} />;
    default: {
      const unhandled: never = view;
      return unhandled;
    }
  }
}
```

Add a `{ kind: "archived" }` variant, and the build fails at `unhandled` until the screen draws it.

## Branded IDs

```ts
type OrderId = string & { readonly __brand: "OrderId" };
type CustomerId = string & { readonly __brand: "CustomerId" };

const ORDER_ID = /^ord_[0-9a-z]{12}$/;

function isOrderId(value: string): value is OrderId {
  return ORDER_ID.test(value);
}

function openOrder(id: OrderId): void {
  navigate(`/orders/${id}`);
}

openOrder(customer.id); // does not compile: a CustomerId is not an OrderId
```

## Shapes That Cannot Be Wrong

```ts
function isNonEmpty<T>(items: T[]): items is NonEmpty<T> {
  return items.length > 0;
}

// A delivery slot cannot end before it starts: its end is derived, never stored.
type DeliverySlot = { start: Date; minutes: number };
```

Keep the loose type while it is honest, and tighten it where it forces a lie:

```ts
const subtotal = (lines: Line[]) => lines.reduce((sum, line) => sum + line.amount, 0); // empty is 0: keep Line[]

// The `!` claims an address that nothing checked.
function defaultAddress(addresses: Address[]): Address {
  return addresses[0]!;
}

// The input carries the fact now, and the `!` is gone.
function defaultAddress(addresses: NonEmpty<Address>): Address {
  return addresses[0];
}
```

## Parse at the Boundary

The API client is the one place a response is checked. Everything past it receives a named type.

```ts
import { z } from "zod";

const OrderSchema = z.object({
  id: z.string().regex(ORDER_ID),
  status: z.enum(["draft", "paid", "shipped"]),
  total: z.number().nonnegative(),
});

type OrderDto = z.infer<typeof OrderSchema>;

async function fetchOrder(id: OrderId): Promise<OrderDto> {
  const response = await api.get<unknown>(`/api/v1/orders/${id}`);
  return OrderSchema.parse(response.data);
}
```

Use `safeParse` where a failure is an expected branch, such as a form the user is still filling in, and `parse` where it is a broken contract.

## No Casts

```ts
// The compiler takes the cast on trust.
const message = event.data as WidgetMessage;

// The parse proves it, or the error says what was wrong.
const message = WidgetMessageSchema.parse(event.data);
```

`satisfies` checks a literal and keeps its keys exact. Add a status to the schema, and this map fails to compile until it has a tone for it:

```ts
const statusTone = {
  draft: "default",
  paid: "success",
  shipped: "accent",
} satisfies Record<OrderDto["status"], Tone>;
```

## Derive Before Declaring

```ts
// A second copy of the contract, which drifts the day the API changes.
type OrderRow = { id: string; status: string; total: number };

// Taken from the type the contract already has.
type OrderRow = Pick<OrderDto, "id" | "status" | "total">;
type OrderPage = Awaited<ReturnType<typeof fetchOrders>>;
```

## Objects for Arguments

```ts
// Swap the two dates, and it still compiles.
exportOrders(from, to, "csv");

// Each value is named at the call.
exportOrders({ from, to, format: "csv" });
```

## Related

- [[../SKILL.md]]
- [[build.md]]
- [[citations.md]]
