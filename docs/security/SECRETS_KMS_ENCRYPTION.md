# Secrets, KMS, Encryption, and Backup Security (SEC-04)

## Purpose
This document defines the security design for application secrets, cryptographic keys, encryption, and backups. It establishes ownership and lifecycle controls before implementation begins.

This is a design artifact only. It does not introduce a secret manager, rotate keys, or alter storage behavior.

## Security objectives
- prevent credential and key disclosure
- ensure sensitive data is encrypted in transit and at rest
- separate environments and tenants where required
- make key use least-privileged and auditable
- support rotation, revocation, recovery, and incident response
- ensure backups do not become an unprotected copy of production data

## Secret categories
Secrets must be inventoried and classified before use:
- identity-provider credentials and signing configuration
- database and vector-store credentials
- object-storage credentials
- Neo4j and worker service credentials
- LLM/OCR provider API keys
- webhook signing secrets
- session and token-signing keys
- KMS and encryption key references
- CI/CD deployment credentials
- monitoring and alerting credentials

Secret values are RESTRICTED by default and must never be committed to source control.

## Secret storage
Production secrets must be stored in an approved secret manager or KMS-backed secret store.

Required controls:
- no production secrets in Git, images, committed configuration, or client bundles
- no secrets in command-line arguments or public environment dumps
- access through workload identity or short-lived credentials where supported
- per-environment and per-service secret separation
- least-privilege read permissions
- versioned secret values with controlled activation
- automatic or scheduled rotation
- access audit events
- emergency revocation procedure

Local development may use developer-managed configuration only when it cannot access production data or credentials.

## Key hierarchy
Use a documented key hierarchy rather than reusing one key for all purposes.

Recommended structure:
- root or cloud KMS protection key: tightly controlled and rarely used directly
- environment encryption keys: separate development, staging, and production
- data-encryption keys: used for bounded storage or field-encryption purposes
- service-specific keys: scoped to application, worker, backup, or audit functions
- signing keys: separate from encryption keys and used only for signing

Keys must not be reused across environments or unrelated purposes without an explicit risk decision.

## Key lifecycle
Every key must have:
- owner and responsible team
- purpose and permitted data classes
- environment and service scope
- creation date and activation date
- rotation interval
- expiration or retirement rule
- backup and recovery treatment
- revocation procedure
- audit record

Lifecycle states:
1. planned
2. generated
3. active
4. rotated
5. suspended or revoked
6. retired
7. destroyed

Destruction must account for retained encrypted backups and approved legal holds.

## Encryption in transit
All network paths carrying sensitive or authenticated data must use authenticated TLS.

Requirements:
- TLS for client-to-edge traffic
- TLS for edge-to-application traffic where applicable
- TLS for service-to-service traffic
- TLS for database, object storage, vector, graph, and provider connections
- certificate validation and managed renewal
- deprecated protocol and weak cipher rejection
- no credentials or sensitive payloads over plaintext channels

Internal network location is not a substitute for encryption or authentication.

## Encryption at rest
At-rest encryption is required for:
- original documents and quarantine objects
- OCR output and extracted text
- chunks, embeddings, and graph data
- application databases and caches
- prompts, outputs, and reports when retained
- audit stores where policy requires
- backups, snapshots, and exported archives

Storage encryption must be tied to environment and data classification. Highly sensitive data may require application-level or field-level envelope encryption in addition to platform encryption.

## Envelope encryption
Where application-level encryption is required:
1. obtain or generate a data-encryption key through the approved KMS flow
2. encrypt data locally with an authenticated encryption mode
3. wrap the data key with a KMS-protected key-encryption key
4. store ciphertext, nonce/IV, authentication tag, key version, and wrapped key metadata
5. decrypt only after authorization and policy checks

Do not store unwrapped data keys with application data. Do not invent cryptographic algorithms or modes.

## Access to cryptographic operations
KMS and secret operations must be protected by separate service identities.

Controls:
- deny direct key administration to normal application services
- separate encrypt/decrypt permission from key management permission
- restrict decryption by service, environment, tenant, and data purpose where supported
- require MFA and approval for administrative key changes
- log key reads, decrypt operations, rotations, and policy changes
- alert on unusual volume, location, or service use
- use hardware-backed protection where required by the deployment classification

## Secret handling in application and workers
Application code and workers must:
- retrieve secrets at startup or just in time through approved identity
- keep secret lifetime in memory as short as practical
- avoid printing values or serializing them into errors
- redact credentials from logs and traces
- avoid passing secrets through queue payloads
- clear or discard expired credentials promptly
- fail closed when required secrets are unavailable

Third-party provider keys must be isolated by provider, environment, and permitted data policy. Sensitive documents must not be sent to a provider without explicit approval and contractual/data-handling review.

## Backup architecture
Backups must be treated as production-class sensitive assets.

Required controls:
- encrypted backups using dedicated backup encryption keys
- separate backup account or security boundary
- immutable or write-once retention where supported
- least-privilege backup and restore identities
- restricted network access
- documented retention and destruction schedule
- backup integrity monitoring
- restore testing at defined intervals
- audit trail for backup creation, access, and restore

Backups must not be used to bypass document deletion, access control, or legal retention policy.

## Restore controls
A restore operation must be authorized and controlled.

Before restore:
- verify requestor, purpose, scope, and approval
- use an isolated recovery environment where possible
- validate backup integrity and key availability
- scan restored files and systems before exposure
- rotate credentials that may have been present in the restored environment

After restore:
- verify tenant isolation and access policies
- confirm audit and monitoring coverage
- record the recovery point and residual data differences
- securely destroy temporary recovery copies

## Compromise response
If a secret or key may be compromised:
1. revoke or disable the affected credential/key
2. identify affected services, data, and time window
3. rotate dependent credentials and keys
4. preserve audit evidence
5. assess whether encrypted data requires re-encryption
6. investigate unauthorized decrypt or secret-read activity
7. restore service using known-good credentials
8. document notification and remediation obligations

Key compromise must be treated separately from ordinary application errors.

## Testing and evidence
Before production approval, provide:
- complete secret and key inventory
- access-policy review for each service identity
- rotation and revocation test evidence
- TLS configuration verification
- encryption-at-rest configuration evidence
- envelope-encryption design review where applicable
- backup restore and deletion-policy tests
- secret scanning and image/configuration scanning results
- KMS audit-event and alert verification
- compromise-response tabletop exercise

## Forbidden behaviors
- committing secrets, private keys, or production connection strings
- embedding production secrets in mobile applications
- sharing one credential across unrelated services
- using production keys in development or tests
- logging secret values, tokens, or plaintext sensitive payloads
- disabling certificate validation to resolve connectivity problems
- storing unwrapped encryption keys with ciphertext
- treating platform disk encryption as the only control for highly sensitive data
- restoring backups directly into public or unsegmented environments

## Acceptance criteria
This phase is complete when every secret and key has an owner, purpose, scope, storage location, access policy, rotation schedule, revocation path, audit requirement, and recovery treatment.
