# PHASE 3 SECURITY REMEDIATION & AI TELEMETRY LOG

* **Student Name :** \[Insert Name\]  
* **Track A (Own Service):** \[e.g., Domain 2: Resource Allocation Hub \| Node.js / Express\]  
* **Track B (Swapped Service):** \[e.g., Domain 1: Artifact Indexer \| Python / FastAPI\]  
* **AI Tools / Models Used (if changed from Phase 2):** \[e.g., Same as Phase 2 / Switched to Claude 3.5 Sonnet\]  
* **Telemetry Log Files / Links:** `/.ai_logs/phase3_trackA.[json/md]` \| `/.ai_logs/phase3_trackB.[json/md]`

---

* ### 1\. Defensive Architecture & Crypto Verification (How the Fixes Work)

*Briefly explain how your AI agent implemented your new security controls (asymmetric JWT signature verification, row-level BOLA checks, and input sanitization/database locks). Confirm how you manually verified that no hardcoded keys or weak algorithms were left behind.*

> **\[STUDENT EXPLANATION HERE\]**

---

### 2\. Manual Security Verification & Negative Testing Log

*\*Log the manual exploit re-tests (e.g., forged JWTs, cross-user BOLA attempts) and SAST re-scans you ran by hand to prove your Phase 2 CWEs are closed.\**

> **\[STUDENT REFLECTION HERE\]**

---

| Date | Target Endpoint / CWE | Negative Test / Re-Scan Method | Verified Outcome |
| :---- | :---- | :---- | :---- |
| *\[2026-11-28\]* | *`PUT /projects/{id}` (CWE-639)* | *Sent User A's JWT to edit User B's project.* | *Blocked (`403 Forbidden`)* |
| *\[2026-11-28\]* | *`JWT Middleware` (CWE-347)* | *Sent forged `alg: none` JWT token.* | *Blocked (`401 Unauthorized`)* |
| *\[2026-11-29\]* | *`Semgrep & SonarQube`* | *Ran full CI/CD pipeline on secure code.* | *0 High/Critical CWEs remaining* |

&nbsp;