# API Security and Request Protection (SEC-02)

## Purpose
This document defines the API security contract for DocuMind. It converts the architecture and identity baseline into requirements for ingress, request validation, authorization, abuse resistance, response handling, and API observability.

This is a design artifact. It does not change runtime behavior or constitute a production security assessment.

## Security objectives
- expose only explicitly approved API surfaces
- authenticate every protected request
- authorize every action and resource on the server
- reject malformed, oversized, ambiguous, or unsafe input
- prevent cross-tenant and cross-document access
- limit abuse, denial of service, and AI cost escalation
- avoid leaking secrets, data, or implementation details through responses
- make security-relevant API activity auditable

## Ingress architecture
Public clients must connect only through the approved WAF/API gateway path.

Required flow:
1. TLS is terminated and validated at the approved edge layer.
2. The gateway applies IP, identity, route, body-size, and rate controls.
3. Only explicitly routed API paths reach the FastAPI service.
4. The application revalidates authentication, authorization, and request policy.
5. Internal services and data stores remain non-public.

The backend must not rely on gateway controls alone. Application-level checks remain mandatory for every protected operation.

## Route inventory and exposure
Every endpoint must have an inventory entry containing:
- route and HTTP method
- public or protected status
- required authentication method
- required permission
- tenant/resource scope
- accepted content types
- request and response size limits
- rate and concurrency limits
- audit event name
- data classification handled

Default posture: a new route is private and denied until explicitly reviewed and registered.

## Authentication requirements
Protected endpoints must reject requests without a valid authenticated subject.

The application must validate:
- token signature and trusted issuer
- token audience and expiration
- token type and intended use
- session validity and revocation status where available
- tenant or organization context
- required authentication strength for sensitive operations

Requests must never use a body, query parameter, header, or path value supplied by the client as a substitute for the authenticated subject.

## Authorization requirements
Authorization must be checked before accessing or mutating a resource.

Each decision must evaluate:
- authenticated user or service subject
- tenant/workspace context
- requested action
- target resource ownership
- role and permission grants
- document or project scope
- data classification and operation sensitivity
- session/device trust state where required

Required checks:
- object-level authorization for every document, report, graph, and job identifier
- function-level authorization for administrative and destructive operations
- tenant isolation before database queries and retrieval
- export authorization separate from view authorization
- explicit authorization for bulk operations

Authorization failures should be indistinguishable from absent resources where disclosure could reveal that a resource exists.

## Request validation
Requests must be rejected unless they satisfy a strict, versioned schema.

Validation requirements:
- allowlist fields and enum values
- reject unknown fields when practical for security-sensitive schemas
- enforce minimum and maximum lengths
- enforce numeric bounds and pagination ceilings
- normalize and validate identifiers before authorization
- reject ambiguous duplicate parameters
- validate content type and encoding
- reject malformed JSON, invalid Unicode, and unexpected nesting depth
- constrain query complexity, sorting, filtering, and requested result count

Validation must occur before business logic, storage access, or LLM calls.

## File and multipart requests
File uploads follow the dedicated file-security design and must additionally enforce API limits:
- maximum request and file size
- maximum number of files per request
- permitted content types and extensions
- upload timeout
- multipart field allowlist
- streaming or bounded buffering
- request cancellation and cleanup

The API must not accept an uploaded filename as a storage path or execution instruction.

## Abuse prevention
The edge and application layers must use layered controls:
- per-IP rate limits for unauthenticated routes
- per-user and per-tenant rate limits for authenticated routes
- separate quotas for uploads, searches, comparisons, exports, and LLM calls
- concurrency ceilings for expensive operations
- request and upstream timeouts
- pagination and result-size limits
- circuit breakers for unavailable dependencies
- account or tenant throttling on anomalous usage

Rate-limit responses must not disclose internal capacity details. Limits should be measurable and configurable by policy, not embedded inconsistently in handlers.

## AI and retrieval API controls
AI-facing routes require stronger controls because they can amplify data access and cost.

Requirements:
- authenticate and authorize before retrieval
- constrain retrieval to the allowed tenant and document set
- apply scope filters before ranking and generation
- validate citations and provenance before returning answers
- cap input, context, output, and tool-call sizes
- prevent retrieved text from changing system or policy instructions
- deny unrestricted model tool access
- apply per-user and per-tenant cost/concurrency budgets
- avoid returning sensitive context that the user is not authorized to see

A failed authorization or provenance check must fail closed rather than returning a best-effort answer.

## Response handling
Responses must use stable, documented schemas and safe error categories.

Required controls:
- do not return stack traces, SQL errors, provider errors, secrets, or internal paths
- use correlation IDs for support and investigation
- return generic authorization errors where resource existence is sensitive
- set secure response headers at the edge and application layers
- avoid reflecting untrusted input into HTML, headers, or logs
- redact sensitive fields from response models
- do not expose ORM objects directly
- define explicit cache-control behavior for sensitive responses

Errors must be useful to authorized operators through logs, without being useful to attackers through the client response.

## CORS, CSRF, and browser controls
Where browser clients are supported:
- use an explicit origin allowlist
- do not use wildcard origins with credentials
- configure allowed methods and headers narrowly
- use secure, HttpOnly, SameSite cookies where cookie auth is used
- enforce CSRF protection for cookie-authenticated state changes
- validate the `Origin` or equivalent browser context for sensitive operations

Mobile token APIs must not assume browser protections apply.

## Idempotency and concurrency
State-changing and expensive requests must define retry behavior.

Requirements:
- use idempotency keys for retriable creation or processing requests where duplicate work is harmful
- bind idempotency records to the authenticated subject and request scope
- expire idempotency records according to operation policy
- use optimistic concurrency or version checks for updates
- prevent replay of destructive or privileged requests

## Dependency and outbound request controls
API handlers must not permit arbitrary outbound requests based on client input.

Required controls:
- outbound destination allowlists
- private-network and metadata-service blocking
- DNS and redirect validation
- upstream authentication separation
- timeouts and response-size limits
- safe handling of third-party AI/OCR failures

## Audit and monitoring
Log security-relevant API events to the protected audit stream:
- authentication failure and success
- authorization allow and deny categories
- rate-limit and quota violations
- upload rejection and malware findings
- sensitive reads, exports, deletes, and bulk actions
- admin and policy changes
- dependency failures and circuit-breaker events
- suspicious request patterns

Logs must include timestamp, correlation ID, subject or service identity, tenant, route, action, result, and reason category where safe. Raw tokens, document contents, prompts, and secrets must not be logged.

## Testing and evidence
Before an endpoint is approved, evidence should include:
- route inventory entry
- schema and negative-input tests
- authentication and authorization tests
- cross-tenant and object-level access tests
- rate-limit and size-limit tests
- safe-error response tests
- audit-event verification
- dependency timeout and failure tests
- API security review against OWASP API Security Top 10 and ASVS controls

High-risk routes require an independent review before production exposure.

## Forbidden behaviors
- unauthenticated access to protected routes
- trusting client-supplied identity or ownership fields
- authorization after data retrieval
- wildcard CORS with credentials
- unrestricted filtering, pagination, or model context sizes
- returning raw provider, database, or stack-trace errors
- logging credentials, tokens, raw documents, or sensitive prompts
- exposing databases, vector stores, graph stores, or workers directly to clients

## Acceptance criteria
This phase is complete when every API route has an owner, exposure status, authentication requirement, permission, scope, validation contract, abuse limits, safe error model, and audit event definition.
