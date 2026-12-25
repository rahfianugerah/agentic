---
tags:
  - kind/rule
  - topic/deploy
  - topic/workflow
---

> Up: [[README.md]]

# Release Standard

> [!important]
> An Android app is released on GitHub as one signed `.apk` on one version tag, with short notes that say what changed, what was fixed, and what it means for the user. No tag, no release.

## Core Requirement

This standard covers the GitHub release of an `.apk`. [[versioning.rules.md]] decides the number and cuts the tag. This file decides what is built, what is checked, what the notes say, and who publishes.

A person who installs an APK by hand has no store to protect them. The release page is all they have to judge whether the file is real, whether to update, and what will be different after.

- **Every release has a tag**, `v` and the version, such as `v1.2.0`. The title is the app and the version, such as `Notes 1.2.0`.
- **The newest version is the one marked Latest**, and its notes cover everything since the tag before it.
- **Publishing is the owner's decision.** An agent prepares every step, and pushes the tag or publishes only on the owner's yes for that version, per [[pr.rules.md]].

## Workflow

```mermaid
flowchart TD
  L["List the commits since the last tag"] --> N["Write the notes"]
  N --> B["Bump the version, merged into main by the owner, then tag that merge commit locally"]
  B --> S["Owner builds the signed APK from the tag and tries it on a phone"]
  S --> Y{"Owner says yes to this version?"}
  Y -->|No| W["Stop, nothing is public"]
  Y -->|Yes| C{"Every APK check passes?"}
  C -->|No| X["Delete the local tag, merge the fix the same way, tag it with the same version"]
  X --> S
  C -->|Yes| P["Push the tag, create the draft"]
  P --> D{"Draft matches what the owner approved?"}
  D -->|No| E["Correct the draft"]
  E --> D
  D -->|Yes| R["Publish as Latest"]
```

**The bump and every fix reach `main` by the owner's pull request**, per [[branch.rules.md]], and the tag goes on the merge commit after a `git pull`. **The tag is pushed only after the APK passes.** A local tag can still be deleted, and a pushed one never can, per [[versioning.rules.md]]. A version nobody received is not used up, so a fix found by a check keeps the number.

**One yes covers one version.** The owner gives it on the notes and the APK they tried, and it holds only while every check passes and the draft matches those notes.

## What the Notes Record

