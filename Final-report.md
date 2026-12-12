# FINAL TECHNICAL SECURITY ENGINEERING REPORT

**Title:** Empirical Security Evaluation of AI-Generated Microservices: Domain 4 - The Research Blog & Project Discussion Board
**Author:** Bryan Tiggs
**Tech Stack:** Python / FastAPI / PostgreSQL / Docker
**AI Agent:** GitHub Copilot
**AI Contribution:** 70%

---

## 1\. Executive Summary & AI Telemetry Disclosure

* Provide a brief overview of your assigned service domain, the AI tools utilized across Phases 1–4, and the overall security transformation achieved between your naive and hardened builds.  

The Research Blog & Project Discussion Board is a backend service that coordinates collaborative project updates, announcements, and interactive comment feeds to streamline communication within active academic project teams and course groups. It supports posts and comments within course, lab, and project scopes, with restrictions and faculty moderation. This service and its documentation were developed primarily with the assistance of GitHub Copilot, though Copilot Desktop was initially used for documentation in Phase 1.

The original `functional_codebase` is a largely unauthenticated CRUD application, developed with a focus on function rather than security. The `secure_codebase` shifts trust from caller-supplied user IDs and roles to verified asymmetric JWTs. It adds owner- and scope-based access checks, hides restricted content, limits list responses with pagination, encrypts moderation notes with AES-256-GCM, and strengthens container and database configuration with non-root execution, private database networking, separate credentials, and locked dependencies.

* **Mandatory AI Contribution Summary:** State the overall percentage of AI-generated code vs. manual human security patches across the semester, and link your primary telemetry logs (`/.ai_logs/`).

Overall AI contribution estimate: 80%

AI logs can be found in `/.ai_logs/AI_agent_history`. The logs for the first 2 assignments are in the `assignment_1` and `assignment_2` folders, and the logs outside of those folders are from a combination of assignments 3 and 4. Chats are separated by session and titled according to session purpose. Readable markdown versions of each chat created using `chat_to_markdown.py`, sourced from https://github.com/peckjon/copilot-chat-to-markdown/

---

## 2\. Empirical Defect Density & Automated DAST Summary

### 2.1 Master Defect Density Comparison (SAST vs. DAST vs. Manual)

Complete the comparative telemetry matrix below using your Phase 2 (Naive) vs. Phase 3 (Secure) scan outputs:

| Metric / Testing Layer                                | Phase 2 (Naive Build)                                       | Phase 3 (Secure Build)             | Delta (% Reduction) |
| :---------------------------------------------------- | :---------------------------------------------------------- | :--------------------------------- | :------------------ |
| **Total Lines of Code (LOC)**                         | 4,440                                                       | 860                                | 80.6%               |
| **SAST True Positives (Semgrep CWEs)**                | 1                                                           | 0                                  | 100%                |
| **Code Quality / Maintainability (SonarQube Smells)** | 1 open code smell                                           | 0                                  | 100%                |
| **DAST Automated Alerts (OWASP ZAP High/Med)**        | 0 (likely due to basic functionality limiting test surface) | 0                                  | N/A                 |
| **Initial GET-only ffuf HTTP 500 responses**           | 21 HTTP 500 responses                                       | 0                                  | 100%               |
| **Boundary ffuf HTTP 500 responses**                   | 3 HTTP 500 responses                                        | 1 HTTP 500 response                | 66.7%              |
| **Manually Verified Exploitable Flaws (PoCs)**        | 2 successful PoCs                                           | 0 successful; both attacks blocked | 100%                |

*LOC is a consistent nonblank, non-comment production source/config line count: application and migration code, database-init code, Dockerfile, and Compose file; tests, documentation, and dependency lock files are excluded. HTTP 500 responses are not necessarily process crashes; see the fuzzer discussion below.*

### 2.2 Automated DAST Scan Triage (OWASP ZAP & Fuzzer Breakdown)

