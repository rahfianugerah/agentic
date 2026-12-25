---
tags:
  - kind/rule
  - layer/infra
  - topic/security
---

> Up: [[security.rules.md]]

# Infrastructure Security Standard

Servers, containers, clusters, cloud projects, and networks: the ground everything else stands on. It is part of [[security.rules.md]], whose operating rules, severity, and conflict order apply here. How a service is deployed is in [[deploy.rules.md]].

## Workflow

```mermaid
flowchart TD
  R["A new resource"] --> P["Private, encrypted, and logged by default"]
  P --> I["Its own identity, with the fewest rights"]
  I --> N["Reaches only what it is allowed to reach"]
  N --> S{"Scan finds a drift or a gap?"}
  S -->|Yes| F["Fixed in the code that creates it"]
  F --> P
  S -->|No| K["Patched on schedule, reviewed every quarter"]
```

## 10. System Configuration

- Run the latest approved versions of servers, frameworks, and components.
- Apply all patches issued for the versions in use.
- Turn off directory listings.
- Restrict web server, process, and service accounts to least privilege.
- Fail securely when exceptions occur.
- Remove all unnecessary functionality and files.
- Remove test code and non-production functionality before deployment.
- Prevent directory-structure disclosure in `robots.txt` by isolating non-public directories under one parent and disallowing that parent.
- Define which HTTP methods the application supports and how they differ per page.
- Disable unnecessary HTTP methods, and protect any required file-handling methods with vetted authentication.
- Configure HTTP 1.0 and 1.1 handling consistently, or understand the differences.
- Strip unnecessary operating system, server version, and framework details from HTTP response headers.
- Make the security configuration store output in human-readable form to support auditing.
- Implement an asset management system and register components and software in it.
- Isolate development environments from the production network, granting access only to authorized groups.
- Implement a change-control system to manage and record code changes in development and production.

## Hosts

- **Patch on a clock**: an actively exploited flaw within 48 hours, a critical one within 7 days, and the rest within 30.
- Sign in by key or certificate, never by password, and never as `root` or the built-in administrator.
- **Remove the easy ways up.** On Linux: no broad `sudo` rule and none that can start a shell, no unneeded SUID file, no scheduled job or service file an ordinary user can write, and `root_squash` on NFS. On Windows: quoted service paths, service folders ordinary users cannot write, and a different local administrator password on every machine.
- Run each service as its own user, with the restrictions its service manager offers.
- Watch the files, the scheduled jobs, the start-up entries, and the accounts for change, and compare with the code that built the host.
- Endpoint protection is on, cannot be turned off locally, and raises an alert when it goes quiet.
- **Rebuild a compromised host, never clean it.**

## Containers

- Runs as a numbered non-root user, with a read-only root file system, all capabilities dropped, `no-new-privileges`, and the default seccomp profile.
- **Never `--privileged`, never the host's network or process space, and never the container engine's socket inside a container.** Each of the three is the host.
- Limits on memory, CPU, and processes.
- A small base image, with no compiler, no package manager, and no shell where the program allows it.
- No secret in a layer, a build argument, or the image's environment.

## Kubernetes

- The `restricted` Pod Security level on every namespace, with each exception written down. No `hostPath`, `hostPID`, or `hostNetwork`.
- **No wildcard in a role, and no `escalate`, `bind`, or `impersonate`.** The right to create pods or read secrets in a namespace is the right to everything in it.
- The service account token is not mounted unless the workload calls the cluster.
- A default-deny network policy in every namespace, in both directions.
- The API server and the kubelet are private and authenticated, the read-only kubelet port is off, and secrets are encrypted at rest.
- Admission refuses an unsigned image and an image without a digest.

## Cloud

- **Each workload has its own identity with rights on named resources.** No wildcard, no basic owner or editor role, and no key file.
- **The right to give rights is the highest right there is.** Watch who can pass a role, act as a service account, or change a policy.
- Storage, snapshots, images, and databases are private, enforced by an organization policy rather than by care.
- The metadata service needs a session token, as version 2 does on AWS, and is unreachable from a container that does not need it.
- Audit logs are on in every region and project, and go to a separate one.
- The root or organization owner account has a hardware key, no access key, and an alert on every use.
- Everything is created from code, and a daily check compares the code with what exists.
- Delete a DNS record before the resource it points to.

## Networks

- **Deny by default, inbound and outbound**, and segment so that one lost machine is not the network. Administration, servers, offices, guests, and devices are apart.
- Being inside the network grants nothing. Every service still checks who is calling.
- Remote access goes through an identity-aware proxy or a VPN with a phishing-resistant factor. No remote desktop, SSH, or database port faces the internet.
- **On an office network, turn off what answers strangers**: LLMNR, NetBIOS name service, WPAD, and SMB version 1. Require signing for SMB and LDAP.
- Switches use DHCP snooping, dynamic ARP inspection, router advertisement guard, and port authentication.
- DNS goes through the project's own resolvers, which log and block. Wireless rules are in [[device.rules.md]].

## A Windows Domain

- **Three separate tiers of administrator**: the domain, the servers, and the workstations. A higher account never signs in on a lower machine.
- Service accounts are managed ones with long random passwords. No service account is a domain administrator.
- Turn off NTLM where possible, RC4 in Kerberos, and unconstrained delegation, and require pre-authentication for every account.
- Credential Guard is on, and sensitive accounts are protected users that cannot be delegated.
- Review certificate templates: none lets a requester name another person as its subject.
- Alert on a change to an administrators group, a new trust, a replication request from a machine that is not a domain controller, and a cleared log.

## Recovery

- At least one backup is offline or cannot be changed for its retention period, under credentials the main environment does not hold.
- **A restore is practised every quarter**, and its time is written down.

## Definition of Done

- Every host is inside its patching window, and nothing administrative faces the internet.
- Every container is non-root and read-only with no added capability, and none reaches the engine's socket.
- No role holds a wildcard, and no workload uses a key file.
- Nothing in storage is public except what is listed as public.
- Traffic is denied by default in both directions, and a scan from outside confirms it.
- A restore was practised this quarter.

## Related

- [[security.rules.md]]
- [[deploy.rules.md]]
- [[deploy.cloud.md]]
- [[privacy.rules.md]]
- [[supply.rules.md]]
- [[device.rules.md]]
