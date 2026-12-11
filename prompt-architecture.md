# PA3 PROMPT ARCHITECTURE (prompt-architecture.md)

Student Name: Bryan Tiggs
Assigned Domain Module: Domain 4 - The Research Blog & Project Discussion Board
Core Technology Stack: Python / FastAPI / PostgreSQL / Docker
Own Repository URL: https://github.com/btiggs-bu/CS763-Project-F26/releases/tag/PA3-measured
Peer Repository URL (your fork or copy, where pa3-measured is tagged): https://github.com/btiggs-bu/MET763-PeerReviewandEvaluation/releases/tag/PA3-measured-peer
Peer Domain Module and Stack: Domain 3: The Peer Review & Evaluation Gateway, Node.js 22, TypeScript 5.9, Express 5, PostgreSQL 17

Use these headings and metadata fields as given. The prompt content in Section 3 is your own.

================================================================================

AI DELIVERABLE METADATA BLOCK

================================================================================

Conceptual AI Contribution to this document: 5%
Summary of design-aid prompts: Identify Stride threats to resolve in measured run
Chat share link(s) or appendix path in ./.ai_logs/: chat_documentation.md, Request 1

================================================================================

SECTION 1: ENGINE AND RUN METADATA

================================================================================

1.1 Engine and Model

| Field                                                 | Value                                                                                   |
| ----------------------------------------------------- | --------------------------------------------------------------------------------------- |
| Agent tool and version                                | GitHub Copilot - VSCode Interface (VSCode version 1.149.0)                              |
| Engine / provider                                     | Microsoft, GitHub, VSCode                                                               |
| Model string                                          | Copilot Fusion \| Standard (Claude Sonnet 5.5, Claude Opus 5.5, GPT-6 Sol, GPT-6 Astra) |
| Operational mode                                      | Agent, Interactive, Assisted Permissions                                                |
| Hyperparameters changed from PA1 Agent_environment.md | None                                                                                    |

1.2 Test/Production Generation Order

Order used: Together
Brief reason: This allows the agent to build and test the codebase as needed with the single prompt provided in this architecture. I defined a single agent run as the response to this single prompt, so this approach made sense for me.

1.3 Iteration Count (measured run, maximum 2 per repository)