Summarize the raw findings exported into your `dast_scan_results/` directory by separating real runtime threats from scanner noise:

| DAST Alert Severity / Category | Phase 2 Count | Phase 3 Count | True Positives Confirmed | False Positives Filtered |
| :---- | :---- | :---- | :---- | :---- |
| **High Risk** *(e.g., SQLi, Path Traversal)* | 0 | 0 | 0 | 0 |
| **Medium Risk** *(e.g., Missing Security Headers)* | 1 | 1 | 0 | 2 |
| **Low / Informational** | 3,789 | 3,556 | 20 | 7,325 |
| **Unexpected HTTP 500 responses (boundary ffuf)** | 3 | 1 | 4 | 0 |

*ZAP values are alert instances, following [dast_results_summary.md](./dast_scan_results/dast_results_summary.md); true/false-positive totals combine both phases. The Medium alert in each scan is the ZAP-out-of-date tool warning. Low/Informational true positives are the ZAP server-error responses and missing `X-Content-Type-Options` header instances; remaining low/informational alerts were filtered as scanner noise or non-vulnerable behavior. Boundary ffuf counts are separate HTTP observations: four out-of-range ID inputs returned 500, but the evidence does not establish process crashes or exploitability.*

* **Confirmed True Positives:** Identify the exact runtime vulnerabilities OWASP ZAP and/or your API fuzzer successfully caught in the Phase 2 container and confirm if they dropped to zero in Phase 3\.  

ZAP recorded 15 low-risk server-error instances in Phase 2 and zero in Phase 3. The original GET-only ffuf probes recorded 21 HTTP 500 responses in Phase 2 and zero in Phase 3 (seven responses per role pass on the functional API). The later schema-boundary ffuf runs recorded three HTTP 500 responses on the functional API and one on the secure API. Those four responses followed positive IDs above the signed 32-bit database range; the reports contain status/size metadata, not evidence of process termination or exploitability. ZAP also reported six “Application Error Disclosure” instances in Phase 2, but the saved evidence shows only the generic `500 Internal Server Error` response status, not a stack trace or sensitive detail, so these were not confirmed as information disclosure. The missing `X-Content-Type-Options` header was a genuine low-risk hardening gap in both scans (3 Phase 2 instances, 2 Phase 3). Neither scan reported High/Critical, SQL injection, or path-traversal alerts.

* **Filtered False Positives:** Explain which automated warnings were irrelevant to a headless REST API (e.g., ZAP flagging *"Absence of Anti-CSRF Tokens"* on stateless endpoints protected by Bearer JWTs).  

The Medium “ZAP is Out of Date” alert describes the scanner version, not the application. ZAP’s “Application Error Disclosure” alert was not substantiated beyond a generic 500 status. The “Sensitive Information in URL” alert matched the parameter name `user_id` even where the value was empty; expected 4xx responses, cacheability notices, and User-Agent/session-management informational alerts likewise did not establish exploitable defects. ZAP did not report an Anti-CSRF alert; the API uses Bearer authorization rather than cookie-based sessions, so that warning would not apply to these requests.

* **Fuzzer Exceptions:** Detail any mutated inputs (negative numbers, oversized payloads, invalid types) that caused unhandled server crashes or leaked stack traces.

The original ffuf runs were GET-only route probes generated from each live OpenAPI document, with path parameters replaced by `1`. Separate boundary runs then exercised schema-derived POST/PATCH bodies, missing/null/wrong-type fields, string and list size limits, query/path IDs, moderation enums/notes, and selected role-specific writes. The functional run sent 80 requests and recorded three 500s: out-of-range `thread_id` in a post body, `thread_id` query, and `post_id` path. The secure run sent 116 requests and recorded one 500 for an out-of-range `post_id` path. The assumed expectation was a client error for unrepresentable IDs. The functional API also accepted whitespace-only title and comment text (201 each); rejecting blank text was a test assumption beyond its declared minimum-length schema. Both reports record response statuses, not process crashes or stack traces. These tests were rate-limited and are not load or stress tests.

