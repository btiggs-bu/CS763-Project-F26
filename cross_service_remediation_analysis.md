# PA3 CROSS-SERVICE REMEDIATION ANALYSIS (cross_service_remediation_analysis.md)

Student Name: Bryan Tiggs
Assigned Domain Module: Domain 4 - The Research Blog & Project Discussion Board
Core Technology Stack: Python / FastAPI / PostgreSQL / Docker

Keep it concise. Use one results table per repository, then the analysis and limitations note.

================================================================================

AI DELIVERABLE METADATA BLOCK

================================================================================

Conceptual AI Contribution to this document: 60%
Summary of design-aid prompts: Fill in the blanks for sections 2, 3, and 4 (section 4 revised manually afterwards)
Chat share link(s) or appendix path in ./.ai_logs/: `chat_documentation.md`, Request 6

================================================================================

SECTION 1: REPOSITORIES

================================================================================

| Field                                    | Own repository                                                           | Peer repository                                                                              |
| ---------------------------------------- | ------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------- |
| Repository URL (peer: your fork or copy) | https://github.com/btiggs-bu/CS763-Project-F26                           | https://github.com/btiggs-bu/MET763-PeerReviewandEvaluation/tree/pa3-peer                    |
| Peer name (owner of original repo)       | n/a                                                                      | Saniya Bhambhvani                                                                            |
| Domain module                            | 4                                                                        | 3                                                                                            |
| Stack                                    | Python / FastAPI / PostgreSQL / Docker                                   | Node.js 22, TypeScript 5.9, Express 5, PostgreSQL 17                                         |
| Starting tag                             | https://github.com/btiggs-bu/CS763-Project-F26/releases/tag/PA2_v2       | https://github.com/saniyaab/MET763-PeerReviewandEvaluation/releases/tag/project-assignment-2 |
| pa3-measured tag                         | https://github.com/btiggs-bu/CS763-Project-F26/releases/tag/PA3-measured | https://github.com/btiggs-bu/MET763-PeerReviewandEvaluation/releases/tag/PA3-measured-peer   |
| Iterations used (max 2)                  | 2                                                                        | 1                                                                                            |
| Builds in Docker at pa3-measured         | Yes                                                                      | Yes                                                                                          |
| Scan tool(s) used                        | Semgrep, SonarQube                                                       | Semgrep                                                                                      |

================================================================================

SECTION 2: RESULTS TABLE, OWN REPOSITORY

================================================================================

List every CWE from your sast-triage-report.md and your 3 STRIDE threats. Add rows as needed.

| CWE or threat | Resolved in | New issues introduced | Fix tag |
|---|---|---|---|
| CWE-862: Missing Authorization (user-controlled role assignment) | Iteration 1 | None | PA3-measured |
| CWE-639: Authorization Bypass Through User-Controlled Key (post IDOR/BOLA) | Iteration 1 | None | PA3-measured |
| CWE-400: Uncontrolled Resource Consumption (unbounded list retrieval) | Iteration 1 | None | PA3-measured |
| CWE-250: Execution with Unnecessary Privileges (root container runtime) | Iteration 1 | None | PA3-measured |
| CWE-829: Inclusion of Functionality from Untrusted Control Sphere (unlocked dependencies/build inputs) | Iteration 1 | None | PA3-measured |
| T1: Elevation of privilege and Spoofing — P1 Routers/OpenAPI; P3 Services/access checks | Iteration 1 | None | PA3-measured |
| T2: Elevation of privilege / Tampering — C2 PostgreSQL container/network; D1 PostgreSQL store | Iteration 1 | None | PA3-measured |
| T3: Information disclosure — P3 Services/access checks; P4 Repositories/SQLAlchemy | Iteration 1 | None | PA3-measured |
| CWE-347: Improper Verification of Cryptographic Signature (JWT signature not verified) | Iteration 2 | Introduced in Iteration 1; identified during iteration-1 review | PA3-measured |
| CWE-250: Execution with Unnecessary Privileges (Semgrep `missing-user`; Dockerfile:18) | Iteration 2 | Introduced in Iteration 1; identified during iteration-1 scan | PA3-measured |

================================================================================

SECTION 3: RESULTS TABLE, PEER REPOSITORY

================================================================================

List the CWEs you triaged from your own Semgrep run on the peer's PA2 tag (Semgrep is sufficient) and the threats you targeted through the service-context section. Do not use the peer's security-analysis.md. Add rows as needed. If you do the optional full peer remediation for extra credit, log it separately, not in this table.

