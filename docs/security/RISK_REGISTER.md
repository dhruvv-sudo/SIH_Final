# Risk Register (SEC-00)

## Objective
This risk register captures the principal security risks identified during the pre-implementation architecture review and maps them to priority mitigations.

## Risk summary

| ID | Risk | Likelihood | Impact | Risk level | Priority | Recommended mitigation |
| --- | --- | --- | --- | --- | --- | --- |
| R-01 | unauthorized access to documents or resources | High | High | Critical | P1 | server-side auth and authorization, resource-level checks |
| R-02 | cross-tenant retrieval leakage | High | High | Critical | P1 | document and tenant scoping for all retrieval |
| R-03 | prompt injection or malicious document instructions | High | High | Critical | P1 | prompt/data separation, retrieval provenance, allowlist policies |
| R-04 | malware or parser exploitation from uploaded files | High | High | Critical | P1 | sandbox parsing, validation, malware scanning |
| R-05 | account takeover or token theft | High | High | Critical | P1 | MFA, strong session handling, secure token storage |
| R-06 | secrets leakage in repo or logs | Medium | Critical | Critical | P1 | secret manager, scanning, log sanitization |
| R-07 | database or storage compromise | Medium | Critical | Critical | P1 | encryption, isolation, least privilege |
| R-08 | API abuse and DoS | High | Medium | High | P2 | WAF, rate limiting, quotas |
| R-09 | supply-chain compromise | Medium | High | High | P2 | SBOM, pinned deps, scans |
| R-10 | graph or vector poisoning | Medium | High | High | P2 | provenance, quality checks, scope validation |
| R-11 | insider abuse | Medium | High | High | P2 | separation of duties, audit, approvals |
| R-12 | insecure backup or restore | Medium | High | High | P2 | encrypted backups, restore validation |
| R-13 | log leakage or tampering | High | High | Critical | P1 | secure log handling, audit controls |
| R-14 | vulnerable mobile app handling of tokens | Medium | High | High | P2 | secure storage, OS-backed keystore, logout/session controls |
| R-15 | unbounded AI resource consumption | High | Medium | High | P2 | quotas, concurrency limits, timeouts |

## Risk owners
- Platform security: identity, access control, monitoring
- Engineering: secure coding, supply-chain controls, file validation
- Product: mobile security and client behaviour
- Operations: backup, incident response, patching
- Compliance/legal: retention, data handling, deployment obligations

## Risk treatment approach
- avoid: remove or redesign high-risk features before production
- reduce: enforce controls before exposing features
- transfer: use third-party providers with explicit obligations where appropriate
- accept: record only as approved residual risk with owner and expiry

## Residual risk assumptions
- Some residual risk remains because external AI providers, mobile ecosystems, and public ingress layers cannot be perfectly controlled.
- The objective is to reduce risk to an acceptable level through layered controls and measurable evidence.

## Acceptance criteria
This register should be reviewed with each subsequent security phase and updated as controls are implemented or new risks are identified.