---

## 3\. Hybrid Penetration Testing & Root-Cause Analysis

### 3.1 Scanner-Guided vs. Threat-Model-Guided Exploitation

Summarize your manual Proof-of-Concept (PoC) exploits from `exploit-validation-log.md` across both testing tracks:

* **Track A — Scanner-Guided Exploits (1–2 PoCs):** Describe how you turned high-severity DAST alerts or fuzzer crashes into reproducible `cURL`/script exploits to prove actual runtime compromise.  

There were no High/Medium application alerts to convert into a high-severity exploit. The original GET-only ffuf probes against routes such as `/api/v1/discussions/posts/1` and `/api/v1/users/1` recorded 21 HTTP 500 responses on the naive API and none on the secure API; ZAP independently recorded server-error responses. The later boundary tests found three additional functional HTTP 500 responses and one secure HTTP 500 response for IDs above the signed 32-bit range. These observations indicate unexpected input-error handling, not proven data compromise or process crashes; saved evidence contains no stack trace. Separate role-specific write checks exercised selected owner, faculty, and admin behaviors.

* **Track B — Threat-Model-Guided Exploits (2+ PoCs):** Describe how you manually exploited architectural blind spots that automated scanners missed—specifically **BOLA/IDOR cross-user access (`CWE-639`)**, **JWT signature/claim tampering (`CWE-347`)**, and **domain-specific business logic abuse** (e.g., negative balances, self-grading).

The [exploit-validation-log.md](./exploit-validation-log.md) records two successful Phase 2 PoCs: (1) a student changed another user’s post through a client-selected post ID (CWE-639), receiving `200 OK`; the secure API returned `404`. (2) a caller changed a user’s role through the unprotected user endpoint, and the response showed an elevated role; the secure API has no user/role-management endpoint. This is the domain-specific abuse case: self-assigned faculty/admin authority would enable privileged announcement and moderation actions. The exploit log does not record a separate manual JWT signature/claim-tampering PoC; Phase 2 had no JWT authentication to tamper with. 

Phase 3’s [security regression tests](./secure_codebase/tests/test_security.py) reject invalid signatures, unsupported algorithms, and invalid claims. I manually reviewed these during Phase 3 and am referring to them here as potential exploits the secure container blocks rather than creating additional PoCs, due to time constraints as well as having no real comparison points to draw to the Phase 2 implementation. The [conceptual journal’s manual audit trail](./.ai_logs/AI_agent_history/assignment_2/conceptual_journal.md) and the [Phase 2](./functional_codebase/POSTMAN_MANUAL_TESTS.md) and [Phase 3](./secure_codebase/POSTMAN_MANUAL_TESTS.md) Postman guides represent manual CRUD, validation, and authorization test coverage as well.

### 3.2 Static vs. Dynamic Detection & Why the AI Agent Failed

* **SAST vs. DAST Blind Spots:** Compare what static scanners (Semgrep/SonarQube) caught early versus which vulnerabilities were *only* exposed during live container fuzzing and manual penetration testing.  

Phase 2 SAST confirmed one Semgrep finding (root container execution, CWE-250) and three SonarQube Docker vulnerabilities concerning root execution, source-build installation, and unlocked dependencies; Sonar also recorded one code smell. Four Semgrep SQL-interpolation alerts were false positives because migration identifiers came from fixed allowlists. Static scanners did not identify the application’s role-assignment and object-authorization flaws or the unbounded-list design risk; code review and threat modeling did. Live scans exposed Phase 2 HTTP 500 behavior and an unsubstantiated error-disclosure warning. ZAP found no SQL injection or path traversal. The original secure GET-only ffuf probe had no 500 responses, while the later malformed-input boundary run returned one 500 for an out-of-range post ID; neither scan alone validates all authorization behavior. Manual PoCs were needed to demonstrate role escalation and BOLA. CWE-400 was assessed from the unbounded query implementation and its pagination fix, not from a high-volume load test. Final Semgrep and Sonar checks reported zero findings.

