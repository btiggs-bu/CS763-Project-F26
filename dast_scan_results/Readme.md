# DAST TELEMETRY & FUZZING MANIFEST

* **Student Name:** Bryan Tiggs
* **Assigned Domain & Stack:** Domain 4 - The Research Blog & Project Discussion Board | Python / FastAPI / PostgreSQL / Docker
* **DAST Tools Utilized:** OWASP ZAP v2.15.0 (API Scan Mode), ffuf v2.1.0
* **AI Contribution:** 40%

## 1. Directory Contents

* `naive_zap_report.json` — ZAP API scan results for the functional (Phase 2) service.
* `secure_zap_report.json` — ZAP API scan results for the secure (Phase 3) service.
* `naive_api_fuzzing_telemetry.log` — Original functional API GET-only route-probe telemetry.
* `secure_api_fuzzing_telemetry.log` — Original secure API GET-only route-probe telemetry.
* `naive_boundary_fuzz_report.json` — Functional API schema-boundary and malformed-input results.
* `secure_boundary_fuzz_report.json` — Secure API schema-boundary and selected role-based write results.
* `dast_results_summary.md` — Findings, comparisons, assumptions, and limitations.

## 2. Scan Execution Parameters

* **OpenAPI definitions:** Generated from each running API's `/openapi.json`.
* **ZAP authentication:** The secure scan used a short-lived Admin JWT.
* **ffuf authentication:** The initial secure route probes used Student, Faculty_Instructor, and Admin JWTs. Boundary checks used local short-lived role tokens where authorization was in scope; secrets are not saved.
* **ZAP policy:** API Scan Mode, Medium attack strength and alert threshold; SQLi and Path Traversal rules enabled.
* **Boundary tests:** ffuf v2.1.0; schema-derived request bodies and boundary values, 2 threads, maximum 4 requests/second, timeout 10 seconds. Tests ran against disposable local databases. The Admin DELETE verification used an explicit 200-599 status matcher to capture the empty-body 204.
* **Scope limitation:** Boundary mutation is not a load/stress test. Reported HTTP 500 responses do not establish that a process crashed or that the condition is exploitable. No API issues were remediated during scanning.
