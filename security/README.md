> Up: [[README.md]]

# Security

The detail of [[security.rules.md]], one file per subject. **Start with [[awareness.rules.md]] on every new project**, then read each file it names for that project. All of them belong to the security floor, so they apply in every project agentic works on, whatever standard that project runs on.

| File | Owns |
| :- | :- |
| [[awareness.rules.md]] | Day zero for every new project, the files that apply, the threats to assume, what people keep in mind, and what to do when something happens |
| [[input.rules.md]] | Validation, encoding, command execution, deserialization, templates, parsers, and ambiguous input |
| [[sql.rules.md]] | How the database is reached, SQL injection, and the roles behind it |
| [[web.rules.md]] | Headers, the content policy, scripting, request forgery, redirects, server-side requests, and caches |
| [[identity.rules.md]] | Passwords, second factors, recovery, tokens, OAuth, and sessions |
| [[access.rules.md]] | Who may touch what, business flows, races, automation, and administrators |
| [[crypto.rules.md]] | Password storage, encryption at rest, one algorithm per purpose, and TLS |
| [[privacy.rules.md]] | Errors, logs, personal data, the audit trail, alerts, and data leaving the system |
| [[endpoint.rules.md]] | REST, GraphQL, gRPC, WebSocket, webhooks, limits, and keys between services |
| [[files.rules.md]] | Uploads, archives, converters, and how a user's file is served |
| [[supply.rules.md]] | Secrets in configuration, packages, registries, the pipeline, and what is shipped |
| [[infrastructure.rules.md]] | Hosts, containers, Kubernetes, cloud, networks, a Windows domain, and recovery |
| [[native.rules.md]] | Memory, concurrency, hardened builds, fuzzing, and raised or desktop programs |
| [[model.rules.md]] | Prompt injection, tools, retrieval, training data, answers, and coding agents |
| [[device.rules.md]] | Mobile apps, connected devices, Wi-Fi, Bluetooth, and other radios |

`env.rules.md`, `secret.rules.md`, and `data.rules.md` complete the floor and stay in `rules/`: [[env.rules.md]], [[secret.rules.md]], and [[data.rules.md]].

## Where the Rules Come From

- **The OWASP checklist and the stack controls** were in one file before, and moved here word for word. Nothing was dropped.
- **The stricter controls** were derived from Claude-Red, a public library of attack techniques. Each technique was read for one question: what would have stopped it? Only that answer is here, in this repository's own words. No payload, evasion method, or attack tool was carried over.
- **The official standards** cited below settle the numbers and the names.

| Claude-Red category | Its topics | Answered in |
| :- | :- | :- |
| `web` | Business logic, deserialization, file upload, GraphQL, object references, open redirect, parameter pollution, race conditions, remote code execution, request smuggling, SQL injection, server-side requests, templates, firewall bypass, scripting, XML | [[access.rules.md]], [[input.rules.md]], [[files.rules.md]], [[endpoint.rules.md]], [[web.rules.md]], [[sql.rules.md]] |
| `api`, `auth` | API abuse, API security, JWT, OAuth | [[endpoint.rules.md]], [[identity.rules.md]] |
| `ai` | Attacks on models and agents | [[model.rules.md]] |
| `crypto` | Attacks on ciphers and on TLS | [[crypto.rules.md]] |
| `supply-chain`, `cicd` | Dependency confusion, hostile packages, pipelines, and their secrets | [[supply.rules.md]] |
| `cloud`, `container` | Cloud identities, container escape, Kubernetes | [[infrastructure.rules.md]] |
| `active-directory`, `network-attacks`, `privesc`, `post-exploitation` | Domains, networks, raised rights, lateral movement, persistence, data theft | [[infrastructure.rules.md]], [[privacy.rules.md]] |
| `infrastructure` | Initial access, detection evasion, keyloggers, shellcode, Windows boundaries | [[awareness.rules.md]], [[infrastructure.rules.md]], [[native.rules.md]] |
| `exploit-dev`, `fuzzing` | Memory corruption, mitigations, check-and-use races, crash analysis, fuzzing | [[native.rules.md]] |
| `forensics` | Hiding traces, command channels | [[privacy.rules.md]], [[infrastructure.rules.md]] |
| `mobile`, `iot`, `wireless` | Apps, firmware, Wi-Fi, Bluetooth, and other radios | [[device.rules.md]] |
| `recon`, `social-engineering` | Public traces, phishing, pretexts | [[awareness.rules.md]] |
| `utility` | Fast checks, and how a finding is reported | [[security.rules.md]], in its severity and output format |

**Limits of this reading.** Its pages on remote code execution and on SQL injection could not be opened, so those two topics rest on the existing rules and on the OWASP cheat sheets instead. How to build an exploit, an implant, or a command channel has no rule here, because a defender needs the control and not the tool.

## Citations

One BibTeX entry per file, naming the standard it follows most closely, after four sources that several files share.