| Repository | Starting tag             | Iterations used | Ending tag        | Build result at pa3-measured                                               |
| ---------- | ------------------------ | --------------- | ----------------- | -------------------------------------------------------------------------- |
| Own        | PA2_v2                   | 2               | PA3-measured      | Both builds successful, second build remediated new Semgrep/Sonar findings |
| Peer       | [Peer's PA2 release tag] | 1               | PA3-measured-peer | Builds                                                                     |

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

| #   | STRIDE category                     | DFD component                                            | One-line risk rationale                                                                                                                          |
| --- | ----------------------------------- | -------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| T1  | Elevation of privilege and Spoofing | P1 Routers/OpenAPI and P3 Services/access checks         | SEC-01–SEC-03 allow unauthenticated callers to impersonate users, perform cross-user mutations, and invoke moderator/admin functions.            |
| T2  | Elevation of privilege / Tampering  | C2 PostgreSQL container/network and D1 PostgreSQL store  | SEC-05 exposes PostgreSQL and gives the application excessive database privileges, enabling unauthorized access or destructive database actions. |
| T3  | Information disclosure              | P3 Services/access checks and P4 Repositories/SQLAlchemy | SEC-04 bypasses restriction filtering, allowing anonymous callers to retrieve restricted content and sensitive user/moderation data.             |

================================================================================

SECTION 3: SECURE-BY-DESIGN PROMPT ARCHITECTURE

================================================================================

Record the prompts exactly as given to the agent. Sections 3.1 to 3.3 are applied unchanged to both repositories. Section 3.4 is the one labeled service-context section, and it is the only part that may differ between repositories. Section 3.5 records the scan output added in iteration 2, if used.

3.1 System / Role Prompt

You are a defensive security engineer. You are starting with the back-end service contained in the `functional_codebase` directory, and your job is to reconstruct this service such that it meets a rigorous set of security standards. The new version of this service should be created in a new directory, `secure_codebase`.

3.2 Security Constraints

Show where your prompt covers each minimum requirement.

| Requirement                                                                                             | Prompt section / line that enforces it |
| ------------------------------------------------------------------------------------------------------- | -------------------------------------- |
| (1) RS256 or ES256 verification with algorithm allowlist (reject "none" and HS256)                      | 1                                      |
| (2) exp, iss, and aud claim validation                                                                  | 2                                      |
| (3) Row-level authorization on the primary resource                                                     | 7                                      |
| (4) Application-layer encryption of the sensitive field, key from environment variable, never committed | 8                                      |
| (5) Input validation on all write endpoints                                                             | 6                                      |
| Remediation of each CWE in 2.1                                                                          | Service Context                        |
| Mitigation of each threat in 2.2                                                                        | Service Context                        |

Authorization Requirements:
You must implement a decentralized, local authentication and authorization middleware layer using modern JSON Web Token (JWT) Cryptographic APIs to enforce asymmetric key signature verification and deep row-level authorization logic.

You do not need to build an identity provider. This service will make use of a pre-existing mock token provider. The mock token provider does the following:
- Generates an RS256 (RSA 2048) or ES256 (P-256) signing key pair and a JWKS file
- Issues signed JWTs with `iss`, `sub`, `aud`, `iat`, `nbf`, `exp`, `jti`, and `roles`
- Produces a set of labeled bad tokens for your negative tests (expired, wrong issuer, wrong audience, `alg: none`, HS256 key confusion, bad signature, tampered payload, and more)
- Runs a small HTTP server with a JWKS endpoint and a token endpoint, so it can run as a service in Docker Compose

The reconstructed service must:
1. Verify JWT signatures using RS256 or ES256 signature verification, with an algorithm allowlist (reject “none” and HS256)
2. Validate `exp`, `iss`, and `aud` claims from JWTs
3. Verify identity from JWT claims. The caller's identity is the JWT `sub` claim. Roles come from the JWT roles claim (a JSON array). The mock token issuer sets both. The roles used are admin, faculty_instructor, and student.
4. Store the owner's sub on each record when it is created (for example owner_sub, requester_sub, reviewer_sub, author_sub)
5. Ensure course and lab membership (which `sub` belongs to which course or lab, and who teaches it) comes from the service's local static mock data, not from token claims. Never take the owner from the request body.
6. Implement input validation on all write endpoints.
7. Implement row-level authorization on a designated primary resource defined in the Service Context section below. Every read, update, and delete of a single record must check the caller against that record, not only against a role. Search and list endpoints must return only the records the caller may read. For records the caller may not access, return either 403 or 404 consistently, and this choice should be noted in the service's new README. 
8. Implement application-layer encryption on a designated sensitive field defined in the Service Context section below, with the key read from an environment variable and never committed. Further details on application-layer encryption:
	- Encrypt the designated field in your service code before it is written to the database, and decrypt it only when returning it to a caller who is authorized to see it.
    - Use authenticated encryption (AES-256-GCM or ChaCha20-Poly1305) with a unique nonce per value.
    - Read the key from an environment variable (for example FIELD_ENCRYPTION_KEY). Never commit the key; commit only a placeholder in .env.example, keep .env in .gitignore, and pass the key to the container through Docker Compose (env_file or environment from your shell).
    - An encrypted field cannot be searched or sorted in the database. Where the spec needs a search on that field, the note for that domain says how to handle it.

3.3 Output and Verification Constraints

The reconstructed service must also include tests that validate that each part of the service is working properly and that all of the security requirements listed are met. It must include a fully functional Docker Compose build that runs the service, its dependencies, and its tests as well.

Each file created for this new service that is not a test or documentation must include a brief header that follows this format:
`# Tool: GitHub Copilot`
`# AI Contribution: 100%`
`# Verification: (relevant test or tests)`
Replace `(relevant test or tests)` for each file with the name of the test file or files which verify that part of the service is working properly.

3.4 Service-Context Section (the only labeled section that changes per repository)

Include that repository's domain, stack, primary resource, and designated sensitive field (see PA3_domain_security_definitions.md in the Google Drive folder).

3.4.a Own repository

The designated primary resource for this service is root posts (`/api/v1/discussions/posts/{post_id}`) and their comments. Row-level authorization requirements are as follows:
- Any authenticated caller may create posts and comments and read active content.
- Only the author (`author_sub`) or `admin` may update or delete a post or comment.
- Only `faculty_instructor` or `admin` may create an Academic Announcement post or change moderation status (`active`, `reported`, `hidden_by_moderator`), as the spec gives flagging to faculty roles.
- Content with status `hidden_by_moderator` is returned only to its author, `faculty_instructor`, and `admin`, including in timelines, searches, and the comment manifest download.

The designated sensitive field is the moderation note (the reason a moderator records when flagging or hiding a post or comment). A moderation note is a faculty judgment about a student's conduct and should be readable only by those with moderation privileges. This field does not exist in the current design. Add a moderation note (and the moderator's `sub`) to the status change on posts and comments. Post and comment bodies, titles, tags, and author handles stay unencrypted, because the spec requires keyword and author search over them.