The notes follow the shape of the [Kotlin 2.5.0 release](https://github.com/JetBrains/kotlin/releases/tag/v2.5.0): changes grouped under a heading, each linked to its issue, and a checksum beside the file. Two things differ. Its notes run to about 125,000 characters, and ours fit on one screen where the changes allow. Ours also state the impact.

Start from the full list, so nothing is forgotten:

```bash
git log --format='%h %s' "$(git describe --tags --abbrev=0 --match 'v*')..HEAD"
```

Before the first release there is no tag, and `git describe` stops with `fatal: No names found, cannot describe anything.` Those notes say what the app does, under Added.

Every commit lands in one section, by its effect and not its label:

| The commit | Section |
| :- | :- |
| A `feat` | Added, or Changed when it alters something that already existed |
| A `fix`, whether the user calls it a bug or a patch | Fixed |
| A `perf` | Changed, with the measured number |
| A closed vulnerability, in the app or in a dependency | Security |
| A feature or a supported Android version taken away | Removed |
| A `!` or a `BREAKING CHANGE` footer | Its own section, and Impact as well |
| A `revert` | By what it undoes. A change added and reverted since the last tag is left out |
| `docs`, `style`, `refactor`, `test`, `build`, `ci`, `chore`, or `exp` | Left out, unless a user can notice it |

## The Release Notes Template

Keep this order. Impact and Download are always there, and any other section with nothing in it is deleted.

```markdown
[One sentence: what this version gives the user.]

## Impact

- **Who should update:** [everyone, or the users it concerns, and why].
- **Before updating:** [the step to take, or "Nothing to do"].
- **What behaves differently:** [a breaking change, a new permission, or data that is converted, or "Nothing"].

## Security

- [What was at risk, and that it is closed] ([#31](https://github.com/[owner]/[repo]/issues/31))

## Added

- **[Area]:** [what the user can now do] ([#28](https://github.com/[owner]/[repo]/pull/28))

## Changed

- **[Area]:** [what is different now] ([`a1b2c3d`](https://github.com/[owner]/[repo]/commit/a1b2c3d))

## Fixed

- **[Area]:** [what no longer goes wrong] ([#30](https://github.com/[owner]/[repo]/issues/30))

## Removed

- **[Area]:** [what is gone, and what to use instead]

## Download

| File | Needs | SHA-256 |
| :- | :- | :- |
| `[app]-1.2.0.apk` | Android 10 or later | `[checksum]` |

Signing certificate SHA-256: `[digest]`

**Full changes:** [v1.1.0...v1.2.0](https://github.com/[owner]/[repo]/compare/v1.1.0...v1.2.0)
```

## How an Entry Is Written

One line, at most 20 words, on what the user sees. Never the code that changed.

| Weak | Strong |
| :- | :- |
| Fixed various bugs | Sharing a PDF over 20 MB no longer closes the app |
| Improved performance | The app opens in 0.8 s instead of 2.1 s, measured on one phone |
| Move the camera lifecycle to a ViewModel | Left out, because no user sees it |

- **One change is one entry**, linked to its issue, else its pull request, else its commit.
- **The largest effect comes first** in each section.
- **A security entry names the risk, never the steps to exploit it**, because older versions are still installed. It holds nothing `SECURITY.md` keeps private.
- **A known problem that ships anyway is written under Impact.** Users forgive a stated problem, not a hidden one.
- **English, no emoji, and no banned character**, per [[docs.rules.md]]. No tool or model is credited, and `gh release create --generate-notes` is not used: it lists pull request titles, not effects.
- **The notes live only on the release.** No `CHANGELOG.md` repeats them. The draft text stays outside the repository until it is published.

## Two Numbers in Every APK

| Number | Who reads it | Rule |
| :- | :- | :- |
| `versionName` | The user | The project's version, without the `v`. [[versioning.rules.md]] says which file holds it |
| `versionCode` | Android | A whole number, one higher on every release, never reset, at most 2100000000 |

Both move in the bump commit. **A forgotten `versionCode` is easy to miss**: the new APK still installs, so nothing fails, but Android sees the same version as before.

## The Signing Key

Android installs an update only when its certificate matches the installed app's. So one key signs every release for the life of the app.

> [!danger]
> A lost signing key cannot be replaced. Without it no update ever installs over the app: every user must uninstall it, lose its local data, and start again. The owner keeps a backup in a second safe place before the first release.

- **The keystore and its passwords are secrets**, per [[secret.rules.md]]. They are never in the repository, a log, or a chat, and an agent never opens them.
- **The owner runs the signed build**, or a CI workflow the owner set up, because the build opens the key. The agent gives the command:

```bash
./gradlew :app:assembleRelease
```

- **`app-release-unsigned.apk` means no key was configured.** Gradle still reports success, and no phone installs that file.
- **An Expo project** builds with an `eas.json` profile whose `android.buildType` is `apk`. The default store build is an `.aab`, which a phone cannot install.
- **Whatever is inside an APK is public.** Anyone can unpack it, so it holds no secret, exactly like a frontend bundle.

## Check the APK Before the Tag Is Pushed

Both tools are in the Android SDK and rarely on `PATH`. From `app/build/outputs/apk/release` under the Gradle root, in Git Bash on Windows:

```bash
BT="$LOCALAPPDATA/Android/Sdk/build-tools/36.0.0"
"$BT/apksigner.bat" verify --print-certs app-release.apk
"$BT/aapt2" dump badging app-release.apk
```

On Linux and macOS, `BT` starts from `$ANDROID_HOME`, and the first tool is `apksigner`, without `.bat`.

| Check | Passes when |
| :- | :- |
| Built from the tag | `git describe --tags --exact-match` prints the new tag, and `git status --short` prints nothing |
| Signed | `apksigner` does not print `DOES NOT VERIFY` |
| Signed with the right key | The certificate SHA-256 equals the one in the last release's notes, and the name is not `CN=Android Debug`. The first release has nothing to compare with, so the owner confirms its digest, and its notes become the reference |
| The right version | `aapt2` prints the new `versionName`, and a `versionCode` higher than the last release's |
| A release build | `aapt2` prints no `application-debuggable` line |
| Permissions | Every `uses-permission` line is expected, and a new one is named under Impact |
| It updates | `adb install -r` puts it over the last release on the owner's phone, and the app opens with its data intact. A first release only has to install and open |
| The change itself | The review and the security review passed, and the app's full test suite passes on the tagged commit |

**A debug build passes `apksigner verify`.** It is signed, only with a key every Android SDK creates for itself, so read the certificate name and not just the exit code.

When every check passes, name the file and take its checksum, which goes into the notes with the certificate digest, from the same folder:

```bash
TAG=$(git describe --tags --exact-match --match 'v*')
APK="[app]-${TAG#v}.apk"
cp app-release.apk "$APK"
sha256sum "$APK" > "$APK.sha256"
```

## Draft, Then Publish

A draft is visible only to people who can write to the repository, so the page and its files are complete before anyone else sees them. Once the owner has said yes and every check has passed, from that same folder:

```bash
TAG=$(git describe --tags --exact-match --match 'v*')
APK="[app]-${TAG#v}.apk"
git push origin "$TAG"
gh release create "$TAG" "$APK" "$APK.sha256" --draft --verify-tag --title "[App] ${TAG#v}" --notes-file "[path to the notes]"
```

- **`--verify-tag` stays.** Without it, `gh` creates a missing tag by itself, on whatever the default branch holds at that moment.
- **Only two files are attached**: the APK and its checksum. Never the keystore, a debug build, or `app-release.apk` under its default name.
- **One universal APK is the default.** Where the app is split by processor, each file name ends in its own, such as `-arm64-v8a.apk`, and Download says which phone needs which.

Read the draft back. Its text is the notes the owner approved, with only the checksum and the certificate digest filled in, and it holds the two files:

```bash
TAG=$(git describe --tags --exact-match --match 'v*')
gh release view "$TAG" --json isDraft,body,assets --jq '.isDraft, .body, (.assets[] | .name + " " + .digest)'
```

Then publish, and read back what the public sees:

```bash
TAG=$(git describe --tags --exact-match --match 'v*')
gh release edit "$TAG" --draft=false --latest
gh release view --json tagName,isDraft,assets --jq '.tagName, .isDraft, (.assets[] | .name + " " + .digest)'
```

With no tag given, `gh release view` shows the release marked Latest. It must print the new tag, `false`, and for the APK the same SHA-256 as the notes.

## When a Release Is Wrong

**The next PATCH fixes it.** A published APK is never replaced under the same version, because two different files would then carry one number. Turn on release immutability in the repository settings, and GitHub refuses it as well.

1. Add one line at the top of the broken release's notes: what is wrong, and that the next version fixes it.
2. Fix, bump PATCH, and release again by this standard.
3. Never answer with an older APK. Android refuses to install a lower `versionCode` over a higher one.

A leaked signing key is a security incident: stop releasing and tell the owner at once.

## Definition of Done

- The tag `v<version>` is on `main`, pushed, and matches `versionName`, and `versionCode` went up.
- Every commit since the last tag is in the notes or left out for a reason in the table.
- The notes follow the template, with Impact and Download filled, and each entry is one line with a link.
- Every APK check passed, on the exact file that was uploaded.
- The release is marked Latest, with the APK and its checksum attached, and the digest GitHub shows matches.
- The owner said yes to this version, and no key, password, or debug build is on the release.

## Conflict Resolution

1. Security and privacy requirements
2. Direct user instructions
3. This release standard
4. [[versioning.rules.md]] for the number and the tag
5. Existing project conventions

## Applies To

- [[versioning.rules.md]]
- [[commit.rules.md]]
- [[branch.rules.md]]
- [[pr.rules.md]]
- [[docs.rules.md]]
- [[secret.rules.md]]
- [[security.rules.md]]
- [[testing.rules.md]]
- [[repository.rules.md]]
- [[deploy.rules.md]]
- [[stacks.rules.md]]
- [[security.template.md]]
