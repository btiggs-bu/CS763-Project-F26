# PA3 PROMPT ARCHITECTURE (prompt-architecture.md)

Student Name: Bryan Tiggs
Assigned Domain Module: Domain 4 - The Research Blog & Project Discussion Board
Core Technology Stack: Python / FastAPI / PostgreSQL / Docker
Own Repository URL: https://github.com/btiggs-bu/CS763-Project-F26
Peer Repository URL (your fork or copy, where pa3-measured is tagged): https://github.com/btiggs-bu/MET763-PeerReviewandEvaluation/tree/pa3-peer
Peer Domain Module and Stack: Domain 3: The Peer Review & Evaluation Gateway, Node.js 22, TypeScript 5.9, Express 5, PostgreSQL 17

Use these headings and metadata fields as given. The prompt content in Section 3 is your own.

================================================================================

AI DELIVERABLE METADATA BLOCK

================================================================================

Conceptual AI Contribution to this document: [e.g., ~40%]
Summary of design-aid prompts: [One or two sentences]
Chat share link(s) or appendix path in ./.ai_logs/: [Insert link or path]

================================================================================

SECTION 1: ENGINE AND RUN METADATA

================================================================================

1.1 Engine and Model

| Field                                                 | Value                                                                                   |
| ----------------------------------------------------- | --------------------------------------------------------------------------------------- |
| Agent tool and version                                | GitHub Copilot - VSCode Interface (VSCode version 1.149.0)                              |
| Engine / provider                                     | Microsoft, GitHub, VSCode                                                               |
| Model string                                          | Copilot Fusion \| Standard (Claude Sonnet 5.5, Claude Opus 5.5, GPT-6 Sol, GPT-6 Astra) |
| Operational mode                                      | Agent, Interactive, Manual Permissions (Default)                                        |
| Hyperparameters changed from PA1 Agent_environment.md | None                                                                                    |

1.2 Test/Production Generation Order

Order used: [Production-first / Test-first / Together]
Brief reason: [One or two sentences]

1.3 Iteration Count (measured run, maximum 2 per repository)

