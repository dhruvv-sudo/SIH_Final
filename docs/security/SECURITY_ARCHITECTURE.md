# DocuMind Security Architecture (SEC-00)

## Scope
This document defines the security architecture baseline for the DocuMind AI system before application feature work proceeds. It covers the mobile app, FastAPI backend, AI/RAG layer, workers, graph/vector stores, databases, and CI/CD environment.

This is a design baseline and risk-management artifact only. It does not constitute legal compliance certification or a guarantee that all regulatory obligations are satisfied. The applicable requirement set is defined by the deployment environment, government customer, and hosting arrangement.

## Security principles
The architecture follows:
- least privilege
- zero trust
- defense in depth
- secure by default
- fail closed
- separation of duties
- explicit authorization
- data minimization
- immutable auditability
- no implicit trust
- assume breach

## Security baseline standards
Primary references:
- CERT-In guidelines for secure application design, development, implementation, and operations
- CERT-In guidance for information security practices in government entities
- NIST Cybersecurity Framework (CSF) 2.0
- NIST SP 800-53 Rev. 5
- NIST Secure Software Development Framework (SSDF)
- OWASP ASVS
- OWASP API Security Top 10
- OWASP MASVS / MASTG
- OWASP LLM Top 10 (2025 guidance)
- Applicable MeitY / Government of India privacy and security requirements

## Context and deployment model
DocuMind processes document content, embeddings, knowledge graph information, prompts, and potential government-sensitive data. The system therefore needs isolation between public access, application services, AI processing, and data storage.

The architecture is segmented into the following zones:

- Public zone: mobile clients, public internet entry points, public WAF/API gateway endpoints
- Edge zone: ingress control, rate limiters, request validation, TLS termination
- Application zone: FastAPI services, auth logic, policy enforcement, business APIs
- Worker zone: document processing, OCR, chunking, graph extraction, embeddings, AI retrieval jobs
- Data zone: PostgreSQL, object storage, vector store, Neo4j, backup storage, audit store
- Management zone: CI/CD, secrets access, deployment orchestration, admin access
- Security/monitoring zone: SIEM, alerts, forensic storage, incident tooling

## Asset inventory summary
Key assets are:
- user identities and authentication tokens
- documents and original files
- OCR text and extracted content
- chunks and embeddings
- graph nodes and graph edges
- prompts and LLM outputs
- citations and retrieval provenance
- reports and exports
- audit logs and event records
- database and storage systems
- keys and secrets
- cloud resources and admin credentials
- mobile application binaries and config
- worker services and scheduling infrastructure
- third-party services (LLM, OCR, parsing, storage, auth)

## High-level data flow
Mobile app -> Internet -> WAF/API Gateway -> Auth + MFA + RBAC -> FastAPI -> Document Service -> PostgreSQL/Object Storage -> Processing Workers -> Vector DB + Neo4j + LLM providers -> Evidence + citations -> Reports

Critical data flows include:
- user authentication and session verification
- upload ingestion and file storage
- OCR/chunking/vectorization
- graph construction and retrieval
- LLM prompt creation and response generation
- audit event logging
- admin operations and security events

## Trust boundaries
Trust boundaries are defined at:
1. mobile device / app boundary
2. public internet boundary
3. API gateway/WAF boundary
4. FastAPI application boundary
5. worker boundary
6. database and storage boundaries
7. external AI provider boundary
8. CI/CD and management boundary
9. admin / operations boundary

Each boundary must enforce verification and minimize implicit trust.

## Network segmentation policy
Default policy: DENY ALL, ALLOW EXPLICITLY.

Allowed directional flows should be minimal and explicit. Example pattern:
- public internet -> WAF/API gateway only
- WAF/API gateway -> FastAPI only
- FastAPI -> PostgreSQL / vector storage / object storage via explicit service accounts
- worker services -> database and storage via service identity
- monitoring services -> logs and metrics only
- management plane -> production systems only through controlled admin pathways

Publicly reachable components must be minimized. Databases, graph stores, and sensitive storage must not be directly public.

## Identity and authorization model
The system must use a single verified identity model, with authorization resolved server-side.

Identity is composed of:
- authenticated user ID
- organization or tenant ID
- roles
- permissions
- device/session metadata

Authorization checks are required before any database or resource access. Requests must not trust client-supplied `user_id` or other identity fields.

## Application security controls
The application must enforce:
- schema validation
- strict Pydantic validation
- secure headers
- CORS allowlist
- rate limiting
- request size controls
- timeouts and concurrency ceilings
- safe error handling
- no stack traces or raw exceptions to clients
- parameterized queries / no ad hoc SQL construction
- object-level authorization and function-level authorization
- audit logging for control events

## Document processing security boundary
Every uploaded document must be treated as untrusted data. Processing must occur in a dedicated worker boundary rather than in the main request path. The processing pipeline must validate file type, filename, size, magic bytes, and content before parsing or indexing.

## RAG and LLM security boundary
The AI layer must be treated as a hostile input boundary. User requests must be scoped to the authenticated tenant and approved document set. No retrieved content may override system instructions. Retrieval must be provenance-aware and evidence-backed.

The LLM boundary must enforce:
- prompt/data separation
- user scope enforcement before retrieval
- tenant and document isolation
- max input and output limits
- model cost and rate quotas
- timeouts and fail-closed behavior
- evidence validation before answer generation
- no secret leakage or system prompt exposure

## Secrets, keys, and cryptography
Secrets must be stored in a proper secret manager or KMS. The architecture must avoid raw `.env` reliance for production secrets.

Cryptographic requirements:
- TLS for all network transport
- encryption at rest for databases and object storage
- encrypted backups
- envelope encryption for sensitive fields where required
- key lifecycle management: creation, rotation, revocation, expiration, audit
- environment-specific key separation

## Observability and security monitoring
Security telemetry must include:
- authentication events
- audit events
- authorization failures
- uploads, deletions, exports, and AI queries
- policy blocks and malware detections
- critical admin actions
- resource exhaustion and abuse events

Audit logs must be append-only, tamper-resistant where practical, and kept separate from application logs.

## Incident response and business continuity
The system requires a documented incident response workflow, with playbooks for:
- account takeover
- credential compromise
- malware upload
- data exfiltration
- prompt injection
- database compromise
- key compromise
- DDoS or abuse events
- supply-chain compromise

Backups must be encrypted, immutable where possible, and recovery must be tested periodically.

## Architecture decision summary
The design treats the current codebase as a non-production baseline that must be hardened before security features are added. The correct sequence is:

1. security architecture + threat model
2. identity model
3. persistent document ownership
4. secure API
5. secure file pipeline
6. encrypted storage
7. RAG isolation
8. network segmentation
9. monitoring
10. testing and evidence

This is intentionally more robust than layering isolated features after the fact.

## Open design risks
The following items are known design risks in the existing project structure and must be addressed in the approval path before production deployment:
- no persistent per-user ownership model
- no strong application auth model
- no verified API authorization boundary
- document processing and file handling are not yet isolated
- RAG retrieval is not yet scope-protected
- no mature monitoring and incident process is defined yet
- no formal government-data classification process has been codified in the repo

## Acceptance criteria for this phase
A security reviewer should be able to understand:
- system boundaries
- critical assets
- trust boundaries
- threat model
- primary controls
- residual risks
- evidence required for later implementation phases

This phase is a design and risk baseline, not an implementation of production security controls.
