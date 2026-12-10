# PHASE 3 SECURITY REMEDIATION & AI TELEMETRY LOG

* **Student Name :** Bryan Tiggs
* **Track A (Own Service):** Domain 4 - The Research Blog & Project Discussion Board | Python / FastAPI / PostgreSQL / Docker
* **Track B (Swapped Service):** Domain 3: The Peer Review & Evaluation Gateway | Node.js 22, TypeScript 5.9, Express 5, PostgreSQL 17
* **AI Tools / Models Used (if changed from Phase 2):** Same as Phase 2 (switched from Manual to Assisted Permissions)
* **Telemetry Log Files / Links:** `/.ai_logs/chat_build.md`, `chat_documentation.md`

---
Conceptual AI Contribution to this document: 70%
Summary of design-aid prompts: Summarize defensive architecture changes
Chat share link(s) or appendix path in ./.ai_logs/: chat_documentation.md, Request 2
___

* ### 1\. Defensive Architecture & Crypto Verification (How the Fixes Work)

*Briefly explain how your AI agent implemented your new security controls (asymmetric JWT signature verification, row-level BOLA checks, input sanitization/database locks). Confirm how you manually verified that no hardcoded keys or weak algorithms were left behind.*

 - **Asymmetric JWT verification:** `app/security.py` accepts only `RS256` and `ES256`. `current_principal()` retrieves keys only from the configured JWKS URL, verifies signatures and required claims, rejects unknown roles, and returns 401 or 503 as appropriate.
- **Row-level BOLA checks:** `app/main.py` applies scope, hidden-content, membership, ownership, moderator, and admin checks. The JWT `sub` becomes `author_sub`; caller-supplied owner fields are rejected by Pydantic.
- **Encryption:** `app/security.py` validates a 32-byte URL-safe Base64 key and uses AES-256-GCM with a fresh 12-byte nonce and authenticated moderation-note context.
- **Input validation:** `app/schemas.py` rejects unknown fields, strips whitespace, limits strings/arrays, and constrains pagination. SQLAlchemy parameter binding prevents direct SQL interpolation.
- **Database isolation:** `docker-compose.yml` removes public database access and separates bootstrap and application credentials. `init-db.sql` creates a non-superuser application role.
- **Key/algorithm verification:** No runtime hardcoded signing or field-encryption key was found. The field key and database credentials must come from `.env`; tests generate ephemeral RSA keys and encryption keys dynamically. `HS256`, `none`, and other weak algorithms appear only as negative test vectors, and runtime verification rejects them.

The initial implementation did not incorporate any encryption algorithms or keys for authentication, and I confirmed that the new codebase does not have keys hardcoded or committed.

---

### 2\. Manual Security Verification & Negative Testing Log

*\*Log the manual exploit re-tests (e.g., forged JWTs, cross-user BOLA attempts) and SAST re-scans you ran by hand to prove your Phase 2 CWEs are closed.\**

> Manual tests and expected results are documented in `secure_codebase/POSTMAN_MANUAL_TESTS`. Creation of these tests is documented in `chat_documentation.md`, Requests 3-5. All tests run yielded expected results and demonstrated security functions are in place and effective.

---

| Date             | Target Endpoint / CWE                                 | Negative Test / Re-Scan Method                         | Verified Outcome                                                       |
| :--------------- | :---------------------------------------------------- | :----------------------------------------------------- | :--------------------------------------------------------------------- |
| *\[2026-12-06\]* | *`Semgrep & SonarQube`*                               | *Ran full CI/CD pipeline on secure code.*              | *0 High/Critical CWEs remaining (Trivy results remediated separately)* |
| *\[2026-12-10\]* | *`Manual verification of required security features`* | *Summarized in `secure_codebase/POSTMAN_MANUAL_TESTS`* | *All tests yielded documented expected outcomes*                       |

&nbsp;