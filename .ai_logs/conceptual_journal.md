# MASTER CONCEPTUAL JOURNAL & AI TELEMETRY LOG

* **Student Name:** Bryan Tiggs  
* **Assigned Domain Module:** Domain 4 - The Research Blog & Project Discussion Board
* **Core Technology Stack:** Python / FastAPI / PostgreSQL / Docker

\================================================================================

## SECTION 1: SYSTEM ENVIRONMENT & TOOL SPECIFICATION

\================================================================================

### 1.1 AI Tool & Engine Deployments

| Tool Context        | Framework / Platform Name & Version                      | Underlying LLM Brain Model String                                                       | Operational Setting / Access Mode                |
| :------------------ | :------------------------------------------------------- | :-------------------------------------------------------------------------------------- | :----------------------------------------------- |
| **Code Generation** | GitHub Copilot - VSCode Interface (VSCode version 1.146) | Copilot Fusion \| Standard (Claude Sonnet 5.5, Claude Opus 5.5, GPT-6 Sol, GPT-6 Astra) | Agent, Interactive, Manual Permissions (Default) |
| **Document/Design** | Copilot Web Interface                                    | Dynamic (OpenAI GPT-5.6, GPT-6 Sol, GPT-6 Astra)                                        | Web Browser Cloud Interface                      |

### 1.2 Verification Telemetry Access Checklist

- [x] Primary Auto-Extracted Session Logs / Appendices Saved to `/.ai_logs/` directory  
- [x] External Chat Documented in .ai_logs\AI_agent_history\agent_log_manual.md

\================================================================================

## SECTION 2: COGNITIVE REFLECTION — CODE GENERATION & COMPREHENSION

\================================================================================

### 2.1 The Architectural Flow

>Requests are routed by FastAPI to the appropriate router in `main.py`. If there is a request body, it is validated against its Pydantic schema. It is then resolved via the service layer (e.g. using `services/posts.py` for a post), which depends on `get_db`. That dependency creates a SQLAlchemy session to translate Python code into database operations. The service layer also handles application logic (such as restricting which users can make posts in a certain thread). Within that session, any changes to the database are handled using `write_transaction` in `persistence.py`. `write_transaction` uses the repository layer (e.g. `repositories/posts.py` and `repositories/tags.py` to create a post and add tags) to update the database. Finally, for the response, the appropriate data is retrieved via the repository layer, serialized using its Pydantic read schema, and returned as the FastAPI response.  `get_db` closes the SQLAlchemy session or rolls it back in the event of integrity errors.

### 2.2 Defensive Edge-Case Evaluation

> The assignment 2 iteration of this project does not have authentication or a way to log in as a certain user, the user creating a thread/post/comment is simply determined by which user ID is included in the post body. I did not realize initially that authentication was within scope for this portion of the project and thus directed the AI away from implementing a login feature or token authorization, and time constraints prevent me from implementing this before moving to the secure codebase of assignment 3. Because there is no authentication at all, this defensive evaluation will be quite limited. However, there are a few things I noticed as issues.

- Input types are validated against their Pydantic schemas, but are not sanitized beyond that. Any input type that allows things such as script tags can be accepted into the database and returned in API responses.
- Error messages can sometimes return information that could potentially aid an attacker. For example, when posting a new user with an existing email address or username, the API responds that the email or username is already in use. There is no login function yet, but knowing used emails or usernames makes it significantly easier for an attacker to access another user's account.
- The AI did not incorporate any rate limiting for API use, which could lead to potential DOS attacks or unrestricted spam posting. Unrestricted spam could also exceed database storage limits or increase the cost of hosting the database.
- This is more a design flaw of my own as I was the one that designed the response structures in `spec.md`, but returning information like user IDs when retrieving threads, posts and comments rather than usernames or display names means attackers can identify and use these IDs to forge requests from other users, potentially with higher privileges.

### 2.3 The AI Agent's "Security Sins"

