# DAST Results Summary
AI Contribution - 100%

## Scope and configuration

The OWASP ZAP 2.15.0 scans targeted disposable local instances of the functional and secure APIs. Each scan imported the API's live OpenAPI document and ran in API Scan Mode with attack strength **Medium**, alert threshold **Medium**, and Path Traversal (rule 6), SQL Injection (rule 40018), and PostgreSQL SQL Injection (rule 40022) enabled.

The secure ZAP scan used a short-lived Admin bearer token. ffuf v2.1.0 used short-lived Student, Faculty_Instructor, and Admin JWTs from the local mock token issuer. Token values are redacted and are not included in the reports.

The original ffuf telemetry files contain read-only GET route probes derived from each live OpenAPI document. The additional boundary reports cover schema limits, malformed and oversized inputs, query/path IDs, and secure role-specific write checks. They use disposable databases, at most 2 threads and 4 requests/second; they are not load tests. Request payloads and tokens are not stored in the JSON reports.

## OWASP ZAP 2.15.0 findings

Counts below are reported alert instances, not distinct vulnerabilities.

| Alert | Risk | Functional | Secure |
|---|---:|---:|---:|
| Server Error response code returned | Low | 15 | 0 |
| Application Error Disclosure | Low | 6 | 0 |
| X-Content-Type-Options Header Missing | Low | 3 | 2 |
| ZAP is Out of Date | Medium | 1 | 1 |
| Client Error response code returned | Informational | 3,523 | 3,501 |

Other informational alerts on the functional API were Sensitive Information in URL (3), Non-Storable Content (9), Storable and Cacheable Content (2), and User Agent Fuzzer (228). On the secure API they were Non-Storable Content (11), Session Management Response Identified (6), and User Agent Fuzzer (36).

Neither scan reported a High or Critical alert. No SQL injection or path traversal alerts were reported. The Medium “ZAP is Out of Date” alert is about the pinned scanner version, not an API finding. The many informational client-error and fuzzer alerts largely reflect invalid or mutated API requests.

## ffuf v2.1.0 results

### Original GET-only route probes

Each role pass produced the same status distribution for its API. Counts are per role:

| API | OpenAPI paths fuzzed | Requests per role | Statuses per role |
|---|---:|---:|---|
| Functional | 15 | 15 | 200: 2; 404: 1; 405: 4; 422: 1; 500: 7 |
| Secure | 8 | 8 | 200: 1; 404: 4; 405: 2; 422: 1; 500: 0 |

These are the earlier read-only route-probe results; they do not establish write authorization or malformed-body behavior.

### Schema-boundary and role checks

| API | Requests | Status counts | Unexpected HTTP 500s | Other assumption mismatches |
|---|---:|---|---:|---|
| Functional | 80 | 200: 18; 201: 10; 404: 1; 405: 4; 422: 44; 500: 3 | 3 | Whitespace-only post title and comment returned 201 (2 cases) |
| Secure | 116 | 200: 35; 201: 10; 204: 1; 403: 2; 404: 6; 405: 6; 422: 55; 500: 1 | 1 | None besides the HTTP 500 |

The functional API returned HTTP 500 for an out-of-range `thread_id` in a post body, the `thread_id` query, and a `post_id` path. The secure API returned HTTP 500 for an out-of-range `post_id` path. These values exceeded the signed 32-bit database integer range; each was expected to produce a client error rather than a server error. The saved evidence is a response-status observation, not proof of process termination or exploitability.

The functional schemas accept whitespace-only strings under their declared minimum-length rule; the test additionally assumed such text should be rejected as blank. The two 201 responses are therefore documented as an assumption mismatch, not a confirmed violation of the declared schema. For the secure API, the invalid moderation enum returned 422 after correcting the test input to put the invalid value in `mod_status`.

The secure role checks confirmed author updates succeed, a non-owner Faculty_Instructor receives the service's consistent 404 concealment for update/delete, and an Admin can update and delete. Student announcement creation returned 403 while Faculty_Instructor and Admin creation succeeded. Student moderation returned 403 and Faculty_Instructor moderation succeeded. A fresh disposable post was used for the DELETE check; ffuf captured the empty-body 204 using an explicit 200-599 matcher. These checks cover selected role paths, not an exhaustive authorization proof.

#### Test assumptions and limits

- Boundaries follow the API schemas for title/content lengths, tags, moderation notes, enums, pagination, and required fields. The functional API does not declare a tag-count maximum, so its 21 unique tags were treated as valid.
- Whitespace-only title/comment text was assumed semantically blank. This additional business rule is not explicit in the functional schema.
- Unknown or unrepresentable positive IDs were expected to return a client error, not HTTP 500.
- Unauthorized secure row mutations were expected to return 404, matching the service's concealment policy.
- Mutation tests used disposable databases and locally issued tokens. Rate limits were deliberately low; these tests are not throughput, stress, or denial-of-service tests.

## Comparison and outcome

The ZAP results remain unchanged: the secure API had no server-error or application-error-disclosure alerts in those scans, compared with 15 and 6 reported instances respectively on the functional API. Both APIs still reported missing `X-Content-Type-Options` headers, and ZAP reported its own outdated-version alert for both. The new ffuf boundary tests found three and one HTTP 500 responses respectively, so the earlier “zero secure 500s” observation applies only to the initial GET-only probe and ZAP scan. No SQL injection or path traversal alerts were reported.

No API issues were remediated as part of these scans.

## Artifacts

- [naive_zap_report.json](./naive_zap_report.json)
- [secure_zap_report.json](./secure_zap_report.json)
- [naive_api_fuzzing_telemetry.log](./naive_api_fuzzing_telemetry.log)
- [secure_api_fuzzing_telemetry.log](./secure_api_fuzzing_telemetry.log)
- [naive_boundary_fuzz_report.json](./naive_boundary_fuzz_report.json)
- [secure_boundary_fuzz_report.json](./secure_boundary_fuzz_report.json)
