# Data Classification and Protection Model (SEC-00 / SEC-01 foundation)

## Purpose
This document defines the baseline classification scheme for system assets and the required handling controls for each category.

## Classification taxonomy

- PUBLIC: information that may be disclosed without material risk
- INTERNAL: internal operational information not intended for public release
- CONFIDENTIAL: business-sensitive or user-sensitive information requiring restricted access
- RESTRICTED: highly sensitive data with strict need-to-know controls
- GOVERNMENT_SENSITIVE: data that may be tied to government use cases, sensitive records, or regulated information

## Classification decision rules
The classification should be assigned based on:
- confidentiality impact if disclosed
- integrity impact if altered
- availability impact if disrupted
- legal/regulatory or government sensitivity
- contractual obligations
- user expectation and minimal-necessary handling

## Data types and classifications

| Data category | Classification | Notes |
| --- | --- | --- |
| public product docs | PUBLIC | general marketing or open documentation |
| service configuration metadata | INTERNAL | non-sensitive platform metadata |
| user profile metadata | CONFIDENTIAL | identity and contact data |
| API client credentials | RESTRICTED | high sensitivity |
| original uploaded documents | GOVERNMENT_SENSITIVE or CONFIDENTIAL depending on content |
| OCR text | GOVERNMENT_SENSITIVE or CONFIDENTIAL |
| document chunks | GOVERNMENT_SENSITIVE or CONFIDENTIAL |
| embeddings | GOVERNMENT_SENSITIVE or CONFIDENTIAL |
| graph nodes and edges | GOVERNMENT_SENSITIVE or CONFIDENTIAL |
| prompts to LLM | GOVERNMENT_SENSITIVE or CONFIDENTIAL |
| LLM answers and citations | GOVERNMENT_SENSITIVE or CONFIDENTIAL |
| reports and exports | GOVERNMENT_SENSITIVE or CONFIDENTIAL |
| audit logs | RESTRICTED or CONFIDENTIAL |
| encryption keys | RESTRICTED |
| backups | RESTRICTED |
| CI/CD secrets | RESTRICTED |

## Mandatory handling by category

### PUBLIC
- no special protection beyond standard operational controls
- avoid storing secrets or sensitive metadata in public-visible artifacts

### INTERNAL
- restricted internal access only
- logs and monitoring protections
- no uncontrolled sharing

### CONFIDENTIAL
- authenticated access only
- encrypted at rest and in transit
- least privilege enforcement
- retention and deletion controls

### RESTRICTED
- strong access control and temporary access review
- strong encryption and KMS-backed key handling
- audit logging and break-glass procedures

### GOVERNMENT_SENSITIVE
- highest handling controls
- explicit owner and purpose
- privileged access only
- minimal retention and strict access review
- separate environment controls where required

## Data lifecycle model
Every classification must address:
- collect
- store
- process
- retrieve
- share
- export
- archive
- delete
- destroy

## Lifecycle expectations by category

### Original document
- owner: document owner / submitting user / organization
- purpose: ingestion, OCR, analysis, retrieval
- processors: authorized document services, workers, admins
- storage: secure object storage and DB metadata
- encryption: required at rest and in transit
- retention: based on customer policy and purpose limitation
- deletion: remove original file, metadata, and downstream derived data

### OCR / extracted text
- owner: document owner / org
- purpose: indexing and search
- storage: secure processing and indexing stores
- encryption: required
- retention: minimal retention, derived from source doc policy
- deletion: remove from vector/index and related caches

### Chunks and embeddings
- owner: org or document owner
- purpose: retrieval and semantic search
- storage: vector database and related retrieval index
- encryption: required
- retention: tied to document lifecycle and policy
- deletion: remove chunk records and vector entries

### Graph nodes / graph edges
- owner: org / AI processing owner
- purpose: graph analysis and relationship search
- storage: Neo4j or graph store
- encryption: required
- retention: tied to document lifecycle and policy
- deletion: remove graph artifacts and derived inferences

### Prompts and outputs
- owner: application and operating organization
- purpose: user support and AI reasoning
- storage: application logs or secure AI record store if permitted
- encryption: required
- retention: limited to operational need; avoid storing secrets or unrelated sensitive data
- deletion: purge prompt/output caches after retention window

### Audit logs
- owner: security team / operations
- purpose: accountability and monitoring
- storage: secure audit store with tamper protection
- encryption: required where applicable
- retention: as defined by policy and legal obligations
- deletion: restricted, requires approved retention schedule

## Data minimization rules
- collect only data necessary for the purpose
- avoid storing raw prompts unless explicitly required
- avoid storing unnecessary copies of source documents
- do not keep temporary files longer than needed
- do not retain model outputs beyond operational requirement

## Privacy by design requirements
- purpose limitation
- explicit owner and processor mapping
- retention schedule by category
- deletion propagation when record is removed
- export and access controls
- consent/notice as required by applicable privacy obligations
- no secret collection for convenience

## Deletion propagation rules
When a document is deleted, the system should propagate deletion to:
- original file
- OCR and extraction text
- chunks
- embeddings
- graph entities and relationships
- insights
- reports and exports derived from that document
- caches and temporary files
- derived material in search indexes or logs where appropriate

## Retention baseline
Retention must be defined for each data class and approved by the system owner. Default approach:
- operational data: short retention
- security logs: fixed legal or policy-based retention
- backups: controlled retention with encryption and restore validation
- derived AI artifacts: delete on source-document removal unless specific customer contract permits retention

## Acceptance criteria
- every persisted type has an owner, purpose, classification, retention, and destruction rule
- no sensitive type is treated as PUBLIC by default
- deletion propagation is explicitly designed
- no undocumented retention or shadow copies are accepted

## Important caveat
This document provides an engineering baseline, not legal compliance confirmation. The final classification, retention, and notice obligations depend on the actual government/customer contract, hosting arrangement, and applicable privacy regulations.
