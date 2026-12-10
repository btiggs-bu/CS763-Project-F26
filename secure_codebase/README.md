# Secure RBPDB service

This directory is the reconstructed FastAPI backend. User identity and roles are taken only from verified JWT claims; there are no user or role tables or user-management endpoints. `sub` is the record owner. `author_handle` is display/search data and never grants identity.

## Run locally with Docker Compose

1. Copy `.env.example` to `.env`. Generate a unique encryption key with:

   ```powershell
   python -c "import base64,secrets; print(base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())"
   ```

   Put the result in `FIELD_ENCRYPTION_KEY`; also replace all database password placeholders and keep the same app password in `APP_DB_PASSWORD` and `DATABASE_URL`. `.env` is ignored by git.
2. Start the API, PostgreSQL, and mock token issuer:

   ```powershell
   docker compose up --build -d
   ```
3. Ask the local mock issuer for a token and call the API:

   ```powershell
   $token = (Invoke-RestMethod -Method Post -Uri http://localhost:9000/token -Body @{sub="alice";roles="student"}).access_token
   Invoke-RestMethod -Headers @{Authorization="Bearer $token"} -Uri http://localhost:8000/api/v1/discussions/posts
   ```
4. Run the security and API tests in the test image. This starts its database and issuer dependencies and uses the issuer's real token and negative-token endpoints:

   ```powershell
   docker compose --profile test run --build --rm test
   ```

The test command exits nonzero on any failure. The app and issuer bind only to loopback; PostgreSQL has no published host port and is available only on the private Compose network. The issuer is a development mock and must not be deployed.

## Authentication and authorization

- Bearer tokens must have a trusted `kid`, RS256 or ES256 signature, valid `iss`, `aud`, `iat`, `nbf`, and `exp`, plus a non-empty `sub` and a JSON array of string roles. Only `admin`, `faculty_instructor`, and `student` map to privileges; unrecognized role names grant no authority. `jku` and token-selected key URLs are ignored; only the configured JWKS URL is used. Missing/invalid credentials return 401; an unavailable JWKS endpoint returns 503.
- Every post/comment owner is set from `sub`; owner IDs in request bodies are rejected. Authors or admins may update/delete their own records. An unauthorized or inaccessible single-record request returns **404** consistently, including nonexistent IDs. Faculty instructors/admins may read hidden content, moderate, and create announcements; an author's own hidden content is also readable. Moderation notes and moderator subjects are returned only to faculty/admin.
- Active and reported content can be read by authenticated callers who have scope access. Hidden content is excluded in post lists, search, timelines, comment manifests, and comment lists unless the caller is its author, faculty instructor, or admin. Lists have SQL-side filtering and a maximum page size of 100.
- Course/lab/project scope membership and instructor assignments are local static data in `app/mock_data.py`, not token claims. The sample student `alice` belongs to the CS763 course and AppSec lab; `bob` belongs to the course; `faculty-ada` teaches both. Scope access honors open/restricted/closed. Unknown scopes are rejected.
- Moderation notes are encrypted before persistence with AES-256-GCM using a fresh 96-bit nonce for every value. The key must be URL-safe base64 encoding of exactly 32 random bytes. The field is authenticated on decryption. Notes are not searchable. Post/comment bodies, titles, tags, and handles remain searchable.

## API outline

- `GET/POST /api/v1/discussions/posts`
- `GET/PATCH/DELETE /api/v1/discussions/posts/{post_id}`
- `PATCH /api/v1/discussions/posts/{post_id}/moderation`
- `GET/POST /api/v1/discussions/posts/{post_id}/comments`
- `GET/PATCH/DELETE /api/v1/discussions/posts/{post_id}/comments/{comment_id}`
- `PATCH /api/v1/discussions/posts/{post_id}/comments/{comment_id}/moderation`
- `GET /api/v1/discussions/scopes/{course|lab|project}/{thread_id}/timeline`
- `GET /health`

List and timeline routes accept `page_size` (1–100) and `offset` (0–1,000,000). Posts support keyword, author, type, tag, status, and scope filters. The comments endpoint accepts `format=txt` for a filtered manifest download.

## Configuration and verification

Service settings and the complete local mock dataset are in [spec.md](./spec.md). `requirements.txt` and `requirements-dev.txt` are exact hash-locked dependency sets. The Docker build uses only binary wheels and a non-root application user. Compose initializes a separate non-superuser application role with access limited to the service database.

To run tests without Compose, install `requirements-dev.txt` with hash checking and set `FIELD_ENCRYPTION_KEY`; `pytest` uses isolated in-memory SQLite and signs test JWTs locally. Set `TOKEN_ISSUER_URL=http://localhost:9000` to exercise the mock provider integration test as well.

For focused manual authentication, row-authorization, moderation, and encryption checks, see [POSTMAN_MANUAL_TESTS.md](./POSTMAN_MANUAL_TESTS.md).