> I think one of the biggest contributing factors in why the AI did not address certain security issues is the scope that I established in my prompts. I broke my happy-path direction down into several discrete steps, and often instructed the AI not to go any further than the step I gave it on its own. I attempted to give each prompt enough specificity and guidelines that the agent would design what I was looking for the first time without getting confused or needing much revision or manual refactoring, but in doing so I was restraining the agent from implementing anything outside of my expectations, and security measures were deliberately excluded from those expectations.

\================================================================================

## SECTION 3: COGNITIVE REFLECTION — DOCUMENT AUTHORING & THREAT DESIGN

\================================================================================

### 3.1 AI Collaboration Matrix for Security Analysis

> For the SAST triage report, I downloaded copies of the security scan results from Semgrep and SonarQube and provided them to the AI agent (GitHub Copilot) along with a modified summary of the report's requirements from the assignment description. The agent also had access to my full repository for context. After reviewing the first draft, I realized the full access it had along with some of the outdated SonarQube findings being out of the functional_codebase scope led to old code from assignment 1 being assessed, so I had it re-generate the file with a better explanation of the intended scope. From there, I validated that the issues it found were accurate and mapped properly to their CWE IDs, then did some rewriting and restructuring to produce the final report.
> For the security analysis, the agent had the same context along with the newly completed triage report, my defensive edge case evaluation from section 2.2 of this document, a modified summary of the analysis requirements and instructions to include but not limit analysis to the previously documented security findings. After reviewing the document and its findings in detail, I found that there was not much at all that needed to be changed. No further prompts were needed, and the small changes necessary were made manually.  AI history for these documents is logged in `chat_security.json` and summarized in [[chat_security]].md.

### 3.2 Evaluation of Automated Conceptual "Blind Spots"

> Overall I was rather surprised by how thorough and accurate the AI generated documentation was, specifically for the security analysis. I found throughout this project that GitHub Copilot was rather reliable, and I imagine having access to the entire context of the project led to fewer hallucinations or inaccurate references to security issues. It was able to pull enough information on methods such as CWE and STRIDE to accurately use them in its analysis as well. Truthfully, I would have liked to have the AI contribution percentage for the security analysis lower, but I think including the blind spots I noticed beforehand in my prompting led it to cover essentially every security concern I could identify myself as well (at least within my current time constraints).

\================================================================================

## SECTION 4: HUMAN VERIFICATION & AUDIT TRAIL LOG

\================================================================================ *Record every manual configuration test, integration check, dynamic execution verification (Postman, cURL loops), or tool scan triage loop handled completely by you by hand.*

