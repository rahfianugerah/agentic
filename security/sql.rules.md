---
tags:
  - kind/rule
  - layer/database
  - topic/security
---

> Up: [[security.rules.md]]

# Database Security Standard

How the database is reached, what the application may do there, and why no value ever becomes SQL text. It is part of [[security.rules.md]], whose operating rules, severity, and conflict order apply here. Schema, migrations, and backups are in [[database.rules.md]].

## Workflow

```mermaid
flowchart TD
  Q["A query that uses a request value"] --> T{"Is it a value or an identifier?"}
  T -->|Value| B["Bound as a parameter"]
  T -->|Identifier| A{"On the allowlist in code?"}
  A -->|No| X["422"]
  A -->|Yes| B
  B --> R["Runs as the application role, scoped to the caller"]
```

## 11. Database Security

- Use strongly typed parameterized queries.
- Apply input validation and output encoding including meta-characters, and do not run the command if these fail.
- Ensure variables are strongly typed.
- Access the database with the lowest possible privilege level.
- Use secure database credentials.
- Never hard-code connection strings; store them encrypted in a separate configuration file on a trusted system.
- Use stored procedures to abstract data access and allow removing base-table permissions.
- Close database connections as soon as possible.
- Remove or change all default database administrator passwords, and use strong passwords or multi-factor authentication.
- Turn off unnecessary database functionality to reduce the surface area.
- Remove default vendor content, such as sample schemas.
- Disable default accounts not required by business needs.
- Connect with different credentials for each trust distinction: user, read-only, guest, administrator.

## SQL Injection

> [!danger]
> A user value that reaches SQL as text rather than as a bound parameter is an injection, whatever built the string. This is the single highest-cost prohibition here, because one such line reads the whole database.

The stack runs SQLAlchemy 2.x on PostgreSQL, per [[stacks.rules.md]]. Used normally it is safe; the failures come from stepping around it.

Build queries with the ORM expression API, which parameterizes automatically:

```python
stmt = select(User).where(User.email == email)          # correct
```

When raw SQL is genuinely required, use `text()` with bound parameters, never string formatting:

```python
db.execute(text("SELECT * FROM users WHERE email = :email"), {"email": email})   # correct
db.execute(text(f"SELECT * FROM users WHERE email = '{email}'"))                 # forbidden
```

- The rule covers every way a string is joined: an f-string, `%`, `.format()`, `+`, and `str.join`. If a user value reaches SQL text rather than a parameter dictionary, it is an injection.
- **An identifier cannot be bound.** A table name, a column name, a sort column, and a sort direction that come from a request are matched against an allowlist in code, and anything not on the list is rejected:

```python
SORT_COLUMNS = {"name": User.name, "created_at": User.created_at}
column = SORT_COLUMNS.get(sort_by)
if column is None:
    raise HTTPException(422, "Unknown sort column")
```

- `LIMIT` and `OFFSET` are integers validated to a range, never interpolated text. Cap the page size, per [[api.rules.md]].
- Escape `%`, `_`, and `\` in a value used inside a `LIKE` or `ILIKE` pattern. Unescaped, a user's `%` turns a prefix search into a full scan, which is a denial of service on a large table. See [[search.component.md]] for the search path itself.
- Never let a request choose a raw SQL fragment, a `WHERE` clause, or a JSON path expression, however convenient the filter API becomes.
- Grant the app's database role only what it needs. It does not need superuser, and it does not need `DROP` on tables it only reads.

## Past the First Query

- **A value read back from the database is still untrusted.** A name stored safely and later joined into a query is an injection with a delay, so the rule above holds for every query, not only the one behind a form.
- **A stored procedure that builds SQL inside itself is the same bug in another place.** It binds its parameters too, and quotes an identifier with the database's own function.
- **Know the escape hatches and search for them in review**: `text()`, `literal_column()`, `from_statement()`, a string passed to `order_by()`, `exec_driver_sql()`, and a raw cursor.
- **One statement per call.** Keep multiple statements in one call off in the driver.
- **The client never sees a database error.** It gets the standard error format, per [[api.rules.md]], and the server log gets the detail.
- **A web application firewall is not a fix for an injection.** It is a second layer in front of a query that is already safe.

## Roles and Reach

- **Three roles at least**: one that owns the schema and runs migrations, one the application uses, and one that only reads. The application role owns no table and creates none.
- **Remove what reaches past the data**: server-side file access, program execution such as `COPY ... PROGRAM` or `xp_cmdshell`, links to other databases, and untrusted procedural languages.
- **Row-level security is the second layer in a system with tenants**, under the scoped query of [[access.rules.md]], never instead of it.
- **Set a statement timeout and a connection limit per role**, so one expensive request cannot hold the database.
- **The database has a private address only**, and the client verifies its certificate and its name, as `sslmode=verify-full` does in PostgreSQL, or connects through the provider's authenticated connector, per [[deploy.rules.md]].
- **A person connects through a named account**, for a stated reason, for a limited time, and it is logged. Nobody shares the application's role.
- **Alert on the shape of an attack**: a burst of syntax errors, a query returning far more rows than usual, or the application role reading a system catalogue.

## Definition of Done

- No SQL text holds a request value, a stored value, or an unlisted identifier, stored procedures included.
- The application's role cannot change the schema, read a file, or run a program.
- The database is unreachable from the public internet, and its certificate is verified.
- A test puts a quote and a comment marker into every text field that reaches a query.

## Related

- [[security.rules.md]]
- [[database.rules.md]]
- [[input.rules.md]]
- [[access.rules.md]]
- [[search.component.md]]
