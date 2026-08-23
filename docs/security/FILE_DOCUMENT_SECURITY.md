# File Upload and Document Processing Security (SEC-03)

## Purpose
This document defines the security requirements for uploaded files and all document-derived processing. Uploaded content is untrusted input and must be isolated before parsing, OCR, indexing, graph extraction, or model use.

This is a design artifact only. It does not modify the current upload or worker implementation.

## Security objectives
- prevent malicious files from reaching trusted services
- prevent parser and OCR compromise from escaping the worker boundary
- preserve tenant and document ownership throughout processing
- prevent unsafe filenames, paths, archives, and content types
- ensure derived artifacts inherit source classification and access scope
- provide traceable scanning, processing, quarantine, and deletion outcomes

## Processing trust model
The upload path is divided into stages:

1. API intake: authenticate, authorize, validate request limits.
2. Quarantine: store the original in isolated, non-executable quarantine storage.
3. Inspection: validate metadata, magic bytes, content structure, and malware status.
4. Sandboxed processing: parse, OCR, chunk, embed, and extract graph data in restricted workers.
5. Approval: publish only validated artifacts to protected stores.
6. Retrieval: expose derived data only after tenant and document authorization.
7. Deletion: propagate deletion to originals, derivatives, indexes, caches, and permitted logs.

No unscanned or failed file may enter the processing or retrieval path.

## Intake controls
At API intake:
- require an authenticated and authorized subject
- bind the upload to server-derived tenant and owner identity
- enforce request, file, count, and processing-time limits
- allowlist accepted file types and extensions
- reject empty, malformed, or ambiguous multipart requests
- normalize filenames for display only
- generate an opaque server-side storage identifier
- never use the client filename as a filesystem path
- stream or bound buffering to avoid memory exhaustion
- cancel and clean up interrupted uploads

The client-provided MIME type is advisory and must not determine trust.

## File validation
Validation must check multiple independent signals:
- extension allowlist
- declared MIME type
- magic bytes and file signature
- parser-recognized format
- file structure and version
- decompressed size and expansion ratio
- nested archive depth and entry count
- embedded objects and scripts
- encryption or password protection policy
- malformed content and parser error conditions

Files with conflicting signals, unsupported versions, suspicious structure, or policy violations must be rejected or quarantined for review.

## Malware and content scanning
Every original file must pass approved malware scanning before processing.

Requirements:
- scan in quarantine before parser access
- record scanner version, policy version, timestamp, and result
- quarantine detections and prevent automatic release
- support scanner failure as a fail-closed state
- rescan when signatures or processing policy materially changes
- never treat a clean result as a permanent guarantee
- alert on repeated detections or suspicious upload patterns

Scanning results must be tied to the immutable upload identifier and tenant scope.

## Quarantine and storage
Quarantine storage must be isolated from application-serving storage.

Required controls:
- private access only through the upload and scanning services
- encryption at rest and in transit
- non-executable storage semantics
- separate service identity and access policy
- short retention for rejected and incomplete uploads
- object versioning or tamper protection where appropriate
- no public URLs or direct client access
- integrity metadata such as size and digest

The original digest should be recorded for chain-of-custody and duplicate handling, subject to privacy policy.

## Sandboxed document processing
Parsers, OCR engines, archive handlers, and conversion tools must execute in dedicated restricted workers.

Worker requirements:
- non-root execution
- read-only base filesystem where possible
- isolated temporary workspace per job
- CPU, memory, process, file-count, and wall-clock limits
- restricted network egress, ideally disabled
- no access to unrelated tenant data
- minimal service identity permissions
- explicit allowed parser and binary versions
- cleanup of temporary files after success or failure
- worker termination and quarantine on policy violation

A parser exception, timeout, crash, or resource limit must not publish partial artifacts as trusted output.

## Archive and decompression controls
Archives are a high-risk input class.

