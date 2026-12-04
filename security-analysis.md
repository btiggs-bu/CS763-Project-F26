# Security Analysis

**Review date:** 2026-12-03
**AI Contribution:** 90%. Initial draft created by GitHub Copilot. After manual review and validation, generated document is largely sound and required few edits. Initial prompt included summary of my own observations on security flaws, so I did not find much in the way of holes in the analysis that needed to be filled manually. Main manual edit was specifying that posts are required to support rich HTML and thus must be handled differently than other fields that can be restricted to plain text. AI history for this document and `sast-triage-report.md` logged in `chat_security.json` and summarized in [[chat_security]].md.

## Summary

The current implementation is a pre-authentication application, not safe to expose to untrusted users. FastAPI registers the business routers without an authentication dependency or middleware ([app/main.py](functional_codebase/app/main.py#L20)). The API also accepts caller-selected user IDs and roles, permits state changes by object ID without an authenticated actor, and serves content without consistently enforcing the modeled restriction levels.

The highest-priority risks are:

1. **Critical — no authentication/authorization:** callers can impersonate users, assign `faculty`/`admin` roles, mutate other users' content, and invoke moderation functions.
2. **High — direct database exposure and excessive privilege:** Compose publishes PostgreSQL on host port 5432, uses development defaults, and uses the same configured database user for the app and database initialization.
3. **High — information disclosure:** anonymous users can enumerate users and retrieve user emails, content, identifiers, moderation state, and content intended to be restricted.
4. **High — availability and abuse:** there is no application rate limit; list/search/timeline/export queries materialize all matching records; Compose has no resource limits.
5. **Medium — deployment and supply-chain hardening:** the app runs as root, HTTP is directly published, dependency ranges and image tags are mutable, and source-package build steps can run during installation.

Pydantic validation and SQLAlchemy parameterization provide useful protections against malformed data and SQL injection, but do not provide authentication, authorization, context-sensitive output encoding, request throttling, or deployment isolation. Stored strings that look like HTML are not by themselves a confirmed XSS vulnerability in this API: JSON and plain-text responses do not render them as HTML. They become an XSS risk if an in-scope or downstream browser client inserts them into an HTML context unsafely.

This is a static, source-based threat analysis. Compose exposure and operational behavior are inferred from configuration; no live deployment, exploit, load, or penetration testing was performed.

## Security Requirements

These are the defensive baseline for any deployment beyond a trusted local development environment.

| ID    | Requirement                                                                                                                                                                                                           |
| ----- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| SR-01 | Require verified authentication for all user-specific and state-changing operations. Health checks may remain anonymous but must return minimal information.                                                          |
| SR-02 | Derive the actor from a verified principal/session/token. Never treat request `user_id` as proof of identity.                                                                                                         |
| SR-03 | Enforce authorization in service operations for every read and write: object ownership, thread membership, restriction level, and staff/moderator role must be checked against the authenticated principal.           |
| SR-04 | Role assignment is administrative: ordinary registration cannot request `faculty` or `admin`; privilege changes require an authorized administrative workflow and audit event.                                        |
| SR-05 | Return only information authorized for the caller and needed by the client. Treat IDs as identifiers, not credentials; never rely on their secrecy to prevent access.                                                 |
| SR-06 | Use generic, non-enumerable responses for account-creation and authentication flows. Apply throttling to account lookup, registration, password/authentication, and recovery flows before those flows are introduced. |
| SR-07 | Bound every collection, search, timeline, and export operation with pagination, maximum page size, query/payload limits, timeouts, and rate/concurrency limits.                                                       |
| SR-08 | For posts, since rich HTML is a product requirement, sanitize with a narrow allowlist and contextually encode on output; browser consumers must not insert API strings into `innerHTML` unsafely.                     |
| SR-09 | Use TLS for external traffic. Keep PostgreSQL private to the application network, use generated secrets, and give the application a least-privilege database role distinct from the migration role.                   |
| SR-10 | Run the application as a non-root user; constrain container CPU, memory, process count, filesystem writes, and network access.                                                                                        |
| SR-11 | Make builds reproducible: lock direct and transitive dependencies with hashes, pin container images by digest, verify provenance/signatures, and review package build execution.                                      |
| SR-12 | Keep client errors generic; protect/redact server logs; record security-relevant mutations with authenticated actor, target, action, result, timestamp, and request ID.                                               |
| SR-13 | Disable or protect interactive API documentation in production unless required. Configure trusted-host validation and appropriate security headers at the application or ingress.                                     |
| SR-14 | Run migrations as a separate, controlled deployment operation with a least-privilege migration identity. Do not start the public app with schema-migration privileges.                                                |
| SR-15 | Add security-focused integration tests against PostgreSQL and the production authorization/deployment configuration, not only SQLite or dependency-overridden test setups.                                            |

## Findings, Risk Evaluation and Mitigation

Severity is based on the current code/configuration and assumes the service is reachable by an untrusted caller unless explicitly marked conditional.

| ID     | Severity                               | Finding and root cause                                                                                                                                                                                                                                                                                                                                                                                                             | Evidence / CWE                                                                                                                                                                                                                                                                                                                                                                                                            | Mitigation                                                                                                                                                                                                                                                                                                                                   |
| ------ | -------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| SEC-01 | **Critical**                           | **No authentication or caller authorization.** Registered routes depend on a database session, not a verified principal. User IDs supplied in request payloads are then used for role and membership decisions.                                                                                                                                                                                                                    | [main.py](functional_codebase/app/main.py#L20), [api/users.py](functional_codebase/app/api/users.py#L32), [api/posts.py](functional_codebase/app/api/posts.py#L39), [services/posts.py](functional_codebase/app/services/posts.py#L56). **CWE-862**, **CWE-306**.                                                                                                                                                         | Implement authentication; bind operations to the verified principal; default-deny all business routes; allow only narrowly scoped anonymous health checks.                                                                                                                                                                                   |
| SEC-02 | **Critical**                           | **Privilege escalation through user-controlled role assignment.** Create/update schemas accept role names, including `faculty` and `admin`; the service resolves and persists them without checking that the caller is an administrator.                                                                                                                                                                                           | [schemas/users.py](functional_codebase/app/schemas/users.py#L41), [models/enums.py](functional_codebase/app/models/enums.py#L13), [services/users.py](functional_codebase/app/services/users.py#L42), [services/users.py](functional_codebase/app/services/users.py#L65), [repositories/users.py](functional_codebase/app/repositories/users.py#L95). **CWE-862**, **CWE-269**.                                           | Remove role selection from self-service registration. Gate role assignment behind a verified administrator policy, and test that anonymous and ordinary users cannot grant roles.                                                                                                                                                            |
| SEC-03 | **High**                               | **IDOR / unauthorized mutation and moderation.** Update/delete/moderation routes take client-controlled object IDs; service operations load the object and change it without verifying caller identity, ownership, or moderator role. Similar concerns apply to users, threads, and comments.                                                                                                                                      | [api/posts.py](functional_codebase/app/api/posts.py#L123), [api/posts.py](functional_codebase/app/api/posts.py#L154), [api/posts.py](functional_codebase/app/api/posts.py#L193), [services/posts.py](functional_codebase/app/services/posts.py#L102), [services/posts.py](functional_codebase/app/services/posts.py#L136), [services/posts.py](functional_codebase/app/services/posts.py#L144). **CWE-639**, **CWE-862**. | Enforce owner/member/staff/moderator policy in each service operation using the authenticated subject. Separate report actions from moderator actions; test cross-user update, delete, and moderation denial.                                                                                                                                |
| SEC-04 | **High**                               | **Restricted-content disclosure.** List/detail/timeline paths return records without consistently applying the `require_content_access` checks used by some create operations. A caller can enumerate and retrieve posts, comments, threads, and moderation state without a caller identity.                                                                                                                                       | [services/posts.py](functional_codebase/app/services/posts.py#L37), [services/posts.py](functional_codebase/app/services/posts.py#L44), [services/posts.py](functional_codebase/app/services/posts.py#L151), [api/comments.py](functional_codebase/app/api/comments.py#L50), [services/content_access.py](functional_codebase/app/services/content_access.py#L19). **CWE-200**, **CWE-862**.                              | Apply authorization and restriction filtering to every list, get, timeline, and export path; do not assume obscurity of IDs or call ordering. Add tests for open, restricted, and closed content for each role/membership state.                                                                                                             |
| SEC-05 | **High**                               | **Direct database exposure and default credentials.** Compose publishes `5432:5432`; both the application URL and PostgreSQL initialization use the default `rbpdb` credentials if environment overrides are absent. The configured database initialization user is also the runtime app user; the standard PostgreSQL image initializes `POSTGRES_USER` as the cluster superuser.                                                 | [docker-compose.yml](functional_codebase/docker-compose.yml#L21), [docker-compose.yml](functional_codebase/docker-compose.yml#L37), [docker-compose.yml](functional_codebase/docker-compose.yml#L40), [core/config.py](functional_codebase/app/core/config.py#L22). **CWE-284**, **CWE-798**, **CWE-250**.                                                                                                                | Remove the host port mapping outside isolated local development. Use generated deployment secrets and distinct roles: a non-superuser runtime account with only required table privileges, and a separate migration account. Firewall/segment database traffic and rotate any credentials that may have been used outside local development. |
| SEC-06 | **High**                               | **Unbounded reads and missing abuse controls.** Query schemas expose no pagination fields and repositories load all matching records; comments can also be exported as a full text archive. There is no application-level throttling or quota. Anonymous registration and writes make spam/storage exhaustion possible as well.                                                                                                    | [schemas/queries.py](functional_codebase/app/schemas/queries.py#L23), [repositories/posts.py](functional_codebase/app/repositories/posts.py#L52), [repositories/comments.py](functional_codebase/app/repositories/comments.py#L35), [api/comments.py](functional_codebase/app/api/comments.py#L50), [docker-compose.yml](functional_codebase/docker-compose.yml#L10). **CWE-400**, **CWE-770**.                           | Enforce maximum page sizes, bounded exports and search cost, request/body limits, DB statement/connection timeouts, reverse-proxy and per-principal rate limits, quotas for writes/reports, and container/database resource limits.                                                                                                          |
| SEC-07 | **Medium**                             | **Account enumeration and excess personal-data exposure.** Duplicate checks return different `409` messages for an existing username versus email; user list/read responses include email and other profile/role fields. Specific `404` details also identify requested user IDs.                                                                                                                                                  | [services/users.py](functional_codebase/app/services/users.py#L32), [services/users.py](functional_codebase/app/services/users.py#L42), [schemas/users.py](functional_codebase/app/schemas/users.py#L51), [services/users.py](functional_codebase/app/services/users.py#L34). **CWE-204**, **CWE-200**.                                                                                                                   | Restrict user lookup/list endpoints. Minimize response fields. Use a uniform account-creation response where privacy requirements call for it, and rate-limit lookup/registration. Do not treat this as direct account takeover: no login flow is implemented, but the responses disclose account existence and email association.           |
| SEC-08 | **Medium; conditional**                | **Stored markup can become downstream XSS.** Post/comment/display-name schemas accept ordinary strings containing markup; the API stores and returns text. The API itself uses JSON responses and a plain-text comment export, and no server-rendered HTML sink was found, so an XSS in this codebase is not confirmed. Risk arises if a browser consumer renders returned strings as HTML.                                        | [schemas/posts.py](functional_codebase/app/schemas/posts.py#L11), [schemas/comments.py](functional_codebase/app/schemas/comments.py#L12), [api/comments.py](functional_codebase/app/api/comments.py#L50). **CWE-79** (conditional).                                                                                                                                                                                       | Keep content as text and render with safe text APIs. If HTML is explicitly supported, apply a maintained allowlist sanitizer and context-appropriate output encoding. Add browser-consumer tests; do not rely on generic input stripping as the XSS control.                                                                                 |
| SEC-09 | **Medium; production deployment risk** | **Plaintext HTTP exposure.** The app listens on `0.0.0.0:8000` and Compose publishes port 8000 without a TLS proxy in this directory. Traffic exposed beyond a trusted local network can be observed or modified in transit.                                                                                                                                                                                                       | [Dockerfile](functional_codebase/Dockerfile#L23), [docker-compose.yml](functional_codebase/docker-compose.yml#L18). **CWE-319**.                                                                                                                                                                                                                                                                                          | Terminate TLS at a controlled ingress/reverse proxy, redirect HTTP to HTTPS, and do not publish the plaintext application port directly in production.                                                                                                                                                                                       |
| SEC-10 | **Medium**                             | **Root runtime container.** The Dockerfile has no non-root `USER`, so the app process uses the base image's default root identity. This is an open SAST finding.                                                                                                                                                                                                                                                                   | [Dockerfile](functional_codebase/Dockerfile#L10). **CWE-250**.                                                                                                                                                                                                                                                                                                                                                            | Create/use a dedicated unprivileged user, own only required paths, and consider read-only root filesystem and dropped Linux capabilities.                                                                                                                                                                                                    |
| SEC-11 | **Medium**                             | **Mutable dependency and image resolution / build-time code execution.** Requirements use version ranges without a lock/hash file; Docker installs packages without `--only-binary :all:`; base and database images use mutable tags. A source build can execute package build scripts; future resolution can change what code enters an image. This is a supply-chain risk, not proof that a dependency is currently compromised. | [requirements.txt](functional_codebase/requirements.txt#L1), [Dockerfile](functional_codebase/Dockerfile#L10), [Dockerfile](functional_codebase/Dockerfile#L15), [docker-compose.yml](functional_codebase/docker-compose.yml#L33). **CWE-829** (triage mapping).                                                                                                                                                          | Lock direct/transitive versions with hashes, review whether source builds are needed, pin images by digest, verify provenance/signatures, generate an SBOM, and scan dependencies/images in CI.                                                                                                                                              |
| SEC-12 | **Low / defense in depth**             | **Interactive API documentation and broad schema are enabled by default.** `/docs`, `/redoc`, and `/openapi.json` disclose route structure and examples. This is not a substitute for fixing the unauthenticated API, but makes discovery easier.                                                                                                                                                                                  | [app/main.py](functional_codebase/app/main.py#L20). **CWE-200** (low-impact surface disclosure).                                                                                                                                                                                                                                                                                                                          | Disable or protect docs/OpenAPI in production. Avoid sensitive data in examples and schemas.                                                                                                                                                                                                                                                 |
| SEC-13 | **Low / operational**                  | **No application-level mutation audit trail.** Request IDs are added and exceptions are logged, but a successful mutation does not record an authenticated actor because no identity exists. This impedes incident investigation and accountability.                                                                                                                                                                               | [core/exceptions.py](functional_codebase/app/core/exceptions.py#L11), [services/persistence.py](functional_codebase/app/services/persistence.py#L17). **CWE-778** (logging gap).                                                                                                                                                                                                                                          | After authentication is implemented, log actor, action, target, outcome, and request ID for sensitive changes. Protect logs from unauthorized access/tampering, redact personal data/secrets, and define retention.                                                                                                                          |

### SAST reconciliation

- **Semgrep:** one confirmed root-container finding (CWE-250) and four SQL-injection alerts at two migration sites ([line 212](functional_codebase/alembic/versions/e903d6ff7eed_create_initial_application_schema.py#L212), [line 280](functional_codebase/alembic/versions/e903d6ff7eed_create_initial_application_schema.py#L280)). The latter are false positives: each interpolated identifier comes from a fixed local tuple. No request-controlled SQL interpolation was identified.
- **SonarQube:** the three non-closed `functional_codebase/` vulnerabilities are the root runtime user, source-distribution install behavior, and unlocked dependency versions, covered by SEC-10 and SEC-11. The remaining non-closed finding is the `persistence.py` cleanup code smell, not a vulnerability.

### Input validation, sanitization, and output safety

The shared Pydantic base forbids unexpected fields, and schemas impose type, enum, and length constraints ([schemas/common.py](functional_codebase/app/schemas/common.py#L9), [schemas/posts.py](functional_codebase/app/schemas/posts.py#L11), [schemas/comments.py](functional_codebase/app/schemas/comments.py#L12)). These controls reduce malformed input and oversized individual text fields; they do not prove that content is safe to interpret as HTML, SQL, shell syntax, or another output context.

No direct HTML template, shell execution, unsafe deserializer, or dynamic SQL sink was identified in the application. SQLAlchemy expression/ORM operations parameterize values. The reported migration SQL interpolation uses fixed table-name tuples rather than user data; do not “fix” that false positive by interpolating untrusted identifiers. Treat comments as plain text. Posts and any future HTML/rich-text feature needs an explicit content policy, a reviewed sanitizer, and safe browser rendering.

### Errors and account discovery

The exception handler returns generic messages for validation, database, and unexpected server errors, which is good. However, it returns string `HTTPException.detail` values as-is ([core/exceptions.py](functional_codebase/app/core/exceptions.py#L56)). The user service intentionally distinguishes “username already exists” from “email already exists” and gives a specific missing-user response ([services/users.py](functional_codebase/app/services/users.py#L34), [services/users.py](functional_codebase/app/services/users.py#L42)). With public routes and no login flow, this is currently account/profile enumeration and privacy leakage, not evidence that an attacker can authenticate. Keep internal diagnostics in protected logs and normalize public responses where enumeration is not a required product behavior.

### Identifiers and response data

User, thread, post, and comment IDs are included in responses and accepted as path/body identifiers ([schemas/posts.py](functional_codebase/app/schemas/posts.py#L23), [schemas/comments.py](functional_codebase/app/schemas/comments.py#L20)). IDs are not credentials and hiding or randomizing them is not a fix. Their exposure makes it easier to address another object's endpoint, but the security failure is the missing authenticated identity and object-level authorization. Keep IDs for normal API relationships if needed; authorize every operation on the object and minimize unrelated profile fields in responses.

## Abuse Cases

| Actor goal | Likely abuse path | Impact |
|---|---|---|
| Impersonate staff/admin | Create/update a user with `roles=["admin"]`, or submit a privileged `user_id` when creating content. | Unauthorized privilege, announcements, restriction changes, or moderation. |
| Alter/delete another user's content | Enumerate post/thread/comment IDs, then call update/delete routes with those IDs. | Integrity loss, data destruction, service disruption. |
| Read restricted/private data | Enumerate users and content; use list/detail/timeline and comment-export routes without authenticated membership checks. | Exposure of emails, profiles, restricted content, and moderation status. |
| Enumerate accounts | Submit candidate usernames/emails to user creation; compare `409` messages and read user endpoints. | Privacy loss and improved targeting of future authentication/recovery attacks. |
| Exhaust resources or spam | Repeatedly register users, post/comment/report, request full lists/searches, or download comment archives. | Database growth, expensive queries, memory/CPU pressure, log growth, hosting cost, degraded availability. |
| Compromise the database directly | Reach the published PostgreSQL port and try known development defaults or stolen deployment credentials. | Read/change all data; potentially bypass app-layer checks. |
| Inject script into a consuming UI | Store markup in a post/comment/profile field; rely on a browser client to render it as HTML. | Conditional stored XSS in that consumer; not confirmed in the API-only scope. |
| Intercept credentials/data in transit | Connect to the published app port over plaintext HTTP on an untrusted network. | Disclosure or modification of requests and responses. |
| Introduce malicious build content | Exploit mutable dependency/image resolution or a compromised package/registry; run build scripts or deploy the changed artifact. | Build-time or runtime code execution and data access. |

## Attack Trees

### AT-1 — Gain authority as another user or as staff

```text
GOAL: Perform a privileged action as a user the attacker does not control
  OR
  ├─ Choose identity during content creation
  │    ├─ Send POST with another user's user_id
  │    ├─ Service loads that user and checks that user's role/membership
  │    └─ Persist post/comment as the selected user
  ├─ Create/update a privileged user
  │    ├─ Call public POST/PATCH /api/v1/users
  │    ├─ Supply faculty/admin in roles
  │    └─ Service persists roles without caller authorization
  └─ Invoke sensitive operation directly
       ├─ Guess/enumerate object ID
       ├─ PATCH /moderation or update/delete endpoint
       └─ No authenticated actor, owner, or moderator check
IMPACT: unauthorized content creation, privilege escalation, deletion, moderation
```

### AT-2 — Exfiltrate restricted information

```text
GOAL: Read data not intended for the caller
  OR
  ├─ Enumerate directly
  │    ├─ GET /api/v1/users or user/{id} to obtain profiles/emails/roles
  │    ├─ GET thread/post/comment lists to collect IDs and content
  │    └─ Use distinct 404/409 responses as existence signals
  ├─ Read by identifier
  │    ├─ GET restricted thread/post/comment by ID
  │    └─ Service does not bind object visibility to authenticated identity
  └─ Bulk export
       ├─ Request comments with format=txt
       └─ Receive all matching comments without paging/authorization
IMPACT: personal-data disclosure, restricted-content exposure, moderation leakage
```

### AT-3 — Deny service or drive up costs

```text
GOAL: Exhaust application, database, storage, or hosting resources
  OR
  ├─ Amplify reads
  │    ├─ Repeat unpaginated lists/searches/timelines
  │    ├─ Trigger full counts and materialize every matching row
  │    └─ Repeat full comment exports
  ├─ Amplify writes
  │    ├─ Create accounts without throttling
  │    ├─ Post/comment/report repeatedly
  │    └─ Grow persistent database volume
  └─ Target database/network
       ├─ Reach host-published port 5432
       └─ Consume DB connections/queries or mutate data
IMPACT: latency, memory/CPU/database exhaustion, storage/cost growth, outage
```

### AT-4 — Compromise a future build/deployment

```text
GOAL: Cause untrusted code to run in the application container
  OR
  ├─ Compromise or replace a package selected by a version range
  ├─ Cause source-distribution build code to execute during pip install
  ├─ Replace a mutable base/database image tag
  └─ Have CI/deployment consume the changed artifact without lock/hash/digest verification
IMPACT: build/runtime code execution, secret theft, data exfiltration or tampering
```

## Attack Surface Mapping

All API routes below are registered without an authentication dependency. “Highest risk” means directly state-changing, privileged, or bulk-reading operations. Path IDs and `user_id` values are untrusted selectors, not authenticated identities.

| Entry point               | Operations                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               | Main vectors                                                                                                                                              | Risk                                                                  |
| ------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| Health                    | `GET /health`; `GET /health/db` ([api/health.py](functional_codebase/app/api/health.py#L27))                                                                                                                                                                                                                                                                                                                                                                                                                                             | Availability probes; DB-health query amplification; operational-state disclosure.                                                                         | Low to medium; rate-limit DB check if public.                         |
| Users                     | `GET /api/v1/users`; `POST /api/v1/users`; `GET /api/v1/users/{user_id}`; `PATCH /api/v1/users/{user_id}`; `DELETE /api/v1/users/{user_id}` ([api/users.py](functional_codebase/app/api/users.py#L39))                                                                                                                                                                                                                                                                                                                                   | Public profile/email enumeration; role escalation; account existence errors; arbitrary role/profile mutation and soft-delete.                             | **Critical** for POST/PATCH/DELETE; **high** for list/detail.         |
| Threads                   | `GET /api/v1/discussions/threads`; `POST /api/v1/discussions/threads`; `GET /api/v1/discussions/threads/{thread_id}`; `PATCH /api/v1/discussions/threads/{thread_id}`; `DELETE /api/v1/discussions/threads/{thread_id}` ([api/threads.py](functional_codebase/app/api/threads.py#L41))                                                                                                                                                                                                                                                   | Caller-selected creator `user_id`; enumeration; changes/deletion by ID; missing caller/member restriction checks on reads.                                | **Critical** for mutations; **high** for list/detail.                 |
| Posts                     | `GET /api/v1/discussions/posts`; `POST /api/v1/discussions/posts`; `GET /api/v1/discussions/posts/{post_id}`; `PATCH /api/v1/discussions/posts/{post_id}`; `DELETE /api/v1/discussions/posts/{post_id}`; `PATCH /api/v1/discussions/posts/{post_id}/report`; `PATCH /api/v1/discussions/posts/{post_id}/moderation` ([api/posts.py](functional_codebase/app/api/posts.py#L46))                                                                                                                                                           | User impersonation; announcement/restriction abuse; unbounded search; arbitrary update/delete; unauthenticated moderation; restricted-content disclosure. | **Critical** for create/update/delete/moderation; **high** for reads. |
| Comments                  | `GET /api/v1/discussions/posts/{post_id}/comments`; `POST /api/v1/discussions/posts/{post_id}/comments`; `GET /api/v1/discussions/posts/{post_id}/comments/{comment_id}`; `PATCH /api/v1/discussions/posts/{post_id}/comments/{comment_id}`; `DELETE /api/v1/discussions/posts/{post_id}/comments/{comment_id}`; `PATCH /api/v1/discussions/posts/{post_id}/comments/{comment_id}/report`; `PATCH /api/v1/discussions/posts/{post_id}/comments/{comment_id}/moderation` ([api/comments.py](functional_codebase/app/api/comments.py#L50)) | Impersonation; spam; arbitrary edit/delete/moderation; unbounded read/export; stored text for downstream rendering.                                       | **Critical** for mutations/moderation; **high** for reads/export.     |
| Timeline                  | `GET /api/v1/discussions/scopes/{thread_type}/{thread_id}/timeline` ([api/timeline.py](functional_codebase/app/api/timeline.py#L37))                                                                                                                                                                                                                                                                                                                                                                                                     | Bulk unbounded read; restricted post disclosure; ID enumeration.                                                                                          | **High**.                                                             |
| FastAPI docs              | `GET /docs`; `GET /redoc`; `GET /openapi.json` (default FastAPI behavior; app config in [main.py](functional_codebase/app/main.py#L20))                                                                                                                                                                                                                                                                                                                                                                                                  | Route/schema/example discovery; aids enumeration.                                                                                                         | Low alone; raises exposure of already-public API.                     |
| App network               | TCP `8000`, published by Compose ([docker-compose.yml](functional_codebase/docker-compose.yml#L10))                                                                                                                                                                                                                                                                                                                                                                                                                                      | Direct plaintext HTTP, unauthenticated API access, request/body flood.                                                                                    | **Critical** if reachable from untrusted networks.                    |
| Database network          | TCP `5432`, published by Compose ([docker-compose.yml](functional_codebase/docker-compose.yml#L33))                                                                                                                                                                                                                                                                                                                                                                                                                                      | Direct database connection, default credentials, query/data tampering, availability.                                                                      | **High** if host/network reachable.                                   |
| Internal database service | `db:5432` on Compose `backend` bridge                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | App-to-DB trust; a compromised app or overprivileged DB identity has broad data impact.                                                                   | **High** after app compromise.                                        |
| Build pipeline inputs     | Docker base image `python:3.12-slim`; PyPI dependencies from [requirements.txt](functional_codebase/requirements.txt#L1)                                                                                                                                                                                                                                                                                                                                                                                                                 | Mutable resolution, source build hooks, registry compromise.                                                                                              | Medium/conditional, high impact if compromised.                       |
| Operational commands      | Alembic migration CLI and seed loader ([alembic/env.py](functional_codebase/alembic/env.py#L1), [app/seed.py](functional_codebase/app/seed.py#L1))                                                                                                                                                                                                                                                                                                                                                                                       | Deployment/operator credential misuse; schema or fixture mutation. Not HTTP endpoints.                                                                    | High privilege; tightly restrict operator/CI access.                  |
| Container/runtime         | Docker app and Postgres containers ([Dockerfile](functional_codebase/Dockerfile#L1), [docker-compose.yml](functional_codebase/docker-compose.yml#L10))                                                                                                                                                                                                                                                                                                                                                                                   | Root process, missing resource limits, mutable image tags, environment/secret injection.                                                                  | Medium to high depending on deployment.                               |

The application has no CORS middleware. Browsers enforce same-origin restrictions by default; no overly permissive CORS configuration was found. This is not a present CORS vulnerability, though CORS should be explicitly configured if a browser frontend is introduced.

## Data Flow Diagram (DFD)

### Components and trust boundaries

| ID | Component | Boundary / security significance |
|---|---|---|
| E1 | External client/browser | Untrusted network; controls methods, paths, query strings, headers, and request bodies. |
| E2 | Deployment operator/CI | Privileged administrative boundary; supplies environment, starts containers, migrations, and seed operations. |
| E3 | Package and container registries | External supply-chain trust boundary for Python packages and images. |
| C1 | FastAPI application container | Exposes HTTP on host port 8000; currently root/default user and no in-container TLS. |
| P1 | FastAPI routers and OpenAPI | Parses HTTP and dispatches all declared business endpoints; no auth middleware/dependency. |
| P2 | Pydantic request/response schemas | Enforces types, enums, extra-field rejection, and selected length constraints; not identity or output policy. |
| P3 | Service/access-control logic | Business rules, role checks, access checks, moderation, and transaction orchestration. |
| P4 | SQLAlchemy repositories | Builds database operations and materializes results; current list methods return all matches. |
| P5 | Exception handlers and application logger | Converts errors to client envelopes and logs unexpected/database failures with request IDs. |
| D1 | PostgreSQL data store | User/profile/role/content/membership data; reached by app and also published to the host. |
| D2 | Alembic migration process/schema | Changes database schema using configured database credentials; operator/CI initiated. |
| D3 | Seed process/fixtures | Creates example users, roles, and content; operator initiated. |
| D4 | Log sink/host logs | Stores application logs; access, redaction, tamper protection, and retention depend on deployment. |
| C2 | PostgreSQL container/network | Database runtime on Compose bridge, with host port 5432 published. |

### Diagram and flows

```mermaid
flowchart LR
  E1[External client / browser]
  E2[Operator / CI]
  E3[Package and image registries]
  subgraph APP[Application container C1: host TCP 8000]
    P1[FastAPI routers / OpenAPI]
    P2[Pydantic validation]
    P3[Services and access checks]
    P4[SQLAlchemy repositories]
    P5[Exceptions and logger]
    P1 -->|decoded request| P2
    P2 -->|validated DTOs and caller IDs| P3
    P3 -->|CRUD / moderation| P4
    P4 -->|entities and query results| P3
    P3 --> P1
    P1 -->|errors| P5
    P3 -->|DB errors| P5
    P5 -->|generic error envelope / request ID| E1
  end
  subgraph DBNET[Compose bridge / database container C2]
    D1[(PostgreSQL D1)]
  end
  D2[Alembic migrations]
  D3[Seed process / fixtures]
  D4[(Host or external log sink)]
  E1 -->|HTTP 8000: path, query, JSON| P1
  P1 -->|JSON / plain-text responses| E1
  P4 -->|SQLAlchemy statements| D1
  D1 -->|rows / errors| P4
  E1 -->|direct DB traffic if host reachable: TCP 5432| D1
  E2 -->|deployment config / secrets| APP
  E2 --> D2
  E2 --> D3
  D2 -->|DDL / migrations| D1
  D3 -->|fixture inserts| D1
  E3 -->|base images / pip artifacts| APP
  P5 -->|logs / stack traces| D4
```

Trust boundaries are crossed at the external HTTP ingress, the app-to-database connection, deployment/migration operations, registry-to-build consumption, and application-to-log storage. The existing Compose bridge limits ordinary container-to-container reachability, but publishing port 5432 bypasses that boundary for any network able to reach the Docker host. Data responses flow back to clients without a universal caller-based restriction filter.

## Formal STRIDE Matrix

Every component in the DFD is assessed against all six STRIDE categories. “No direct threat identified” means no material threat was established from the reviewed in-scope code/configuration; it is not a substitute for operational controls.

| DFD component                       | Spoofing                                                                                                 | Tampering                                                                                                                            | Repudiation                                                                 | Information disclosure                                                                                  | Denial of service                                                                              | Elevation of privilege                                                                                                         |
| ----------------------------------- | -------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| **E1 External client**              | No credentials or authenticated identity; caller can claim any `user_id`.                                | Controls all body/path/query values accepted by schemas.                                                                             | Mutations cannot be attributed to an authenticated actor.                   | Can enumerate profiles/content and access unfiltered endpoints.                                         | Can repeat unbounded list, export, and mutation requests.                                      | Can supply privileged IDs/roles and invoke admin/moderation paths.                                                             |
| **E2 Operator/CI**                  | Operator/CI credentials are deployment trust roots; theft enables deployment impersonation.              | Can replace environment, images, migration inputs, or seeds.                                                                         | Deployment and data changes need protected audit trail.                     | Can read `.env`/DB configuration and database contents.                                                 | Erroneous migration/configuration can disrupt service.                                         | Operator can control app, DB, migration, and seed privileges.                                                                  |
| **E3 Registries**                   | Registry/package publisher identity or provenance is not verified in repo config.                        | Mutable package/image tags can change artifacts between builds.                                                                      | No build provenance/attestation is configured.                              | Compromised artifacts can exfiltrate environment/data.                                                  | Registry outage or slow resolution can block builds/deployments.                               | Malicious dependency/image can execute in build/runtime context.                                                               |
| **C1 App container**                | No app-level service identity/auth; runs Uvicorn directly.                                               | Root runtime increases impact of process compromise; writable paths not constrained here.                                            | Logs lack authenticated actor for mutations.                                | Plaintext port can expose requests; exception traces may contain operational details in protected logs. | No Compose CPU/memory/process limits or app rate limits.                                       | Default root user broadens post-compromise authority.                                                                          |
| **P1 Routers/OpenAPI**              | All business routes lack authentication dependencies.                                                    | Accepts caller-selected object paths and mutation requests.                                                                          | No actor attached to requests/mutation audit.                               | Docs/schema surface and anonymous responses expose route/data details.                                  | No throttling or request concurrency control.                                                  | User, content, delete, and moderator operations are reachable without policy gates.                                            |
| **P2 Pydantic schemas**             | Schema validation cannot establish caller identity.                                                      | Types/enums/lengths and `extra="forbid"` reduce malformed/unknown fields; allowed role/text fields remain attacker-controlled.       | Validation does not create an audit actor.                                  | Validation errors are generic; downstream response fields may expose data.                              | Field lengths help, but schemas do not bound total request size, arrays, or request frequency. | Accepted `roles`/`user_id` fields permit privilege/identity claims unless service rejects them.                                |
| **P3 Services/access checks**       | Role and membership checks can be evaluated against a caller-selected user.                              | Service operations update/delete records selected by caller IDs.                                                                     | No authenticated actor is recorded for successful mutations.                | List/get/timeline paths do not consistently enforce restriction access.                                 | Full result generation and repeated writes can exhaust resources.                              | Role assignment and moderation checks do not require a verified caller role.                                                   |
| **P4 Repositories/SQLAlchemy**      | Repository calls have no caller context to authorize against.                                            | SQLAlchemy ORM/value binding protects against ordinary SQL injection; untrusted identifiers are not used in runtime SQL composition. | Mutations have no repository audit event.                                   | Repositories load personal data/content and all matching list rows.                                     | Unbounded `.all()` reads and counts amplify query and memory cost.                             | App DB identity has greater privilege than required; direct DB access bypasses service policies.                               |
| **D1 PostgreSQL store**             | Host exposure and default credentials increase unauthorized connection risk.                             | A database principal can modify/delete all data within its grants.                                                                   | DB-level audit configuration is not established by this repository.         | Stores email/profile, roles, membership, content, and moderation state.                                 | Repeated connections/large queries/storage writes can exhaust resources.                       | Compose initializes the app's configured DB user as the image's `POSTGRES_USER`; separate least-privilege role is not defined. |
| **D2 Alembic/schema**               | Migration identity is based on configured DB credentials, not an interactive operator principal.         | Migration code intentionally changes schema/triggers; tampered migration affects all deployments.                                    | Migration actor/version execution should be audited by CI/operator.         | Schema and migration errors may reveal metadata in protected logs.                                      | Long/failed DDL can lock tables or block deployment.                                           | Using the runtime DB identity for migrations violates least privilege if not separated.                                        |
| **D3 Seed process**                 | Seeded identities have no authentication credentials; caller identity is not verified in seed execution. | Re-running seed can change fixture data and roles.                                                                                   | Seed execution needs operator/run audit.                                    | Seed fixtures include sample emails/roles/content.                                                      | Large or repeated seed operations can load DB.                                                 | Seed data includes an admin role; execution should remain non-public and controlled.                                           |
| **P5 Exceptions/logger**            | Request IDs correlate requests but are not caller authentication.                                        | Untrusted content in future log messages could enable log forging unless structured/escaped.                                         | Request IDs help correlation, but do not establish who performed an action. | Generic client errors are good; server stack traces must remain protected and redacted.                 | Repeated failing requests can flood logs and consume I/O.                                      | No direct privilege elevation; logs/config access can aid further attacks.                                                     |
| **D4 Log sink**                     | Log access identity/permissions depend on deployment.                                                    | Unauthorized log writers could erase/alter evidence.                                                                                 | Retention/integrity controls are not defined here.                          | Stack traces/operational metadata may be exposed to log readers.                                        | Error floods can exhaust retention/storage.                                                    | Log administration can conceal or facilitate privileged misuse.                                                                |
| **C2 PostgreSQL container/network** | Published TCP 5432 is reachable from host networks; default credentials raise spoofing risk.             | A connected DB client can change rows/schema within granted privileges.                                                              | No application actor is attached to direct DB operations.                   | Direct DB access reveals all rows allowed by DB grants.                                                 | Connections/storage/query load are not capped in Compose.                                      | Default `POSTGRES_USER` and missing separate runtime role can yield excessive DB authority.                                    |

## Detailed Mitigation Plan

Implement in priority order. A fix is complete only when its denial/allow behavior is covered by tests and reflected in deployment configuration.

### P0 — Before exposing the API to untrusted users

1. **Authentication and identity binding (SEC-01, SEC-02, SEC-03).**
   - Add a reviewed authentication mechanism (managed OIDC or a carefully implemented signed session/token flow).
   - Add a FastAPI dependency that resolves the principal from verified credentials; never accept request-supplied `user_id` as the actor.
   - Remove role fields from self-registration or ignore them; make role assignment administrator-only.
   - Keep service-layer authorization checks even when routers have dependencies, to avoid alternate call paths bypassing policy.
2. **Object authorization and restricted reads (SEC-03, SEC-04).**
   - Require owner, thread-membership, staff, or moderator permission for each update/delete/moderation action.
   - Apply the same restriction policy to list, detail, and timeline reads; filter hidden/deleted/restricted records before serialization.
   - Separate “report” permission from moderator status changes.
   - Add matrix tests for anonymous, owner, other user, member, faculty, and admin roles.
3. **Database isolation and privilege reduction (SEC-05).**
   - Remove `5432:5432` from production Compose; keep DB access on the private backend network.
   - Replace `rbpdb` defaults with generated secrets for local/dev and managed secrets for deployment.
   - Create a runtime DB role with only CRUD privileges needed by the service; use a distinct migration role and avoid cluster-superuser application access.
   - Verify firewall rules and confirm the DB port is unreachable from untrusted hosts.
4. **Resource and abuse controls (SEC-06).**
   - Add `limit`/cursor and `offset` (or keyset pagination) to each list API; enforce a conservative maximum and stable ordering in repositories.
   - Cap comment exports and search cost; require authorization for bulk reads.
   - Apply IP limits at ingress and per-account/action quotas after authentication; specifically protect registration, content creation, reports, moderation, and health/db checks.
   - Set request-body limits, request timeouts, DB statement/connection limits, and container CPU/memory/PID quotas.
5. **Secure external transport (SEC-09).**
   - Terminate TLS at a maintained reverse proxy/ingress; remove direct production exposure of Uvicorn HTTP. Enforce HTTPS and HSTS at the edge.

### P1 — Reduce data, build, and runtime risks

6. **Minimize account and content disclosure (SEC-04, SEC-07).**
   - Restrict `GET /users` and user detail to authorized use; return only fields required by the caller.
   - Normalize account-existence responses where privacy requires it; rate-limit duplicate checks and prevent bulk probing.
   - Keep IDs as ordinary identifiers, but never make them authorization tokens. Add tests showing that knowing another user's ID does not grant access.
7. **Safe text handling (SEC-08).**
   - Ensure comment and user fields are stored as plain text.
   - For posts which are required to store rich HTML, implement allowlist sanitization and test stored payloads in the actual rendering context.
   - Browser clients should render with text APIs and context-specific encoding. 
   - Do not claim generic “sanitize on input” as a substitute for output encoding; it can corrupt legitimate content and still miss context-specific injection.
8. **Supply-chain controls (SEC-11).**
   - Generate a reproducible lock with exact direct/transitive versions and hashes; install with hash checking.
   - Decide whether source distributions are necessary. If not, require wheels; if so, isolate/review build execution.
   - Pin Python/PostgreSQL base images by digest or an approved immutable policy; verify signatures/provenance and scan an SBOM in CI.
9. **Container hardening (SEC-10, SEC-05).**
   - Create a dedicated non-root runtime user; use read-only filesystem where feasible, drop capabilities, and avoid copying secrets into image layers.
   - Keep Postgres internal-only, set resource limits and health checks, and restrict outbound network access from the app where practical.
10. **Docs, host checks, and headers (SEC-12).**
    - Disable `/docs`, `/redoc`, and `/openapi.json` in production or require authorized access.
    - Add trusted-host validation and security headers at ingress; explicitly define CORS origins if a browser frontend is deployed. Do not enable wildcard credentialed CORS.

### P2 — Auditability and continuous assurance

11. **Error and audit policy (SEC-07, SEC-13).**
    - Keep the existing generic validation/500 envelopes. Review every string `HTTPException.detail` for privacy leakage.
    - Log security-relevant actions with principal, operation, object ID, outcome, request ID, and timestamp. Use structured logging, redact secrets/PII, restrict log readers, and set retention/alerting.
12. **Migration/seed controls (SR-14).**
    - Run migrations and seed operations only through trusted deployment/operator workflows.
    - Use a separate migration credential; review migration diffs and preserve a tested backup/rollback strategy.
13. **Security testing (SR-15).**
    - Add integration tests for unauthenticated denial, self-registration role stripping, cross-user access denial, restricted/hidden content filtering, moderator-only operations, and non-enumerable duplicate-account responses.
    - Add pagination maximum, export cap, request-size, and throttling tests.
    - Test Compose production profile for no published DB port, secret injection, non-root app, TLS ingress, and DB least privilege.
    - Keep SQL injection regression coverage for runtime repository queries. The migration interpolation alerts are false positives because their identifiers are fixed allowlists.

## STRIDE Coverage and Residual Risk

The DFD matrix highlights that current defenses are strongest at schema shape and ORM value binding, but weakest at identity, authorization, exposure boundaries, and resource governance. Correcting authentication alone is insufficient: restricted reads, role assignment, object ownership, moderation, rate limiting, database privileges, and deployment controls all need independent enforcement.

Residual risks after code fixes will depend on the production ingress, secret manager, database grants, container runtime, logging platform, browser clients, and package/image registry controls. Those external systems were not present in the scoped repository and must be reviewed in the deployment environment.
