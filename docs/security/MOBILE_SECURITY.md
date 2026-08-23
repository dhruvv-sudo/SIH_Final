# Mobile Application Security (SEC-07)

## Purpose
This document defines the security baseline for the DocuMind mobile clients. Mobile devices and application binaries are untrusted environments, so sensitive data and authority must remain controlled by the backend.

This is a design artifact only. It does not modify Flutter or Expo application code.

## Security objectives
- keep authentication material out of insecure device storage
- prevent the mobile client from becoming an authorization authority
- minimize sensitive data cached on the device
- detect tampering and unsafe device conditions where practical
- protect transport and session lifecycle
- prevent sensitive data leakage through screenshots, logs, backups, and sharing
- support remote session revocation and incident response

## Trust model
The mobile app may collect user input and present authorized responses, but it must not be trusted to:
- assert user, tenant, role, or document ownership
- enforce access control without backend verification
- protect embedded secrets from a determined reverse engineer
- validate that a document is safe for processing
- determine whether a user may export or share sensitive data

The backend remains the source of truth for identity, authorization, classification, retrieval scope, and deletion.

## Authentication and token handling
Required controls:
- use short-lived access tokens and rotated refresh tokens
- store tokens only in OS-backed secure storage such as Android Keystore or iOS Keychain
- never store tokens in plaintext preferences, SQLite, logs, analytics, or crash reports
- clear tokens on logout, account removal, credential reset, and remote revocation
- support device/session listing and remote sign-out where available
- require step-up authentication for sensitive exports or administrative actions
- avoid placing credentials or long-lived secrets in the application bundle

Authentication failures must not reveal whether an account, tenant, or document exists.

## Transport security
The client must:
- use HTTPS/TLS for all backend traffic
- validate certificates using platform trust stores
- reject cleartext traffic in production builds
- apply certificate pinning only with a documented rotation and recovery plan where required
- avoid logging URLs or headers containing tokens
- use bounded request timeouts and safe retry behavior

Pinning must not create an emergency path that disables certificate validation globally.

## Authorization and data access
Every sensitive operation must be authorized by the backend.

The client must:
- send only the minimum required identifiers and fields
- treat tenant, role, permission, and ownership values as display data, not authority
- handle authorization failures without retry loops
- avoid prefetching documents outside the active user workflow
- request export permissions separately from view permissions
- clear views and local state when the session is revoked

## Local data protection
Default policy is no persistent storage of government-sensitive document content unless explicitly approved.

Where local storage is required:
- use encrypted, OS-protected storage
- bind cached data to the authenticated user and tenant
- store only the minimum necessary content
- apply expiration and cache invalidation
- encrypt local databases and temporary files
- prevent sensitive data from entering general device backups
- securely delete temporary files and cached artifacts
- document behavior when the device is offline

Downloaded reports, previews, and exports must use explicit user permission and a controlled sharing flow.

## Screenshots, clipboard, and sharing
For sensitive screens, apply policy-based controls for:
- screenshots and screen recording
- clipboard copying
- system share sheets
- deep links and URL previews
- notification content
- recent-apps previews
- printing and external display

Controls should be configurable by classification and customer policy. The app must not put document text or tokens into notifications or clipboard by default.

## Device and application integrity
Where supported by the deployment and threat model:
- use app attestation or integrity signals
- detect rooted or jailbroken devices as a risk signal
- detect debugger, tampering, and unsafe runtime conditions
- enforce minimum supported OS and security patch levels
- use release builds without debug interfaces
- sign binaries through protected CI/CD credentials
- verify package identity and signing configuration before release

Integrity signals should trigger proportionate controls such as reauthentication, read-only mode, or session revocation. They must not replace server-side authorization.

## Mobile logging and analytics
Mobile telemetry must be privacy-minimized.

Prohibited in logs and analytics:
- access tokens, refresh tokens, passwords, or keys
- raw document content or OCR text
- sensitive prompts and model context
- full URLs containing secrets or identifiers where avoidable
- unredacted personal or government-sensitive data

Crash reports must be reviewed for sensitive-data collection and access-controlled by environment.

## Updates and supply chain
Mobile releases must have:
- protected signing keys
- reproducible or traceable build metadata
- dependency and SDK vulnerability scanning
- release approval and artifact provenance
- supported-version and forced-update policy for critical vulnerabilities
- rollback plan that does not reintroduce insecure versions

Third-party SDKs must be reviewed for data collection, network access, and security impact.

## Mobile incident response
The platform must support:
- remote session and refresh-token revocation
- forced reauthentication
- blocking compromised app versions
- notification and remediation for suspected device compromise
- preservation of relevant audit events without collecting raw documents
- secure handling of lost or stolen device reports

Local data exposure must be assessed separately from backend exposure.

## Testing and evidence
Before production approval, provide:
- MASVS-aligned mobile threat assessment
- secure storage and logout tests
- token leakage and log-redaction tests
- TLS and certificate-validation tests
- authorization failure and tenant-isolation tests
- screenshot, clipboard, backup, and sharing tests
- rooted/jailbroken and tampering behavior tests
- dependency, signing, and release-pipeline review
- static analysis and mobile penetration-test results

## Forbidden behaviors
- embedding production API keys or signing secrets in the app
- treating client-supplied tenant or role data as authoritative
- storing tokens in plaintext or general preferences
- logging document content or authentication material
- allowing unrestricted sensitive content in clipboard, notifications, or backups
- disabling TLS validation to work around connectivity failures
- relying on obfuscation as the only protection for secrets
- exposing internal service or storage endpoints to the mobile app

## Acceptance criteria
This phase is complete when mobile authentication, transport, local data, sharing, integrity, telemetry, release, and incident-revocation controls are defined by data classification and verified against an approved MASVS/MASTG scope.
