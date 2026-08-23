# Security Baseline (SEC-00)

## Purpose
This baseline defines the minimum control posture for the DocuMind deployment before feature development continues. It is unclassified, architecture-level guidance intended to reduce the most significant risks before deeper engineering work.

## Baseline control domains

### 1. Governance and risk
- approved security architecture and threat model
- documented asset inventory and risk register
- explicit data owner and purpose definition
- periodic review of risks and exceptions

### 2. Identity and access management
- verified identity tokens
- MFA for privileged access
- RBAC and least privilege
- resource- and function-level authorization
- strong session lifecycle and revocation
- dedicated privileged accounts

### 3. API and application security
- strict schema validation
- rate limiting and abuse protection
- safe error handling
- secure headers and allowlist controls
- object-level and function-level authorization
- no trust in client-supplied IDs
- no direct ORM object exposure

### 4. Document and file controls
- upload validation
- MIME and magic-byte checks
- filename normalization
- size limits
- sandboxed parsing
- malware scanning
- temporary-file cleanup

### 5. Data protection and encryption
- TLS for all transport
- encryption at rest for databases and storage
- encrypted backups
- key management via KMS/secret manager
- environment-specific key separation

### 6. AI / RAG security
- trust retrieved content as data, never as instructions
- tenant/document-scoped retrieval
- retrieval provenance and evidence validation
- rate limits and cost ceilings
- no unrestricted tool access
- prompt/data separation

### 7. Infrastructure security
- non-root execution
- minimal and hardened images
- resource limits
- network segmentation
- deny-by-default rules
- patching and config hardening

### 8. Monitoring and incident response
- audit logging
- alerting for security events
- documented incident playbooks
- backup and restore validation

### 9. DevSecOps and supply chain
- SBOM generation
- dependency vulnerability scanning
- secret scanning
- container and IaC scanning
- protected CI/CD environment

## Minimum “not allowed” behaviors
The baseline explicitly forbids:
- direct public access to primary database or graph stores
- accepting unauthenticated or cross-tenant resource access without checks
- using client-supplied `user_id` or similar to authorize actions
- executing uploaded content
- storing production secrets in Git or committed config
- logging raw document contents or tokens
- unscoped RAG retrieval across user or org boundaries
- insecure handling of backups or admin credentials

## Residual-risk posture
This baseline reduces risk but does not claim absolute safety. The expected security posture is defense-in-depth, evidence-driven control implementation, and measurable validation of key controls before production release.

## Acceptance criteria
A reviewer should be able to check that:
- each control domain is named and assigned an owner
- critical controls are documented before feature work continues
- high-risk gaps have explicit mitigation plans
- no core security decision is left implicit
