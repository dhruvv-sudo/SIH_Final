# Network, Workload, and Deployment Isolation (SEC-05)

## Purpose
This document defines network segmentation and workload-isolation requirements for DocuMind. It turns the trust-boundary model into deployment controls for ingress, services, workers, data stores, management systems, and monitoring.

This is a design artifact only. It does not modify deployment manifests, firewall rules, or infrastructure.

## Security objectives
- keep public traffic away from internal services and data stores
- limit compromise propagation between application, worker, and data systems
- restrict service communication to approved authenticated paths
- constrain worker and provider egress
- protect the management plane from user traffic
- provide observable, reviewable network policy decisions

## Zone architecture
The deployment must preserve these logical zones:
- public zone: clients and internet-facing endpoints
- edge zone: WAF, gateway, load balancer, and TLS controls
- application zone: API and policy enforcement services
- worker zone: parsers, OCR, embeddings, graph jobs, and AI orchestration
- data zone: PostgreSQL, object storage, vector store, Neo4j, and backups
- management zone: CI/CD, administration, secrets, and recovery tooling
- security zone: audit, SIEM, monitoring, and forensic storage

A logical zone may use multiple networks, accounts, clusters, or namespaces. Labels alone do not provide isolation; enforcement must exist in network, identity, and workload policy.

## Default network policy
The default posture is DENY ALL, ALLOW EXPLICITLY.

Every permitted path must define:
- source and destination zone/service
- protocol and port
- authentication method
- data classification allowed
- direction and initiation rules
- timeout and connection limits
- logging and alerting requirements
- owner and review date

Rules must be version-controlled and reviewed whenever services or dependencies change.

## Approved traffic paths
Minimum approved paths are:
- public clients -> WAF/API gateway
- WAF/API gateway -> FastAPI service
- FastAPI -> approved database and storage endpoints
- FastAPI -> approved queue or job broker
- worker -> approved queue, storage, databases, and graph store
- worker -> approved AI/OCR provider endpoints only when policy permits
- monitoring agents -> approved telemetry collectors
- management plane -> deployment and recovery targets through controlled administration paths

The following must not be directly reachable from the public internet:
- PostgreSQL
- vector databases
- Neo4j
- object storage buckets
- job brokers
- worker control interfaces
- admin consoles
- secret managers and KMS endpoints except through approved private access

## Ingress protection
Ingress must pass through approved edge controls.

Required controls:
- managed TLS certificates and secure protocol configuration
- WAF rules for common web and API attacks
- route and method allowlists
- request size and timeout limits
- rate and abuse controls
- origin and host validation
- health endpoints that reveal minimal information
- no administrative or diagnostic routes on public listeners

The application must revalidate identity and authorization after ingress controls.

## East-west service security
Internal network placement must not imply trust.

Service-to-service communication must use:
- workload identity or mTLS where supported
- authenticated service requests
- explicit destination allowlists
- least-privilege credentials
- short timeouts and bounded responses
- request correlation and security logging

Services must not communicate through shared unrestricted network segments when a narrower policy is possible.

## Worker isolation
Workers process hostile files and model-related data, so they require stronger isolation than ordinary API services.

Required controls:
- dedicated node pool, namespace, VM, or equivalent boundary
- non-root user and restricted Linux/OS capabilities
- read-only image and filesystem where possible
- per-job temporary workspace
- CPU, memory, process, file, and wall-clock quotas
- no inbound internet access
- restricted outbound access by destination allowlist
- no access to management interfaces
- separate service identity from the API
- termination and replacement after severe processing violations

Worker queues must not permit users to select arbitrary routing keys, hosts, or commands.

## Egress controls
Outbound traffic must be denied by default and explicitly allowlisted.

Allowed destinations should be limited to:
- required database and storage endpoints
- approved queue or broker endpoints
- approved AI/OCR provider endpoints
- approved telemetry endpoints
- approved update or package mirrors in controlled build environments only

Controls must block:
- private address and metadata-service access from untrusted processing jobs
- arbitrary user-provided URLs
- unapproved DNS resolution and redirects
- direct exfiltration channels
- unrestricted package installation at runtime

Provider access must apply data-classification and contractual policy before transmitting document content.

## Data-zone protection
Data services must be private and segmented by function and environment.

Required controls:
- private endpoints or equivalent network access
- service-specific firewall rules
- database roles limited by operation
- separate production, staging, and development data planes
- no shared production credentials
- encryption in transit and at rest
- monitored administrative access
- backup paths separated from normal application paths

A compromised API service must not automatically gain unrestricted read/write access to every data store.

## Management-plane isolation
The management plane must be separate from user and application traffic.

Requirements:
- dedicated administrative identities and devices
- MFA and conditional access
- privileged access workstation or equivalent controls
- bastion, private access, or approved zero-trust administration path
- no direct admin access from general public networks
- just-in-time access for sensitive operations
- command and session auditing
- separate CI/CD identities from human administrator identities

Production deployment credentials must not be available to ordinary build or application workloads.

## CI/CD and supply-chain boundary
Build systems are privileged infrastructure and must be isolated from runtime workloads.

Controls:
- protected branches and reviewed changes
- ephemeral or hardened build runners
- dependency and image scanning before promotion
- signed artifacts and verified provenance where supported
- no production data in build jobs
- no production secrets in pull-request jobs
- deployment approval for sensitive environments
- artifact repository access limited by role

## Monitoring and detection
Network and workload controls must emit security telemetry for:
- denied ingress and egress
- unexpected service-to-service connections
- port scans and repeated connection failures
- worker network-policy violations
- unusual data-store access
- administrative access and rule changes
- workload restarts, crashes, and resource exhaustion
- DNS anomalies and provider access deviations

Logs must be centralized in the security zone without recording credentials or document content.

## Resilience and failure behavior
Network policy failures must fail closed for sensitive paths.

Design requirements:
- dependency outages must not trigger broad firewall relaxation
- health checks must not grant data access
- emergency rules require approval, expiry, and audit
- rate and connection limits must prevent retry storms
- isolated services should degrade without exposing data across zones
- recovery procedures must include policy and identity verification

## Testing and evidence
Before production approval, provide:
- current zone and traffic-flow diagrams
- reviewed firewall and network-policy rules
- external exposure scan
- east-west reachability tests
- worker egress and metadata-service blocking tests
- service-identity authentication tests
- management-plane access review
- container and host hardening evidence
- denied-connection alert verification
- disaster-recovery network restoration test

Re-test after material infrastructure, provider, or routing changes.

## Forbidden behaviors
- public database, graph, vector, queue, or object-store endpoints
- unrestricted worker internet access
- shared flat network with no service policy
- runtime package installation from arbitrary destinations
- management access through public application routes
- production credentials in build or pull-request jobs
- firewall exceptions without owner, expiry, and audit record
- assuming internal IP ranges are trusted

## Acceptance criteria
This phase is complete when every service has a zone, identity, permitted inbound and outbound paths, resource limits, monitoring requirements, and a reviewed owner for its network policy.