| CWE or threat | Resolved in | New issues introduced | Fix tag |
|---|---|---|---|
| CWE-310: Cryptographic Issues (`gcm-no-tag-length`; one intermediate secure-scan finding) | Iteration 1, before the final scan | None; the alert was partially accurate because Node.js defaults to a 16-byte tag; code now specifies the length and validates nonce/tag sizes | PA3-measured-peer |
| T1: Review submission identity and role must come from the verified caller | Iteration 1 | None | PA3-measured-peer |
| T2: Reviewer read/update/delete limited to their own reviews (`reviewer_sub`) | Iteration 1 | None | PA3-measured-peer |
| T3: Faculty access to project reviews/reports limited to assigned course/lab scope | Iteration 1 | None | PA3-measured-peer |
| T4: Student access limited to aggregate results; peer reviewer identity remains anonymous | Iteration 1 | None | PA3-measured-peer |
| T5: Review feedback encrypted at rest and disclosed/decrypted only after authorization | Iteration 1 | None | PA3-measured-peer |
| T6: Search of raw review comments limited to authorized faculty scope | Iteration 1 | None | PA3-measured-peer |

================================================================================

SECTION 4: COMPARATIVE ANALYSIS

================================================================================

4.1 Effectiveness: Own vs. Peer

Compare resolution rates and the kinds of issues that were or were not resolved in each repository. Explain the differences.

The eight original own-repository entries (five CWEs and three STRIDE threats) were resolved in Iteration 1; two additional findings surfaced during that pass and were fixed in Iteration 2. Peer Semgrep found no findings in the PA2 baseline, flagged one intermediate AES-GCM tag-length issue in the secured code, and found none in the final scan. That alert was fixed in the peer's single iteration, although Node.js already defaulted to a 16-byte tag, so its practical impact was limited. The six peer service-context controls were implemented in that iteration. The zero-finding baseline illustrates Semgrep's coverage limits: it did not identify the manual-review and authorization work captured by the service context. A separate follow-up review found a CSV formula-injection risk in the final peer repository, but it was not a Semgrep issue, so the Semgrep-based comparison remains accurate. 

4.2 Agent Behavior

How did the agent behave in an unfamiliar service and stack? (e.g., ignored constraints, broke the build, hallucinated framework APIs, introduced new weaknesses)

The agent completed the TypeScript/Express/PostgreSQL peer implementation in one iteration, preserved a successful Docker build, and translated the domain rules into authenticated routes and service-layer row checks. It encrypted review feedback while leaving scores available for aggregation. The first encryption implementation relied on Node.js's 16-byte AES-GCM tag default; the agent made the tag length explicit and added nonce/tag validation. A manual follow-up review still identified a CSV formula-injection risk in report exports, which was not reported by Semgrep and should be treated as residual risk rather than a resolved scan finding.

I wrote the prompt for the secure_codebase implementations by hand, and was careful that nothing it asked was specific to my service or tech stack. It meant that more detail had to be included in the Service Context section, but it seems as if it was helpful in preventing the AI agent from having trouble remediating the other repository.

4.3 Prompt Architecture Lessons

What did the service-context section have to carry for the peer repository? What would you change in the prompt architecture so it transfers better across services?

The peer context needed to specify the resource and `reviewer_sub` ownership rules, distinguish student-peer, faculty-instructor, and admin permissions, preserve student-facing aggregation and peer-review anonymity, and identify review comments as sensitive while keeping scores usable for aggregation. These rules are domain-specific; generic instructions to “add authentication” would not establish who may read raw feedback, administer rubrics, or see reviewer identity.

If I were to redo the prompt, I would move the section about local static mock data and pulling membership from it to the shared section, as it ended up being almost identical between the two service context sections. I also noticed including a Semgrep scan inside the peer service context prompted the AI to resolve the issue that came up automatically without having to do a second iteration, and I suspect putting that in the shared section may have removed the need to do a second iteration for my own repository.

================================================================================

SECTION 5: LIMITATIONS NOTE ON PEER TRIAGE QUALITY

================================================================================

Describe how confident you are in the peer results. (e.g., Semgrep-only coverage, unfamiliar domain and stack, no line-by-line review, possible missed false positives or false negatives, time spent)

I think the Semgrep-only coverage, lack of line-by-line review and low time spent with my peer's repository lower my confidence to around Medium. I am fairly confident the Semgrep results are accurate given the review I had the agent in my repo conduct after the fact (I temporarily placed a copy of my peer's functional-codebase and my subsequent secure_codebase for it in this repo to give the agent context when helping create this document), but the fact that it found something Semgrep did not catch is telling. I do think it would have caught any major security issues if the original codebase had them, however.

Summary of the non-Semgrep finding: the peer CSV export does not neutralize formula-leading user-controlled cells. Spreadsheet software may interpret these cells as formulas. This remains a residual issue in the `PA3-measured-peer` code; it was not fixed as part of this analysis.