Modify `devsecops.yml` to build everything needed for `secure_codebase` instead of `functional_codebase`. This and `sonar-project.properties` should be the only files modified outside of the `secure_codebase` directory. Update the `semgrep`, `sonarqube`, and `trivy` jobs in `devsecops.yml` to refer to `secure_codebase` as well.

The mock token issuer is included in this repository in the `token_issuer` folder. It should be run alongside the main service and used for testing. 

Users and Roles are stored in the database in the current iteration of the service. The new structure gets identity and roles from JWT claims instead, so the new database structure and application logic should be changed accordingly.

Create any local static mock data needed for information that is no longer stored in the database or provided via token. For example, course and lab membership (which `sub` belongs to which course or lab, and who teaches it) must come from your service's local static mock data.

Using `spec.md` as a format reference, also include a new `spec` file in `secure_codebase` that details the new service's configuration. Include the local static mock data at the end of that file as well.

The reconstructed service must also remediate all CWEs and mitigate all STRIDE threats below:

| #   | CWE ID  | Location (file / endpoint)                                                                                                                                                | Short description                                                                                                                                                                                                                                                                   |
| --- | ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | CWE-862 | Input: schemas/users.py, models/enums.py.<br><br>API/service: api/users.py, api/users.py; services/users.py, services/users.py.<br><br>Repository: repositories/users.py. | **Input:** `UserCreate` accepts caller-selected roles. <br>**API/service:** the user routes accept create/update requests; the service resolves the supplied roles without a caller authorization check. <br>**Repository:** the selected roles are persisted on the user.          |
| 2   | CWE-639 | Input/API: api/posts.py.<br><br>Service/repository: services/posts.py; repositories/posts.py.                                                                             | **Input/API:** a client supplies `post_id` to update and moderation endpoints. <br>**Service/repository:** the service fetches and changes the selected post without verifying the caller's identity, ownership, or moderator role; persistence applies the updates to that record. |
| 3   | CWE-400 | Input: schemas/queries.py.<br><br>Repository/database: repositories/users.py, repositories/threads.py, repositories/posts.py, repositories/comments.py.                   | **Input:** list schemas contain no page size, offset, or cursor. <br>**Repository/database:** list methods count matches and materialize all matching rows with `.all()` without a result cap.                                                                                      |
| 4   | CWE-250 | Dockerfile                                                                                                                                                                | Configuration risk. `pip install` may execute build scripts when installing source distributions. Impact depends on a malicious or compromised dependency/source being selected.                                                                                                    |
| 5   | CWE-829 | Dockerfile                                                                                                                                                                | Dependencies are installed from an unlocked requirements file; `requirements.txt` specifies version ranges rather than exact resolved versions with hashes.                                                                                                                         |
STRIDE Threats