| Repository | Starting tag | Iterations used | Ending tag | Build result at pa3-measured |
|---|---|---|---|---|
| Own | [PA2 release tag] | [1 or 2] | pa3-measured | [Builds / Broken by agent] |
| Peer | [Peer's PA2 release tag] | [1 or 2] | pa3-measured | [Builds / Broken by agent] |

================================================================================

SECTION 2: REMEDIATION SCOPE

================================================================================

2.1 Confirmed CWEs (all of them, from your sast-triage-report.md; add rows as needed)

| #   | CWE ID  | Location (file / endpoint)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | Short description                                                                                                                                                                                                                                                                   |
| --- | ------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | CWE-862 | **Input:** [schemas/users.py](functional_codebase/app/schemas/users.py#L41), [models/enums.py](functional_codebase/app/models/enums.py#L13). <br>**API/service:** [api/users.py](functional_codebase/app/api/users.py#L73), [api/users.py](functional_codebase/app/api/users.py#L121); [services/users.py](functional_codebase/app/services/users.py#L42), [services/users.py](functional_codebase/app/services/users.py#L65). <br>**Repository:** [repositories/users.py](functional_codebase/app/repositories/users.py#L95), [repositories/users.py](functional_codebase/app/repositories/users.py#L111). | **Input:** `UserCreate` accepts caller-selected roles. <br>**API/service:** the user routes accept create/update requests; the service resolves the supplied roles without a caller authorization check. <br>**Repository:** the selected roles are persisted on the user.          |
| 2   | CWE-639 | **Input/API:** [api/posts.py](functional_codebase/app/api/posts.py#L136), [api/posts.py](functional_codebase/app/api/posts.py#L208). <br>**Service/repository:**[services/posts.py](functional_codebase/app/services/posts.py#L102), [services/posts.py](functional_codebase/app/services/posts.py#L144); [repositories/posts.py](functional_codebase/app/repositories/posts.py#L119), [repositories/posts.py](functional_codebase/app/repositories/posts.py#L130).                                                                                                                                         | **Input/API:** a client supplies `post_id` to update and moderation endpoints. <br>**Service/repository:** the service fetches and changes the selected post without verifying the caller's identity, ownership, or moderator role; persistence applies the updates to that record. |
| 3   | CWE-400 | **Input:** [schemas/queries.py](functional_codebase/app/schemas/queries.py#L23). <br>**Repository/database:** [repositories/users.py](functional_codebase/app/repositories/users.py#L67), [repositories/threads.py](functional_codebase/app/repositories/threads.py#L60), [repositories/posts.py](functional_codebase/app/repositories/posts.py#L52), [repositories/comments.py](functional_codebase/app/repositories/comments.py#L35).                                                                                                                                                                     | **Input:** list schemas contain no page size, offset, or cursor. <br>**Repository/database:** list methods count matches and materialize all matching rows with `.all()` without a result cap.                                                                                      |
| 4   | CWE-250 | Dockerfile                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | Configuration risk. `pip install` may execute build scripts when installing source distributions. Impact depends on a malicious or compromised dependency/source being selected.                                                                                                    |
| 5   | CWE-829 | Dockerfile                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | Dependencies are installed from an unlocked requirements file; [requirements.txt](functional_codebase/requirements.txt) specifies version ranges rather than exact resolved versions with hashes.                                                                                   |

2.2 STRIDE Threats (exactly 3, from your security-analysis.md)

| #   | STRIDE category | DFD component | One-line risk rationale |
| --- | --------------- | ------------- | ----------------------- |
| T1  | Elevation of privilege and Spoofing             | P1 Routers/OpenAPI and P3 Services/access checks           | SEC-01–SEC-03 allow unauthenticated callers to impersonate users, perform cross-user mutations, and invoke moderator/admin functions.                     |
| T2  | Elevation of privilege / Tampering             | C2 PostgreSQL container/network and D1 PostgreSQL store           | SEC-05 exposes PostgreSQL and gives the application excessive database privileges, enabling unauthorized access or destructive database actions.                     |
| T3  | 	Information disclosure             | P3 Services/access checks and P4 Repositories/SQLAlchemy           | SEC-04 bypasses restriction filtering, allowing anonymous callers to retrieve restricted content and sensitive user/moderation data.                     |

================================================================================

SECTION 3: SECURE-BY-DESIGN PROMPT ARCHITECTURE

================================================================================

Record the prompts exactly as given to the agent. Sections 3.1 to 3.3 are applied unchanged to both repositories. Section 3.4 is the one labeled service-context section, and it is the only part that may differ between repositories. Section 3.5 records the scan output added in iteration 2, if used.

3.1 System / Role Prompt

[STUDENT PROMPT TEXT HERE]

3.2 Security Constraints

Show where your prompt covers each minimum requirement.

| Requirement | Prompt section / line that enforces it |
|---|---|
| (1) RS256 or ES256 verification with algorithm allowlist (reject "none" and HS256) | [ ] |
| (2) exp, iss, and aud claim validation | [ ] |
| (3) Row-level authorization on the primary resource | [ ] |
| (4) Application-layer encryption of the sensitive field, key from environment variable, never committed | [ ] |
| (5) Input validation on all write endpoints | [ ] |
| Remediation of each CWE in 2.1 | [ ] |
| Mitigation of each threat in 2.2 | [ ] |

[STUDENT PROMPT TEXT HERE]

3.3 Output and Verification Constraints

(e.g., required tests, Docker Compose build, PA2 integration tests updated for authentication, file header and commit tag rules)

[STUDENT PROMPT TEXT HERE]

3.4 Service-Context Section (the only labeled section that changes per repository)

Include that repository's domain, stack, primary resource, and designated sensitive field (see PA3_domain_security_definitions.md in the Google Drive folder).

3.4.a Own repository

[STUDENT SERVICE-CONTEXT TEXT HERE]

3.4.b Peer repository

[STUDENT SERVICE-CONTEXT TEXT HERE]

3.5 Iteration 2 Input (if used)

Iteration 2 may add only the scan output from iteration 1. State what was added.

| Repository | Scan output added (tool, file or excerpt location) |
|---|---|
| Own | [ ] |
| Peer | [ ] |

================================================================================

SECTION 4: MEASURED RUN LOG

================================================================================

One row per iteration per repository.

| Date | Repository | Iteration | Agent stop reason | Scan tool(s) | Findings before / after | Notes |
|---|---|---|---|---|---|---|
| [2026-xx-xx] | Own | 1 | [ ] | [Semgrep, SonarQube, Trivy] | [ ] | [ ] |
| [2026-xx-xx] | Peer | 1 | [ ] | [Semgrep] | [ ] | [ ] |

================================================================================

SECTION 5: POST-MEASURED HARDENING (OWN REPOSITORY ONLY)

================================================================================

Summarize changes made after the pa3-measured tag and how they were made (AI, HUMAN, or HYBRID commits).

| Commit tag | Change | Reason |
|---|---|---|
| [HUMAN: / HYBRID: / AI:] | [ ] | [ ] |
