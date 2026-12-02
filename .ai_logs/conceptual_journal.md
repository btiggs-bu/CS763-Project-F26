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

*Detail exactly how you collaborated with your chosen AI tools to construct your written security requirements, abuse cases, attack trees, and threat modeling frameworks.*

> **\[STUDENT DOCUMENT PROMPTING NARRATIVE HERE\]** *Describe the sequencing of prompts used to generate the security text. Did you utilize role-playing, constraint-based prompting, or multi-turn chaining?*

### 3.2 Evaluation of Automated Conceptual "Blind Spots"

*Analyze the output your document-authoring AI generated. Did the tool hallucinate security threat concepts, overlook critical domain-specific logical risks (like over-allocating hardware inventory pools), or suggest generic text summaries that lacked rigorous engineering context? Detail how you manually audited and revised the AI's structural concepts to match real-world parameters.*

> **\[STUDENT CONCEPTUAL AUDIT TEXT HERE\]**

\================================================================================

## SECTION 4: HUMAN VERIFICATION & AUDIT TRAIL LOG

\================================================================================ *Record every manual configuration test, integration check, dynamic execution verification (Postman, cURL loops), or tool scan triage loop handled completely by you by hand.*

| Timestamp        | Component Target                                                         | Testing/Auditing New Methodology                                  | Verified Outcome / Discovered Defect                              |
| :--------------- | :----------------------------------------------------------------------- | :---------------------------------------------------------------- | :---------------------------------------------------------------- |
| *\[2026-11-29\]* | *`GET /users`*                                                           | *Postman *                                                        | *Failed Check: Seed data email addresses failed email validation* |
| *\[2026-11-29\]* | *`GET/POST /users`*                                                      | *Postman after fixing seed data*                                  | *Success*                                                         |
| *\[2026-11-29\]* | *`GET/PATCH /users/{valid user_id}`*                                     | *Postman*                                                         | *Success*                                                         |
| *\[2026-11-29\]* | *`GET/PATCH /users/{invalid user_id}`*                                   | *Postman*                                                         | *Success: Returned appropriate 404 error*                         |
| *\[2026-11-29\]* | *`GET/POST /discussions/threads`*                                        | *Postman*                                                         | *Success*                                                         |
| *\[2026-11-29\]* | *`POST /discussions/threads`*                                            | *Postman with invalid user or incorrect thread hierarchy in body* | *Success: Returned appropriate 422 error*                         |
| *\[2026-11-29\]* | *`GET/PATCH /discussions/threads/{thread_id}`*                           | *Postman*                                                         | *Success*                                                         |
| *\[2026-11-29\]* | *`PATCH /discussions/threads/{thread_id}`*                               | *Postman with invalid update data*                                | *Success: Returned appropriate 422 error*                         |
| *\[2026-11-29\]* | *`GET/POST /discussions/posts`*                                          | *Postman*                                                         | *Success*                                                         |
| *\[2026-11-29\]* | *`POST /discussions/posts`*                                              | *Postman with invalid user or thread in body*                     | *Success: Returned appropriate 422 error*                         |
| *\[2026-11-29\]* | *`GET/PATCH /discussions/posts/{post_id}`*                               | *Postman*                                                         | *Success*                                                         |
| *\[2026-11-29\]* | *`PATCH /discussions/posts/{post_id}`*                                   | *Postman with invalid update data*                                | *Success: Returned appropriate 422 error*                         |
| *\[2026-11-29\]* | *`PATCH /discussions/posts/{post_id}/report`*                            | *Postman*                                                         | *Success*                                                         |
| *\[2026-11-29\]* | *`PATCH /discussions/posts/{post_id}/moderation`*                        | *Postman*                                                         | *Success*                                                         |
| *\[2026-11-29\]* | *`PATCH /discussions/posts/{post_id}/moderation`*                        | *Postman with invalid post id*                                    | *Success: Returned appropriate 404 error*                         |
| *\[2026-11-29\]* | *`GET/POST /discussions/posts/{post_id}/comments`*                       | *Postman*                                                         | *Success*                                                         |
| *\[2026-11-29\]* | *`POST /discussions/posts/{post_id}/comments`*                           | *Postman with invalid user, post, or parent comment in body*      | *Success: Returned appropriate 422 error*                         |
| *\[2026-11-29\]* | *`GET/PATCH /discussions/posts/{post_id}/comments/{commment_id}`*        | *Postman*                                                         | *Success*                                                         |
| *\[2026-11-29\]* | *`PATCH /discussions/posts/{post_id}/comments/{commment_id}`*            | *Postman with invalid update data*                                | *Success: Returned appropriate 422 error*                         |
| *\[2026-11-29\]* | *`PATCH /discussions/posts/{post_id}/comments/{commment_id}/report`*     | *Postman*                                                         | *Success*                                                         |
| *\[2026-11-29\]* | *`PATCH /discussions/posts/{post_id}/comments/{commment_id}/moderation`* | *Postman*                                                         | *Success*                                                         |
| *\[2026-11-29\]* | *`PATCH /discussions/posts/{post_id}/comments/{commment_id}/moderation`* | *Postman with invalid post id*                                    | *Success: Returned appropriate 404 error*                         |
| *\[2026-11-30\]* | *`GET /discussions/scopes/{scope_type}/{thread_id}/timeline`*            | *Postman*                                                         | *Success*                                                         |
| *\[2026-11-30\]* | *`GET /discussions/scopes/{scope_type}/{thread_id}/timeline`*            | *Postman with invalid scope type or thread id*                    | *Success: Returned appropriate error*                             |
| *\[2026-11-30\]* | *`DELETE /users/{user_id}`*                                              | *Postman*                                                         | *Success: soft delete, closed cascading posts and comments*       |
| *\[2026-11-30\]* | *`DELETE /discussions/threads/{thread_id}`*                              | *Postman*                                                         | *Success: cascading delete of dependent assets*                   |
| *\[2026-11-30\]* | *`DELETE /discussions/posts/{post_id}`*                                  | *Postman*                                                         | *Success: cascading delete of dependent assets*                   |
| *\[2026-11-30\]* | *`DELETE /discussions/comments/{comment_id}`*                            | *Postman*                                                         | *Success: cascading delete of dependent assets*                   |

&nbsp;