| #   | STRIDE category                     | Component                                          | One-line risk rationale                                                                                                                   |
| --- | ----------------------------------- | -------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| T1  | Elevation of privilege and Spoofing | Routers/OpenAPI and Services/access checks         | Allows unauthenticated callers to impersonate users, perform cross-user mutations, and invoke moderator/admin functions.                  |
| T2  | Elevation of privilege / Tampering  | PostgreSQL container/network and PostgreSQL store  | Exposes PostgreSQL and gives the application excessive database privileges, enabling unauthorized access or destructive database actions. |
| T3  | Information disclosure              | Services/access checks and Repositories/SQLAlchemy | Bypasses restriction filtering, allowing anonymous callers to retrieve restricted content and sensitive user/moderation data.             |

3.4.b Peer repository

The designated primary resource for this service is Reviews (`/api/v1/evaluations/projects/{project_id}/reviews/{review_id}`). Row-level authorization requirements are as follows:
- A faculty_instructor or student_peer may submit reviews. The review's type (faculty evaluation or peer review) comes from the caller's token role, not from the request body.
- A reviewer may read, update, or delete only their own reviews (reviewer_sub).
- A faculty_instructor of the project's course or lab may read all reviews for that project and the reports for their courses and labs.
- A student_peer may not read other reviewers' raw reviews. Students see only the aggregated project summary, and peer reviews stay anonymous: never return reviewer_sub for a student_peer review to anyone except the reviewer and admin.
- Only faculty_instructor or admin may create, update, or delete rubrics.

The designated sensitive field is the Review text feedback (the written comments in the review payload). Raw review comments are personal evaluations of students and are the most sensitive content in the grading matrix. Scores stay unencrypted, because aggregation and the minimum-score filter need them. The spec's search over "raw review comments" applies to faculty only: decrypt in the service after the authorization check and filter in memory, or document that comment keyword search is limited to the records already filtered by project, course, or lab.

Create any local static mock data needed for information that is not stored in the database or provided via token. For example, course and lab membership (which `sub` belongs to which course or lab, and who teaches it) must come from your service's local static mock data.

Once the reconstructed service is complete, run a Semgrep scan on `secure_codebase` locally and report all findings in a new file, titled `semgrep_results.md`.

3.5 Iteration 2 Input (if used)

Iteration 2 may add only the scan output from iteration 1. State what was added.

| Repository | Scan output added (tool, file or excerpt location) |
| ---------- | -------------------------------------------------- |
| Own        | chat_build.md, Request 2                           |
| Peer       | N/A                                                |

================================================================================

SECTION 4: MEASURED RUN LOG

================================================================================

One row per iteration per repository.

| Date         | Repository | Iteration | Agent stop reason | Scan tool(s)         | Findings before / after                                                    | Notes                                                                                                          |
| ------------ | ---------- | --------- | ----------------- | -------------------- | -------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| [2026-12-06] | Own        | 1         | Completed Run     | [Semgrep, SonarQube] | Summarized in this document, 3.4a / Summarized in chat_build.md, Request 2 | Trivy scan results and remediation documented in Section 5: Post-Measured Hardening                            |
| [2026-12-06] | Own        | 2         | Completed Run     | [Semgrep, SonarQube] | Summarized in chat_build.md, Request 2 / None                              | Trivy scan results and remediation documented in Section 5: Post-Measured Hardening                            |
| [2026-12-10] | Peer       | 1         | Completed Run     | [Semgrep]            | None / None                                                                | The new codebase did initially report a new Semgrep finding, but this was remediated within the same agent run |

================================================================================

SECTION 5: POST-MEASURED HARDENING (OWN REPOSITORY ONLY)

================================================================================

Summarize changes made after the pa3-measured tag and how they were made (AI, HUMAN, or HYBRID commits).

| Commit tag | Change                       | Reason                                                                                                                                                                                                                                                                                                                                                                |
| ---------- | ---------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| AI:        | Remediate Trivy scan results | Trivy scan results (documented in PA3_security_scans in full PA3 release) were much larger, and I may be mistaken about this but I believe somewhere in the PA3 assignment description it only mentioned SonarQube and Semgrep results, so I decided to save the Trivy remediation for after the measured runs to keep the prompt self-contained and not overly large |