| Timestamp        | Component Target                                                         | Testing/Auditing New Methodology                                  | Verified Outcome / Discovered Defect                                         |
| :--------------- | :----------------------------------------------------------------------- | :---------------------------------------------------------------- | :--------------------------------------------------------------------------- |
| *\[2026-11-29\]* | *`GET /users`*                                                           | *Postman *                                                        | *Failed Check: Seed data email addresses failed email validation*            |
| *\[2026-11-29\]* | *`GET/POST /users`*                                                      | *Postman after fixing seed data*                                  | *Success*                                                                    |
| *\[2026-11-29\]* | *`GET/PATCH /users/{valid user_id}`*                                     | *Postman*                                                         | *Success*                                                                    |
| *\[2026-11-29\]* | *`GET/PATCH /users/{invalid user_id}`*                                   | *Postman*                                                         | *Success: Returned appropriate 404 error*                                    |
| *\[2026-11-29\]* | *`GET/POST /discussions/threads`*                                        | *Postman*                                                         | *Success*                                                                    |
| *\[2026-11-29\]* | *`POST /discussions/threads`*                                            | *Postman with invalid user or incorrect thread hierarchy in body* | *Success: Returned appropriate 422 error*                                    |
| *\[2026-11-29\]* | *`GET/PATCH /discussions/threads/{thread_id}`*                           | *Postman*                                                         | *Success*                                                                    |
| *\[2026-11-29\]* | *`PATCH /discussions/threads/{thread_id}`*                               | *Postman with invalid update data*                                | *Success: Returned appropriate 422 error*                                    |
| *\[2026-11-29\]* | *`GET/POST /discussions/posts`*                                          | *Postman*                                                         | *Success*                                                                    |
| *\[2026-11-29\]* | *`POST /discussions/posts`*                                              | *Postman with invalid user or thread in body*                     | *Success: Returned appropriate 422 error*                                    |
| *\[2026-11-29\]* | *`GET/PATCH /discussions/posts/{post_id}`*                               | *Postman*                                                         | *Success*                                                                    |
| *\[2026-11-29\]* | *`PATCH /discussions/posts/{post_id}`*                                   | *Postman with invalid update data*                                | *Success: Returned appropriate 422 error*                                    |
| *\[2026-11-29\]* | *`PATCH /discussions/posts/{post_id}/report`*                            | *Postman*                                                         | *Success*                                                                    |
| *\[2026-11-29\]* | *`PATCH /discussions/posts/{post_id}/moderation`*                        | *Postman*                                                         | *Success*                                                                    |
| *\[2026-11-29\]* | *`PATCH /discussions/posts/{post_id}/moderation`*                        | *Postman with invalid post id*                                    | *Success: Returned appropriate 404 error*                                    |
| *\[2026-11-29\]* | *`GET/POST /discussions/posts/{post_id}/comments`*                       | *Postman*                                                         | *Success*                                                                    |
| *\[2026-11-29\]* | *`POST /discussions/posts/{post_id}/comments`*                           | *Postman with invalid user, post, or parent comment in body*      | *Success: Returned appropriate 422 error*                                    |
| *\[2026-11-29\]* | *`GET/PATCH /discussions/posts/{post_id}/comments/{commment_id}`*        | *Postman*                                                         | *Success*                                                                    |
| *\[2026-11-29\]* | *`PATCH /discussions/posts/{post_id}/comments/{commment_id}`*            | *Postman with invalid update data*                                | *Success: Returned appropriate 422 error*                                    |
| *\[2026-11-29\]* | *`PATCH /discussions/posts/{post_id}/comments/{commment_id}/report`*     | *Postman*                                                         | *Success*                                                                    |
| *\[2026-11-29\]* | *`PATCH /discussions/posts/{post_id}/comments/{commment_id}/moderation`* | *Postman*                                                         | *Success*                                                                    |
| *\[2026-11-29\]* | *`PATCH /discussions/posts/{post_id}/comments/{commment_id}/moderation`* | *Postman with invalid post id*                                    | *Success: Returned appropriate 404 error*                                    |
| *\[2026-11-30\]* | *`GET /discussions/scopes/{scope_type}/{thread_id}/timeline`*            | *Postman*                                                         | *Success*                                                                    |
| *\[2026-11-30\]* | *`GET /discussions/scopes/{scope_type}/{thread_id}/timeline`*            | *Postman with invalid scope type or thread id*                    | *Success: Returned appropriate error*                                        |
| *\[2026-11-30\]* | *`DELETE /users/{user_id}`*                                              | *Postman*                                                         | *Success: soft delete, closed cascading posts and comments*                  |
| *\[2026-11-30\]* | *`DELETE /discussions/threads/{thread_id}`*                              | *Postman*                                                         | *Success: cascading delete of dependent assets*                              |
| *\[2026-11-30\]* | *`DELETE /discussions/posts/{post_id}`*                                  | *Postman*                                                         | *Success: cascading delete of dependent assets*                              |
| *\[2026-11-30\]* | *`DELETE /discussions/comments/{comment_id}`*                            | *Postman*                                                         | *Success: cascading delete of dependent assets*                              |
| *\[2026-12-3\]*  | *`sast-triage-report.md`*                                                | *validation of issues and CWE assignment*                         | *Success: issues were identified properly and CWE assignments were accurate* |
| *\[2026-12-3\]*  | *`security-analysis.md`*                                                 | *validation of issues and CWE assignment*                         | *Success: results were comprehensive and accurate, few revisions needed*     |

&nbsp;