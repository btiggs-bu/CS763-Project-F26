# Semgrep Before/After Comparison

Both services were scanned locally with Semgrep 1.187.0 and `p/default`, with
metrics disabled. There were no scan errors.

| Service | Files scanned | Rules run | Findings |
|---|---:|---:|---:|
| Before — `functional-codebase` | 17 | 213 | 0 |
| After — `secure_codebase` | 27 | 252 | 0 |

The rule counts vary with the files and languages in each service. Semgrep
reported two ignored files for the baseline and four for the secured service.

## Findings

No findings were reported in either service's final scan.

During development, an earlier scan of `secure_codebase` flagged
`javascript.node-crypto.security.gcm-no-tag-length.gcm-no-tag-length` in
`src/encryption.ts` because the AES-GCM authentication tag length was not
specified. The code now sets `authTagLength: 16` and validates the nonce and
tag lengths; the final secured-service scan reports no finding for this rule.
An initial Dockerfile parsing warning was also resolved; the final scan parsed
approximately 100% of lines.
