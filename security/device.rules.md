---
tags:
  - kind/rule
  - topic/security
---

> Up: [[security.rules.md]]

# Mobile, Device, and Wireless Security Standard

An app, a gadget, or a radio is in someone else's hands. Everything inside it can be read, and everything it sends can be recorded. It is part of [[security.rules.md]], whose operating rules, severity, and conflict order apply here. Publishing an app is in [[release.rules.md]].

## Workflow

```mermaid
flowchart TD
  D["An app or a device"] --> A["Assume its code and its storage are read"]
  A --> S["No shared secret inside, one identity each"]
  S --> C["Every message authenticated, fresh, and encrypted"]
  C --> V["The server checks everything again"]
  V --> U["Signed updates for its whole life"]
```

## Mobile Apps

- **Nothing in the package is secret.** A key, an address, or a check inside the app is public the day it ships. The server holds the key and makes the decision.
- Store a token only in the platform's keystore or keychain, tied to the device and to its unlock. Never in preferences, a file, a log, or a backup.
- **Export no component that does not have to be.** One that is exported checks its caller and every value it receives, and never forwards an intent it was given. A pending intent is immutable and names its target.
- Use verified app links, and treat every link that opens the app as hostile input. A link never performs an action by itself.
- A web view loads only the project's own HTTPS pages, with file access off. A JavaScript bridge is exposed to those pages only.
- Clear-text traffic is off. Pin the certificate only with a backup pin and a way to update it, and never accept a user-added authority in a release.
- Hide sensitive screens from the app switcher and from screen capture, and clear a copied secret from the clipboard.
- **Close the backend's own rules**: a hosted database, a storage bucket, or a push service behind an app denies by default and is tested without the app.
- Ask the platform to attest the app and the device for a sensitive action, as one signal among several. Root detection alone is not a control.
- A release build cannot be debugged, is signed per [[release.rules.md]], and asks only for permissions a visible feature needs.

## Connected Devices

- **Every device has its own identity and its own key**, made at the factory and kept in secure hardware where there is any. No default password, and no password shared by two devices.
- Start-up is verified: each stage checks the signature of the next, and debug ports are closed or locked.
- **Updates are signed, encrypted, and cannot go back to an older version**, and a failed one recovers. State how many years they will come.
- Storage is encrypted, and a reset erases it, so a sold device tells nothing.
- MQTT and similar brokers need TLS and a login per device, and each device may publish and subscribe only to its own topics.
- No service listens that the product does not need. The device starts connections and does not accept them from the internet.
- A command that moves, heats, or unlocks something has limits in the device itself, whatever the network says.

## Wi-Fi

- **WPA3, or WPA2 with AES only where a device cannot do better.** WEP, WPA, TKIP, and WPS are off.
- Protected management frames are required, so a stranger cannot disconnect everyone.
- An office uses WPA-Enterprise with certificates, EAP-TLS, and **every client checks the server's certificate and name.** One that does not hands its password to any access point with the same name.
- A shared password is long, random, and changed when someone leaves. Guests and devices each have their own network that reaches only the internet.
- Update access points and clients, and look for access points that are not yours.
- **A network is never the protection.** Everything on it still uses TLS.

## Bluetooth

- Pair with LE Secure Connections and a number both sides show. Never "just works" pairing for anything that controls, unlocks, or carries personal data.
- Require an encrypted and authenticated link on every sensitive characteristic, and add a challenge of the application's own for an unlock.
- Be discoverable only while pairing, rotate the address, and turn off old profiles and legacy pairing.
- **Being near is not proof.** A signal can be relayed, so an unlock measures the time it takes or asks the person.

## Other Radios

| Radio | Rule |
| :- | :- |
| LoRaWAN | Version 1.1 where possible, join over the air with a key per device, and frame counters checked and never reset |
| Zigbee | Install codes for joining, never the well-known default key, and joining closed after setup |
| Thread, Matter | Commission with the device's own code, check its attestation, and close the window after |
| Z-Wave | S2 only, with the device's code checked. S0 and unencrypted joining are off |
| Sub-GHz remotes | A rolling code with authentication. A fixed code is a recording waiting to be played |
| Any | A counter or a time in every message, and a repeated one refused |

- Expect jamming. A sensor that goes silent raises an alarm, and a lock fails to its safe state.

## Definition of Done

- The package or the firmware was opened and searched, and holds no secret.
- Every device has its own identity, and losing one changes nothing for the others.
- Updates are signed, cannot go back, and were tested failing halfway.
- A recorded message played again is refused.
- Exported components, links, and the backend's own rules were each tested by a caller that is not the app.

## Related

- [[security.rules.md]]
- [[release.rules.md]]
- [[infrastructure.rules.md]]
- [[crypto.rules.md]]
- [[identity.rules.md]]
- [[pwa.rules.md]]
