# Asset Register (SEC-00)

## Overview
This asset register identifies the principal systems, data, and capabilities that need protection.

## Asset table

| Asset | Type | Classification | Owner | Primary risk | Protection expectation |
| --- | --- | --- | --- | --- | --- |
| User identity | identity | CONFIDENTIAL | platform owner | account takeover | MFA, session control, RBAC |
| Auth tokens | secret | RESTRICTED | platform owner | theft and replay | secure storage, rotation, revocation |
| Uploaded documents | data | GOVERNMENT_SENSITIVE/CONFIDENTIAL | document owner/org | leakage, malware | validation, sandboxing, encryption |
| OCR text | data | GOVERNMENT_SENSITIVE/CONFIDENTIAL | document owner/org | exposure and misuse | access controls, retention rules |
| Chunks | derived data | GOVERNMENT_SENSITIVE/CONFIDENTIAL | document owner/org | cross-tenant leak | document-scoped retrieval |
| Embeddings | derived data | GOVERNMENT_SENSITIVE/CONFIDENTIAL | document owner/org | embedding leakage | encryption, tenant scoping |
| Knowledge graph | derived data | GOVERNMENT_SENSITIVE/CONFIDENTIAL | document owner/org | graph leakage | access control and scoped queries |
| LLM prompts | data | GOVERNMENT_SENSITIVE/CONFIDENTIAL | platform owner | secret leakage, prompt injection | separation, filtering, minimization |
| LLM outputs | data | GOVERNMENT_SENSITIVE/CONFIDENTIAL | platform owner | unauthorized disclosure | evidence validation, access control |
| Citations | evidence artifact | GOVERNMENT_SENSITIVE/CONFIDENTIAL | platform owner | hallucination and manipulation | provenance checks |
| Reports | artifact | GOVERNMENT_SENSITIVE/CONFIDENTIAL | org owner | disclosure | authorization, encryption |
| Audit logs | operational data | RESTRICTED/CONFIDENTIAL | security owner | tampering and leakage | append-only storage, restricted access |
| Database | system | RESTRICTED | platform owner | data breach | network isolation, encryption |
| Object storage | system | RESTRICTED | platform owner | data exfiltration | encryption, access policies |
| Vector store | system | RESTRICTED | platform owner | retrieval leakage | scoped access, encryption |
| Neo4j | system | RESTRICTED | platform owner | graph breach | network isolation, RBAC |
| API keys | secret | RESTRICTED | platform owner | misuse | KMS, rotation, least privilege |
| CI/CD credentials | secret | RESTRICTED | engineering owner | supply-chain attacks | protected pipeline, secret scanning |
| Mobile app | platform | CONFIDENTIAL | product owner | reverse engineering, token theft | secure storage, tamper controls |
| FastAPI service | service | INTERNAL/CONFIDENTIAL | platform owner | app compromise | patching, auth, monitoring |
| Worker services | service | INTERNAL/CONFIDENTIAL | platform owner | malware and job abuse | sandboxing, resource limits |
| Third-party providers | dependency | varies | platform owner | supply-chain issue | review, pinning, SBOM |
| Backups | data | RESTRICTED | platform owner | theft and restore abuse | encryption and restore testing |

## Asset relationships
- documents produce chunks, embeddings, OCR text, graph nodes, and citations
- prompts and retrieved evidence produce answers and reports
- reports feed user output and audit evidence
- identities and credentials authorize all high-risk actions
- logs and backups provide recoverability and evidence

## Protection expectations
For each asset, apply:
- classification
- owner
- purpose
- storage location
- access policy
- retention period
- destruction rule
- encryption requirement
- audit requirement

## Acceptance criteria
The asset inventory can be used to drive later security implementation phases and to support the risk register and control mapping.
