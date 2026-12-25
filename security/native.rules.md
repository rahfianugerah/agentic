---
tags:
  - kind/rule
  - topic/security
---

> Up: [[security.rules.md]]

# Code Safety Standard

Memory, concurrency, elevated rights, and the parsers in between: the flaws that live in the code itself rather than at its edges. It is part of [[security.rules.md]], whose operating rules, severity, and conflict order apply here.

## Workflow

```mermaid
flowchart TD
  N["New code"] --> M{"Needs a language without memory safety?"}
  M -->|No| S["Written in a memory-safe one"]
  M -->|Yes| H["Smallest possible part, hardened build, sanitizers on"]
  H --> F["Fuzzed for every input it parses"]
  S --> R{"Runs with raised rights?"}
  F --> R
  R -->|Yes| L["Split: a small raised part, a large ordinary one"]
  R -->|No| D["Reviewed and released"]
  L --> D
```

## 13. Memory Management

- Apply input and output control for untrusted data.
- Verify the buffer is as large as specified.
- With byte-count copy functions such as `strncpy()`, remember equal source and destination sizes may leave the string non-NULL-terminated.
- Check buffer boundaries in loops to avoid writing past allocated space.
- Truncate input strings to a reasonable length before copy or concatenation.
- Close resources explicitly rather than relying on garbage collection, including connections and file handles.
- Use non-executable stacks where available.
- Avoid known-vulnerable functions such as `printf`, `strcat`, and `strcpy`.
- Free allocated memory at function completion and at every exit point.

## 14. General Coding Practices

- Prefer tested, approved managed code over new unmanaged code for common tasks.
- Use task-specific built-in APIs for operating system tasks; never issue commands directly to the operating system, especially through a command shell.
- Use checksums or hashes to verify the integrity of interpreted code, libraries, executables, and configuration files.
- Use locking or synchronization to prevent race conditions and simultaneous-request hazards.
- Protect shared variables and resources from inappropriate concurrent access.
- Explicitly initialize all variables and data stores at declaration or before first use.
- When running with elevated privileges, raise them as late as possible and drop them as soon as possible.
- Understand the language's numeric representation to avoid calculation errors: byte size, precision, signed and unsigned, truncation, casting, NaN, overflow and underflow.
- Never pass user-supplied data to a dynamic execution function.
- Restrict users from generating new code or altering existing code.
- Review all secondary applications, third-party code, and libraries for business necessity and safe functionality.
- Implement safe updating: sign code cryptographically, verify signatures on the client, and transfer over encrypted channels.

## Choose the Language First

- **New code that parses untrusted data is written in a memory-safe language.** C and C++ need a stated reason, and stay as small as that reason.
- `unsafe` in Rust, `ctypes` in Python, and a native module in Node are the same exception. Each has a comment saying what keeps it sound, and a second reviewer.

## Hardened Builds

A release build of native code carries every protection its toolchain offers, and the build fails when one is missing.

| Toolchain | Settings |
| :- | :- |
| GCC, Clang | `-D_FORTIFY_SOURCE=3 -fstack-protector-strong -fstack-clash-protection -fcf-protection=full -fPIE -pie -Wl,-z,relro,-z,now -Wl,-z,noexecstack` |
| MSVC | `/GS /guard:cf /DYNAMICBASE /HIGHENTROPYVA /NXCOMPAT /CETCOMPAT` |

- Treat compiler warnings as errors, and run static analysis on every change.
- Never turn a protection off for the whole program because one part breaks. Fix the part.
- Keep symbols out of the release and in private storage, so a crash can be read and an attacker gets no map.

## Fuzz Every Parser

- **Every function that reads a format from outside has a fuzz target**, in native and in managed code, with the address and undefined-behaviour sanitizers on where the language has them.
- It runs for a few minutes on every change and for hours every week. The inputs it found stay in the repository as tests.
- **A crash on hostile input is a security bug until shown otherwise.** Fix the cause and search for the same pattern elsewhere. A check added at the one crashing line is a patch.

## Check and Use Together

Between checking a file and opening it, someone else can swap it.

- Open first, then ask the open file, not its name: `fstat` on the descriptor, never `stat` and then `open`.
- Refuse to follow a link with `O_NOFOLLOW`, create with `O_CREAT | O_EXCL`, and walk a path with `openat` from a directory that is already open.
- Create a temporary file with the library's own function, such as `mkstemp`, in a directory only this user can write to.
- Replace a file by writing a new one and renaming it over the old one.
- A raised process never acts on a path an ordinary user can change.

## Raised and Desktop Programs

- **Split the program**: a small part with raised rights and a narrow list of requests, and everything else without. The raised part checks who is asking and every argument.
- Load a library by its full path, and quote every service path. Neither the program's folder nor its settings are writable by an ordinary user.
- Give a named pipe, a socket, and shared memory an access list. A port on `localhost` is open to every program and every web page on that machine, so it needs a token and an origin check.
- An update is signed, and its signature and its version are checked before it runs. An older version is refused.
- **Read the keyboard, the screen, the clipboard, the camera, or the microphone only while the feature that needs it is in use**, with a visible sign, and never store the raw input.
- A crash dump can hold every secret in memory. It is encrypted, kept private, and off by default in a release.

## Definition of Done

- Every use of an unsafe language or feature has a reason, and is the smallest it can be.
- The release binary passes a hardening check in the build.
- Every parser of outside data has a fuzz target that runs on every change.
- No file is checked by name and then opened by name.
- Nothing raised trusts a path, a library, or a message an ordinary user can change.

## Related

- [[security.rules.md]]
- [[codes.rules.md]]
- [[input.rules.md]]
- [[supply.rules.md]]
- [[testing.rules.md]]
