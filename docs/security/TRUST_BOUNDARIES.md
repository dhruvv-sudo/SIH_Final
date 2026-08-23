# Trust Boundaries and Zone Model (SEC-00)

## Zone model

### 1. Public zone
This is the internet-facing surface that can be accessed by users and mobile clients.

Components:
- mobile app
- public internet traffic
- WAF / API gateway
- public DNS and CDN endpoints

Policy:
- no direct trust
- minimal exposure
- no direct database access
- no raw secret material or admin operations

### 2. Edge zone
This is the ingress control layer.

Components:
- load balancer / gateway
- TLS termination
- WAF rules
- rate limiting and abuse controls

Policy:
- validate all inbound requests
- reject malformed or oversized requests
- enforce auth and policy before backend calls

### 3. Application zone
This contains application logic and policy enforcement.

Components:
- FastAPI services
- auth handlers
- endpoint logic
- ORM models and service layer
- document APIs

Policy:
- all authorization decisions must happen server-side
- never trust client-provided identity fields
- fail closed on auth or policy errors

### 4. Worker zone
This is the document-processing and AI orchestration boundary.

Components:
- OCR and parsing workers
- chunking service
- embedding job workers
- graph-building jobs
- AI retrieval jobs

Policy:
- process untrusted files in isolation
- never execute uploaded content
- strict resource quotas
- independent logging and error isolation

### 5. Data zone
This is the core data boundary.

Components:
- PostgreSQL
- object storage
- vector store
- Neo4j
- backup and archive storage

Policy:
- no direct public access
- service-to-service authentication only
- explicit access grants only
- encrypted at rest and in transit

### 6. Management zone
This is the administrative control plane.

Components:
- CI/CD pipeline
- deployment tooling
- secrets management
- admin consoles
- monitoring and recovery systems

Policy:
- separate privileged credentials
- MFA required for admin access
- break-glass procedures and audit trails
- no mixed dev / prod secrets

### 7. Security / monitoring zone
This zone contains detection, alerting, and forensic evidence storage.

Components:
- SIEM
- audit log storage
- alert routing
- threat detection

Policy:
- append-only event recording
- restricted access
- no raw secret logging

## Trust boundary list

| Boundary | Trust assumption | Required controls |
| --- | --- | --- |
| mobile app -> internet | untrusted client | TLS, secure storage, token minimization, device checks |
| public edge -> API | untrusted traffic | WAF, rate limits, schema validation, auth |
| API -> services | internal trust not implicit | service auth, explicit policy enforcement |
| app -> worker | untrusted workload input | queue isolation, sandboxing, quotas |
| worker -> storage | internal service trust | service identity, encryption, least privilege |
| app -> LLM provider | external trust boundary | allowlist, policy controls, data minimization |
| admin -> production | highly sensitive | MFA, session controls, approvals |
| logs / SIEM | high-value evidence | append-only storage, restricted access |

## Network connection policy
Default: DENY ALL.

Allowed explicit flows:
- mobile clients -> WAF/API gateway
- WAF/API gateway -> FastAPI
- FastAPI -> PostgreSQL
- FastAPI -> vector store
- FastAPI -> object storage
- worker -> storage
- worker -> database
- worker -> Neo4j
- worker -> LLM provider
- management plane -> deployment targets

Disallowed unless explicitly justified:
- public DB access
- direct public access to vector or graph stores
- admin access from general user network
- direct worker access from internet
- unrestricted egress from the worker zone

## Security assumptions
- all external systems are partially untrusted
- same-tenant trust is not enough to authorize cross-document access
- every request and subsystem boundary must be treated as hostile until validated
- fail closed when there is insufficient trust evidence

## Acceptance criteria
A reviewer can identify:
- every trust boundary
- valid and forbidden network paths
- isolation responsibility by zone
- required controls by boundary
- where authorization and validation must occur
