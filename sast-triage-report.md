# SAST Triage Report

**Review date:** 2026-12-03 | **Inputs:** `PA2_security_scans/semgrep.sarif`, `PA2_security_scans/sonarqube_issues.csv`
**AI Contribution:** 75%, Initial draft created by GitHub Copilot, followed by manual re-organization and validation of issues and CWE assignment.
## Summary

This triage report highlights 4 validated scan results, one originating from Semgrep and three from SonarQube. Four additional Semgrep findings were reported but have been confirmed false positives, which are documented and explained at the end of the report. The SonarQube raw input also includes scans outside of the `functional_codebase/` directory that have since been marked CLOSED/FIXED after fixing the scope of the scan, and these have been excluded from the report along with one code smell unrelated to security vulnerabilities.

The three in-scope, open SonarQube vulnerabilities are present in `functional_codebase/Dockerfile`: root runtime user, installing dependencies without a binary-only restriction, and installing dependencies without a lock. Semgrep independently reports the root-user issue. Its four SQL-injection alerts are false positives because the interpolated table names come from fixed migration tuples.

This report also identifies and describes three multi-layered vulnerabilities above the scan results. These are code-review findings, not automated scan records.

## Multi-Layered Vulnerabilities

| ID | Finding and formal CWE | Layer trace and technical root cause | Validation |
|---|---|---|---|
| APP-1 | **Unauthenticated privilege assignment — CWE-862: Missing Authorization** | **Input:** `UserCreate` accepts caller-selected roles ([schemas/users.py](functional_codebase/app/schemas/users.py#L41), [models/enums.py](functional_codebase/app/models/enums.py#L13)). **API/service:** the user routes accept create/update requests ([api/users.py](functional_codebase/app/api/users.py#L73), [api/users.py](functional_codebase/app/api/users.py#L121)); the service resolves the supplied roles without a caller authorization check ([services/users.py](functional_codebase/app/services/users.py#L42), [services/users.py](functional_codebase/app/services/users.py#L65)). **Repository:** the selected roles are persisted on the user ([repositories/users.py](functional_codebase/app/repositories/users.py#L95), [repositories/users.py](functional_codebase/app/repositories/users.py#L111)). | **Confirmed in source.** A caller able to reach these endpoints can request `faculty` or `admin` for a new or existing account. |
| APP-2 | **Object-level authorization bypass / IDOR — CWE-639: Authorization Bypass Through User-Controlled Key** | **Input/API:** a client supplies `post_id` to update and moderation endpoints ([api/posts.py](functional_codebase/app/api/posts.py#L136), [api/posts.py](functional_codebase/app/api/posts.py#L208)). **Service/repository:** the service fetches and changes the selected post without verifying the caller's identity, ownership, or moderator role ([services/posts.py](functional_codebase/app/services/posts.py#L102), [services/posts.py](functional_codebase/app/services/posts.py#L144)); persistence applies the updates to that record ([repositories/posts.py](functional_codebase/app/repositories/posts.py#L119), [repositories/posts.py](functional_codebase/app/repositories/posts.py#L130)). | **Confirmed in source.** A reachable API permits unauthorized changes to another user's post, including moderation status. |
| APP-3 | **Unbounded list retrieval — CWE-400: Uncontrolled Resource Consumption** | **Input:** list schemas contain no page size, offset, or cursor ([schemas/queries.py](functional_codebase/app/schemas/queries.py#L23)). **Repository/database:** list methods count matches and materialize all matching rows with `.all()` without a result cap ([repositories/users.py](functional_codebase/app/repositories/users.py#L67), [repositories/threads.py](functional_codebase/app/repositories/threads.py#L60), [repositories/posts.py](functional_codebase/app/repositories/posts.py#L52), [repositories/comments.py](functional_codebase/app/repositories/comments.py#L35)). | **Confirmed design risk.** Large tables or repeated requests can consume database and application memory/CPU; impact depends on data volume and deployment-level rate limits. |
- **CWE-862 — Missing Authorization:** unauthenticated privileged role assignment.
- **CWE-639 — Authorization Bypass Through User-Controlled Key:** post operations accept object IDs without caller/object authorization.
- **CWE-400 — Uncontrolled Resource Consumption:** list endpoints can load every matching record.
## Scan finding inventory

### Semgrep

|   # | Rule                                            | Location                            | CWE     | Disposition                                                                                                                                |
| --: | ----------------------------------------------- | ----------------------------------- | ------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
|   1 | `dockerfile.security.missing-user.missing-user` | `functional_codebase/Dockerfile:23` | CWE-250 | **True positive.** No non-root `USER` is configured, so the container process runs as root by default. Corroborated by SonarQube result 1. |
### SonarQube 

|   # | Rule           | Location                            | Status/type          | CWE      | Disposition                                                                                                                                                                                                          |
| --: | -------------- | ----------------------------------- | -------------------- | -------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
|   1 | `docker:S6471` | `functional_codebase/Dockerfile:10` | OPEN / VULNERABILITY | CWE-250  | **True positive.** The image has no non-root user configuration; the application runs as root by default. Same issue as Semgrep result 1.                                                                            |
|   2 | `docker:S8541` | `functional_codebase/Dockerfile:15` | OPEN / VULNERABILITY | CWE-829* | **True positive configuration risk.** `pip install` may execute build scripts when installing source distributions. Impact depends on a malicious or compromised dependency/source being selected.                   |
|   3 | `docker:S8544` | `functional_codebase/Dockerfile:15` | OPEN / VULNERABILITY | CWE-829* | **True positive.** Dependencies are installed from an unlocked requirements file; [requirements.txt](functional_codebase/requirements.txt) specifies version ranges rather than exact resolved versions with hashes. |

`*` The SonarQube CSV does not provide a CWE for these rules; CWE-829 is the triage mapping for the dependency supply-chain exposure.

- **CWE-250 — Execution with Unnecessary Privileges:** the container's default root user.
- **CWE-829 — Inclusion of Functionality from Untrusted Control Sphere:** dependency installation can execute source build code and dependency versions are not locked. The mapping is triage-assigned, not supplied by the CSV.


## False Positives
|   # | Rule                                                                                   | Location                                                                                      | CWE    | Disposition                                                                                                                                   |
| --: | -------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------- | ------ | --------------------------------------------------------------------------------------------------------------------------------------------- |
|   1 | `python.lang.security.audit.formatted-sql-query.formatted-sql-query`                   | `functional_codebase/alembic/versions/ e903d6ff7eed_create_initial_application_schema.py:212` | CWE-89 | **False positive.** The interpolated `table_name` comes from the fixed tuple `("users", "threads", "posts", "comments")`, not external input. |
|   2 | `python.sqlalchemy.security.sqlalchemy-execute-raw-query.sqlalchemy-execute-raw-query` | Same migration, line 212                                                                      | CWE-89 | **False positive.** Duplicate detector for the same static identifier interpolation as result 1.                                              |
|   3 | `python.lang.security.audit.formatted-sql-query.formatted-sql-query`                   | Same migration, line 280                                                                      | CWE-89 | **False positive.** The interpolated `table_name` comes from the fixed tuple `("threads", "project", "course", "lab")`, not external input.   |
|   4 | `python.sqlalchemy.security.sqlalchemy-execute-raw-query.sqlalchemy-execute-raw-query` | Same migration, line 280                                                                      | CWE-89 | **False positive.** Duplicate detector for the same static identifier interpolation as result 3.                                              |
- **CWE-89 — Improper Neutralization of Special Elements used in an SQL Command:** Semgrep's SQL-injection classification; both reported sites are false positives because identifiers are fixed allowlists. These are migration-time DDL statements. SQL bind parameters cannot substitute identifiers; here, the table identifiers are constrained to hard-coded tuples.