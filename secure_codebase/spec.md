# Secure RBPDB Service Specification

## Purpose and design

The service stores discussion posts and comments in PostgreSQL. FastAPI validates input, verifies bearer JWTs locally against one configured JWKS endpoint, and applies record-level and scope-level authorization before returning or mutating content. There are deliberately no user or role database entities. JWT `sub` is the sole identity and roles are read from the signed JWT `roles` array.

## Runtime configuration

| Environment variable | Required | Default / format | Purpose |
|---|---:|---|---|
| `DATABASE_URL` | Yes in Compose | `postgresql+psycopg://...`; local default is SQLite | SQLAlchemy database connection |
| `FIELD_ENCRYPTION_KEY` | Yes | URL-safe base64 encoding of exactly 32 random bytes | AES-256-GCM encryption key for moderation notes |
| `JWT_ISSUER` | No | `http://localhost:9000` | Exact expected `iss` claim |
| `JWT_AUDIENCE` | No | `cs763-api` | Required expected `aud` value; string or array containing it is accepted |
| `JWT_JWKS_URL` | No | `http://localhost:9000/.well-known/jwks.json` | Fixed trusted JWKS endpoint; never taken from JWT headers |
| `TOKEN_ISSUER_URL` | No | Unset outside Compose | Test-only issuer endpoint used by integration tests |
| `POSTGRES_DB` | Compose | `rbpdb` | Database created by the PostgreSQL image |
| `POSTGRES_BOOTSTRAP_USER` | Compose | Must be set | Database initialization-only privileged user |
| `POSTGRES_BOOTSTRAP_PASSWORD` | Compose | Must be set | Bootstrap user's secret |
| `APP_DB_USER` | Compose | Must be set | Non-superuser application role |
| `APP_DB_PASSWORD` | Compose | Must be set | Application role secret |

Use the ignored `.env` file for Compose secrets. `.env.example` contains placeholders only. Do not commit generated encryption keys, database passwords, issuer private keys, or `.env`.

## Token validation

Only RS256 and ES256 are accepted. `none`, HMAC, and every other algorithm are rejected before key selection. `kid` is mandatory. The verifier requires and validates `iss`, `sub`, `aud`, `iat`, `nbf`, `exp`, `jti`, and `roles`. The roles claim must be a JSON string array. Only `admin`, `faculty_instructor`, and `student` map to authority; unrecognized role names grant no privilege.

## Authorization and content rules

* Authenticated callers may create discussion posts and comments within scopes they can access. `author_sub` is set from the authenticated `sub`; caller-supplied identity/owner fields are forbidden.
* Only faculty instructors/admins can create announcements or set moderation statuses (`active`, `reported`, `hidden_by_moderator`). Every status change stores the moderator `sub` and an encrypted moderation note.
* Only the post/comment author or an admin can update or delete that record. Every single-record read checks visibility against the selected record and its scope.
* Active and reported content is visible to authenticated callers with access to its scope. Hidden content is visible only to its author, faculty instructors, and admins. This filtering applies before database pagination and counts, including searches, timelines, comment lists, and plain-text comment manifests.
* Unavailable or unauthorized single records consistently return 404. Missing/invalid bearer credentials return 401.
* List queries are bounded: page size 1–100 and offset 0–1,000,000. Database reads use SQL-side limit/offset.
* Moderation notes and the moderator subject are returned only to faculty instructors/admins. AES-256-GCM encrypts the note before storage with a new cryptographically random 12-byte nonce per encrypted value. The note is authenticated during decryption and cannot be queried or sorted.
* Titles, bodies, tags, and author handles are unencrypted for keyword/tag/author search. The displayed `author_handle` is not an identity claim.

## Storage and deployment

Post and comment rows own `author_sub` directly. The former database-backed user, role, and membership records are removed. A local immutable mock dataset supplies scope type, restriction, course/lab membership, and instructor assignments. PostgreSQL is not host-published; the app role is a non-superuser limited to the service database. The API and mock issuer publish only loopback ports. App images install only hash-locked binary wheels and run as UID 10001.

## Local static mock data

The active data is maintained in `app/mock_data.py`; these values are configuration, not token claims:

| Thread ID | Type | Name | Restriction | Members | Instructors |
|---:|---|---|---|---|---|
| 1001 | course | CS763 Secure Software Development | restricted | `alice`, `bob` | `faculty-ada` |
| 2001 | lab | Application Security Lab | restricted | `alice` | `faculty-ada` |
| 3001 | project | Public Research Project | open | `alice`, `bob` | `faculty-ada` |
| 4001 | course | Restricted Faculty Review | closed | none | `faculty-ada` |

Open scopes allow any authenticated caller. Restricted scopes allow listed members and faculty/admin. Closed scopes allow faculty/admin. No other thread or membership exists unless added to this local dataset.
