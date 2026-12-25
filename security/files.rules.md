---
tags:
  - kind/rule
  - topic/security
---

> Up: [[security.rules.md]]

# File and Upload Security Standard

An uploaded file is a program written by a stranger, for whatever opens it next. It is part of [[security.rules.md]], whose operating rules, severity, and conflict order apply here. Compression and storage formats are in [[media.rules.md]], and the shape of a path in [[path.rules.md]].

## Workflow

```mermaid
flowchart TD
  U["Upload from a signed-in user"] --> Q["Quarantine, under a new random name"]
  Q --> T{"Type by content on the allowlist, and size within the cap?"}
  T -->|No| X["Deleted, 415 or 413"]
  T -->|Yes| R["Rebuilt: re-encoded, metadata and active content removed"]
  R --> S{"Scan clean?"}
  S -->|No| X
  S -->|Yes| P["Published to private storage on another origin"]
  P --> G["Served through an authorized, short-lived link"]
```

## 12. File Management

- Never pass user-supplied data directly to a dynamic include function.
- Require authentication before allowing file upload.
- Limit uploadable file types to those needed for business purposes.
- Validate uploaded file type by inspecting file headers, not the extension alone.
- Do not save uploaded files in the application's web context; use a content server or a database.
- Prevent or restrict upload of any file the web server could interpret or execute.
- Turn off execution privileges on upload directories.
- Implement safe uploading on UNIX via a mounted logical drive or a chroot.
- When referencing existing files, use an allow-list of names and types, rejecting or defaulting on a mismatch.
- Never pass user-supplied data into a dynamic redirect; if unavoidable, accept only validated relative-path URLs.
- Do not pass directory or file paths; use index values mapped to a predefined path list.
- Never send absolute file paths to the client.
- Ensure application files and resources are read-only.
- Scan user-uploaded files for viruses and malware.

## Files and Paths

These extend [[media.rules.md]], which owns the upload feature itself, and [[path.rules.md]], which owns the shape of a path before any input reaches it.

- **Never build a filesystem path from a client-supplied name.** Generate a new server-side name, such as a UUID, and store the original name as a label only.
- Reject a path segment containing `..`, a leading separator, a null byte, or an absolute path, and resolve the final path to confirm it is still inside the intended directory.
- Determine the file type from its content, not from its extension or its `Content-Type` header.
- Serve an upload with `Content-Disposition: attachment` and a non-executable content type, so an uploaded HTML or SVG file cannot run in the app's own origin.
- Store uploads outside the web root, and require authentication on the endpoint that serves them.

## Quarantine, Rebuild, Publish

- **A new upload lands where nothing serves it and nothing runs it.** It is published only after every check passes, and a check that crashes counts as a failure.
- **Three things must agree**: the extension, the content, and the type on the allowlist. A file that is valid as two types is refused.
- **Rebuild rather than inspect.** Re-encode a picture, flatten a document, and drop scripts, macros, embedded files, and external links. A scanner finds what is known; a rebuild removes what is not.
- **SVG and HTML are programs.** Turn an SVG into a bitmap, or refuse it. Refuse an office file with macros.
- Refuse a name the server gives meaning to, such as `.htaccess`, `web.config`, or anything that starts with a dot.
- **Cap what the file becomes, not only what it weighs**: pixels, pages, rows, duration, and unpacked size. A small file can open into gigabytes.

## Archives

- Check each entry's final path before writing it, and refuse one that leaves the target folder.
- Refuse links, devices, and absolute paths inside an archive.
- Cap the number of entries, the total unpacked size, the ratio, and the nesting, and stop while unpacking, not after.

## Converters

A program that opens a user's file is where the next vulnerability will be, so it is treated as already broken.

- It runs apart from the application, as its own unprivileged user, with no secret, no network, a read-only file system, and limits on time, memory, and processes.
- It is one of the first things patched. Turn off every format and every external helper the project does not need.
- It gets one file in and gives one file out, and its output is checked like an upload.

## Serving Files

- Serve user files from **another registrable domain**, not a subdomain of the application, with `X-Content-Type-Options: nosniff` and no cookie.
- **A signed link names one object and one method, and lives at most 60 seconds.** An upload link also fixes the type and the size, and works once. The right to the object is checked when the link is made, per [[access.rules.md]].
- Storage is private. No bucket lists its content, and no link is guessable.
- The application's own files are read-only to the account it runs as.

## Definition of Done

- Every upload passes quarantine, a content check, a rebuild, and a scan before anyone can open it.
- Tests upload a renamed script, a file of two types, an archive that climbs out of its folder, and one that unpacks past the cap, and each is refused.
- Every converter runs with no network and no secret, under limits.
- User files are served from another domain, through links that expire within 60 seconds.

## Related

- [[security.rules.md]]
- [[media.rules.md]]
- [[path.rules.md]]
- [[access.rules.md]]
- [[input.rules.md]]