Controls must include:
- maximum archive size and uncompressed size
- maximum compression ratio
- maximum nesting depth
- maximum entry count
- path traversal protection
- rejection of absolute paths and symlinks
- no executable extraction
- per-entry type and size validation
- isolated extraction directory

Archive contents must be scanned and validated individually before processing.

## Content handling and active material
The pipeline must treat embedded active content as untrusted.

By default:
- do not execute macros, scripts, binaries, or embedded web content
- do not resolve external references automatically
- do not fetch remote images, URLs, fonts, or templates during parsing
- sanitize or discard active content before downstream use
- preserve provenance when sanitization changes content

External retrieval requires a separately approved, allowlisted, isolated service and SSRF controls.

## Derived artifact security
All derived data inherits or exceeds the source document classification and scope:
- extracted text
- OCR output
- chunks
- embeddings
- graph nodes and edges
- summaries and reports
- citations and retrieval metadata
- previews and thumbnails

Each artifact must retain:
- source document identifier
- tenant and owner scope
- classification
- processing job identifier
- transformation type and version
- creation timestamp
- integrity or provenance metadata

Derived artifacts must not be published if the source file is rejected, deleted, or outside the current authorization scope.

## Job and queue security
Background jobs must be bound to a single tenant and document scope.

Requirements:
- use non-guessable job identifiers
- authorize job status and cancellation requests
- prevent user-controlled queue routing
- avoid sensitive payloads in queue messages
- use authenticated service-to-service delivery
- enforce retry limits and dead-letter handling
- prevent duplicate processing from publishing conflicting results
- record job state transitions in the audit trail

## Failure and quarantine policy
The following conditions must fail closed:
- malware scanner unavailable
- unsupported or ambiguous file type
- parser crash or timeout
- worker resource limit exceeded
- integrity mismatch
- missing ownership or tenant metadata
- downstream storage publication failure
- deletion state conflict

Failures should produce a safe user-facing status and an operator-visible diagnostic event. Do not expose parser internals or raw document content in API errors.

## Deletion and retention
Deletion must be authorization-controlled and propagate across the entire data graph:
- quarantine and original object
- extracted text and OCR records
- chunks and embeddings
- graph entities and relationships
- reports, summaries, previews, and exports
- processing jobs and temporary workspaces
- search indexes and caches
- permitted logs and backup retention workflows

Deletion completion must be observable, retryable, and auditable. Legal holds or approved retention exceptions must be explicit and separately authorized.

## Supply-chain and parser governance
Approved parser, OCR, archive, and conversion components must have:
- version inventory and SBOM coverage
- vulnerability monitoring
- controlled upgrade process
- reproducible build or verified package source
- regression tests for malformed and adversarial samples
- documented end-of-life response

Unapproved binaries or runtime downloads are prohibited in production workers.

## Testing and evidence
Before production approval, provide:
- file-type and magic-byte negative tests
- decompression-bomb and path-traversal tests
- malware detection and scanner-failure tests
- parser crash, timeout, and resource-limit tests
- tenant isolation tests for jobs and derived artifacts
- deletion propagation tests
- worker escape and network-egress verification
- audit evidence for quarantine, release, failure, and deletion
- dependency and parser vulnerability reports

Testing must use synthetic or approved test documents, never uncontrolled sensitive material.

## Forbidden behaviors
- parsing or indexing before malware and policy checks
- executing uploaded files, macros, scripts, or binaries
- using client filenames as storage paths
- direct public access to uploaded objects
- processing files as root or with unrestricted network access
- publishing partial output after a failed processing job
- allowing archive traversal or unbounded decompression
- mixing tenant data in worker temporary directories or queues
- deleting only the original while retaining derived sensitive artifacts

## Acceptance criteria
This phase is complete when the complete file lifecycle has an owner, validation policy, quarantine state, scanner decision, sandbox profile, derived-data provenance, retention rule, deletion procedure, and auditable failure state.