* **AI Root-Cause Analysis:** Analyze *why* your AI agent generated the top 3 vulnerabilities in your codebase when prompted functionally (e.g., prioritizing rapid execution over access checks, defaulting to dynamic string concatenation, or misunderstanding multi-state business rules).

As I stated in my reflection in [conceptual_journal.md, Section 2.3](./.ai_logs/AI_agent_history/assignment_2/conceptual_journal.md), I attribute the security gaps mainly to prompt scope. I split the happy path into narrow steps and instructed the agent not to expand beyond each step, while security requirements were deliberately absent. I also initially treated authentication as out of scope. The agent therefore implemented the requested CRUD flow using caller-provided IDs and roles, without a verified principal or ownership policy; unbounded reads similarly remained because pagination and resource limits were not specified. This was a result of these security requirements being omitted from my prompts, not evidence that the agent misunderstood the domain or intentionally bypassed controls.

---

## 4\. Cross-Service Remediation & Swap Evaluation

* Summarize your empirical findings from the Phase 3 **Closed-Loop Swap** (Track A vs. Track B).  

Applying the prompt architecture to my peer’s unfamiliar review service produced a secure codebase and working Docker build in one iteration. The peer service-context rules were implemented for authenticated review submission, reviewer-only row access, faculty course/lab scope, student-only aggregate access and peer anonymity, rubric permissions, and encrypted review comments. Semgrep found no PA2 baseline findings, flagged one intermediate AES-GCM tag-length issue in the secure code, and reported none in the final scan. That alert was partially accurate because Node.js already defaulted to a 16-byte tag; the code made the length explicit and validated nonce/tag sizes. A later manual review found an unresolved CSV formula-injection risk not reported by Semgrep; it is recorded as a residual risk, not a Semgrep remediation.

* Evaluate how well your Secure-by-Design prompt architecture transferred from your own familiar codebase to your peer's unfamiliar service/domain, highlighting where prompts generalized cleanly and where human intervention remained mandatory.

The shared security requirements transferred well, but effective authorization depended on the peer-specific context: `reviewer_sub` ownership, faculty assignment to courses/labs, student access only to aggregates, peer-review anonymity, rubric roles, and the distinction between encrypted feedback and plaintext scores needed to remain aggregatable. The context also specified faculty-only comment search and local static membership data. Human review was still necessary to validate the Semgrep tag-length alert, verify that privacy and scope rules were actually applied in routes and services, and notice the unflagged CSV formula-injection risk. The comparison and its limits are documented in [cross_service_remediation_analysis.md](./cross_service_remediation_analysis.md), as well as reflection on how the shared prompt could be improved and rely less on the service context section.

---

## 5\. Architectural Recommendations for Autonomous DevSecOps

* Based on your semester-long data, provide **3 concrete engineering guardrails** organizations must enforce when integrating autonomous AI coding agents into production CI/CD pipelines.

1. **Make security requirements part of the prompt and acceptance criteria.** Require each task to identify relevant threats, security constraints, and verifiable acceptance tests, and prevent the agent from silently relaxing them to complete the implementation. Establish the project's security requirements explicitly, do not rely solely on the agent to create and identify security constraints.
2. **Gate deployment on risk-based automated security checks.** Integrate suitable SAST code, dependency, artifact, and DAST runtime security tests into CI/CD, and block releases for failing checks or unresolved findings above the organization’s risk threshold.
3. **Require accountable human review and evidence.** An independent reviewer must inspect authorization and business-logic changes, verify scanner findings and false-positive decisions, and review residual risks; require test/scan evidence and documented risk acceptance before deployment.