```bibtex
@misc{security_source_claude_red,
  title={Claude-Red},
  author={SnailSploit and Kai Aizen},
  year={2026},
  url={https://github.com/SnailSploit/Claude-Red/blob/6196ba7464662de34e8744d359f175d1a7bca530/README.md},
  note={Adapted for this repository by rahfianugerah}
}

@misc{security_source_owasp_practices,
  title={OWASP Secure Coding Practices - Quick Reference Guide},
  author={OWASP Foundation},
  url={https://owasp.org/www-project-secure-coding-practices-quick-reference-guide/},
  note={Adapted for this repository by rahfianugerah}
}

@misc{security_source_nist_800_63b,
  title={NIST Special Publication 800-63B},
  author={National Institute of Standards and Technology},
  year={2025},
  url={https://pages.nist.gov/800-63-4/sp800-63b.html},
  note={Adapted for this repository by rahfianugerah}
}

@misc{security_source_rfc_8725,
  title={JSON Web Token Best Current Practices},
  author={Y. Sheffer and D. Hardt and M. Jones},
  year={2020},
  url={https://www.rfc-editor.org/rfc/rfc8725.html},
  note={Adapted for this repository by rahfianugerah}
}

@misc{security_awareness_rules,
  title={Threat Modeling Cheat Sheet},
  author={OWASP Cheat Sheet Series Team},
  url={https://cheatsheetseries.owasp.org/cheatsheets/Threat_Modeling_Cheat_Sheet.html},
  note={Adapted for this repository by rahfianugerah}
}

@misc{security_input_rules,
  title={Deserialization Cheat Sheet},
  author={OWASP Cheat Sheet Series Team},
  url={https://cheatsheetseries.owasp.org/cheatsheets/Deserialization_Cheat_Sheet.html},
  note={Adapted for this repository by rahfianugerah}
}

@misc{security_sql_rules,
  title={SQL Injection Prevention Cheat Sheet},
  author={OWASP Cheat Sheet Series Team},
  url={https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html},
  note={Adapted for this repository by rahfianugerah}
}

@misc{security_web_rules,
  title={Server Side Request Forgery Prevention},
  author={OWASP Cheat Sheet Series Team},
  url={https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html},
  note={Adapted for this repository by rahfianugerah}
}

@misc{security_identity_rules,
  title={Best Current Practice for OAuth 2.0 Security},
  author={T. Lodderstedt and J. Bradley and A. Labunets and D. Fett},
  year={2025},
  url={https://www.rfc-editor.org/rfc/rfc9700.html},
  note={Adapted for this repository by rahfianugerah}
}

@misc{security_access_rules,
  title={Authorization Cheat Sheet},
  author={OWASP Cheat Sheet Series Team},
  url={https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html},
  note={Adapted for this repository by rahfianugerah}
}

@misc{security_crypto_rules,
  title={Cryptographic Storage Cheat Sheet},
  author={OWASP Cheat Sheet Series Team},
  url={https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html},
  note={Adapted for this repository by rahfianugerah}
}

@misc{security_privacy_rules,
  title={Logging Cheat Sheet},
  author={OWASP Cheat Sheet Series Team},
  url={https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html},
  note={Adapted for this repository by rahfianugerah}
}

@misc{security_endpoint_rules,
  title={OWASP Top 10 API Security Risks - 2023},
  author={OWASP API Security Project},
  year={2023},
  url={https://api-security.owasp.org/editions/2023/en/0x11-t10},
  note={Adapted for this repository by rahfianugerah}
}

@misc{security_files_rules,
  title={File Upload Cheat Sheet},
  author={OWASP Cheat Sheet Series Team},
  url={https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html},
  note={Adapted for this repository by rahfianugerah}
}

@misc{security_supply_rules,
  title={Secure use reference},
  author={GitHub},
  url={https://docs.github.com/en/actions/reference/security/secure-use},
  note={Adapted for this repository by rahfianugerah}
}

@misc{security_infrastructure_rules,
  title={Pod Security Standards},
  author={The Kubernetes Authors},
  year={2026},
  url={https://kubernetes.io/docs/concepts/security/pod-security-standards/},
  note={Adapted for this repository by rahfianugerah}
}

@misc{security_native_rules,
  title={Compiler Options Hardening Guide for C and C++},
  author={OpenSSF Best Practices Working Group},
  year={2026},
  url={https://best.openssf.org/Compiler-Hardening-Guides/Compiler-Options-Hardening-Guide-for-C-and-C++.html},
  note={Adapted for this repository by rahfianugerah}
}

@misc{security_model_rules,
  title={OWASP Top 10 for LLMs and Gen AI Apps 2025},
  author={OWASP Gen AI Security Project},
  year={2025},
  url={https://genai.owasp.org/llm-top-10/},
  note={Adapted for this repository by rahfianugerah}
}

@misc{security_device_rules,
  title={OWASP MASVS},
  author={OWASP Mobile Application Security project},
  url={https://mas.owasp.org/MASVS/},
  note={Adapted for this repository by rahfianugerah}
}
```

## Related

- [[security.rules.md]]
- [[security.template.md]]
- [[rules/README.md]]
- [[THIRD_PARTY_NOTICES.md]]
