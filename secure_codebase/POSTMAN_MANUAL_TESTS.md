# Secure API and Security Tests in Postman

These focused manual tests demonstrate authentication, post ownership checks,
role restrictions, and moderation-note encryption using the local development
stack. The mock token issuer is for local testing only; do not deploy it.

## Before you start

1. Follow [README.md](./README.md#run-locally-with-docker-compose) to configure
   `secure_codebase/.env` and start the services:
   ```powershell
   docker compose up --build -d
   ```
2. Confirm `GET http://localhost:8000/health` returns `200 OK`.
3. In Postman, create an environment with:
   - `baseUrl`: `localhost:8000`
   - `issuerUrl`: `localhost:9000`
4. For JSON API requests, select **Body → raw → JSON** and set
   `Content-Type: application/json`. Use **Authorization → Bearer Token** and
   enter the corresponding token variable shown below.

The local data contains restricted course `1001`, whose members include `alice`
and `bob`. A hidden post is not readable by Bob, even though he is a course
member; single-record denial returns `404` to avoid disclosing whether an
inaccessible record exists.

## 1. Get tokens

### Alice: student token

- **Request:** `POST {{issuerUrl}}/token`
- **Body:** Select **x-www-form-urlencoded**:
  | Key | Value |
  |---|---|
  | `sub` | `alice` |
  | `roles` | `student` |
- **Expect:** `200 OK`, with an `access_token`.
- **Post-response script:**
  ```javascript
  pm.environment.set("aliceToken", pm.response.json().access_token);
  ```

### Bob: the issuer's `other_sub` token

- **Request:** `GET {{issuerUrl}}/negative?sub=alice&other_sub=bob`
- **Expect:** `200 OK`, with `valid_other_user.token`, a valid token for Bob.
- **Post-response script:**
  ```javascript
  const tokens = pm.response.json();
  pm.environment.set("aliceToken", tokens.valid.token);
  pm.environment.set("otherToken", tokens.valid_other_user.token);
  ```

This replaces `aliceToken` with the issuer's valid Alice token as well. The
other-user token may carry an unrecognized role, which grants no role-based
privileges; its signed subject is still `bob`.

### Faculty token

- **Request:** `POST {{issuerUrl}}/token`
- **Body:** Select **x-www-form-urlencoded**:
  | Key | Value |
  |---|---|
  | `sub` | `faculty-ada` |
  | `roles` | `faculty_instructor` |
- **Expect:** `200 OK`, with an `access_token`.
- **Post-response script:**
  ```javascript
  pm.environment.set("facultyToken", pm.response.json().access_token);
  ```

## 2. Create and update Alice's own post

### Create a post

- **Request:** `POST {{baseUrl}}/api/v1/discussions/posts`
- **Authorization:** Bearer Token `{{aliceToken}}`
- **Body:**
  ```json
  {
    "thread_id": 1001,
    "post_type": "discussion",
    "title": "Postman security test",
    "content": "Alice owns this test post."
  }
  ```
- **Expect:** `201 Created`, with `"author_sub": "alice"`.
- **Post-response script:**
  ```javascript
  pm.environment.set("postId", pm.response.json().post_id);
  ```

### Update the post as its owner

- **Request:** `PATCH {{baseUrl}}/api/v1/discussions/posts/{{postId}}`
- **Authorization:** Bearer Token `{{aliceToken}}`
- **Body:**
  ```json
  {
    "title": "Postman security test - updated"
  }
  ```
- **Expect:** `200 OK`; the response has the updated title and
  `"author_sub": "alice"`. This is the authorized owner update.

## 3. Confirm lower-privilege moderation is refused

- **Request:** `PATCH {{baseUrl}}/api/v1/discussions/posts/{{postId}}/moderation`
- **Authorization:** Bearer Token `{{aliceToken}}`
- **Body:**
  ```json
  {
    "mod_status": "hidden_by_moderator",
    "moderation_note": "Postman manual security check"
  }
  ```
- **Expect:** `403 Forbidden`, with a message that a moderator role is
  required. The post should not have been moderated by this request.

## 4. Hide the post and test Bob's access

### Moderate as faculty

- **Request:** `PATCH {{baseUrl}}/api/v1/discussions/posts/{{postId}}/moderation`
- **Authorization:** Bearer Token `{{facultyToken}}`
- **Body:**
  ```json
  {
    "mod_status": "hidden_by_moderator",
    "moderation_note": "Postman moderation note - private"
  }
  ```
- **Expect:** `200 OK`, with `"mod_status": "hidden_by_moderator"` and the
  moderation note returned in plaintext to the authorized faculty caller.

### Read as Bob

- **Request:** `GET {{baseUrl}}/api/v1/discussions/posts/{{postId}}`
- **Authorization:** Bearer Token `{{otherToken}}`
- **Expect:** `404 Not Found`. Bob is not the author or a moderator, and the
  post is hidden.

### Attempt to update as Bob

- **Request:** `PATCH {{baseUrl}}/api/v1/discussions/posts/{{postId}}`
- **Authorization:** Bearer Token `{{otherToken}}`
- **Body:**
  ```json
  {
    "title": "Unauthorized edit"
  }
  ```
- **Expect:** `404 Not Found`; the post must remain unchanged.

### Attempt to delete as Bob

- **Request:** `DELETE {{baseUrl}}/api/v1/discussions/posts/{{postId}}`
- **Authorization:** Bearer Token `{{otherToken}}`
- **Expect:** `404 Not Found`; the post is not deleted.

For comparison, repeat the GET as `{{aliceToken}}`: the author should receive
`200 OK` and can still see their own hidden post. Repeat as
`{{facultyToken}}`: faculty should receive `200 OK`, including the moderation
note and `"moderator_sub": "faculty-ada"`.

## 5. Verify the moderation note is encrypted in PostgreSQL

The database has no published host port. From a PowerShell terminal in
`secure_codebase`, query it through the Compose network, substituting the
numeric `postId` captured above:

```powershell
docker compose exec -T db psql -X -P pager=off -P footer=off -A -U bootstrap -d rbpdb -c 'SELECT post_id, moderation_note_enc FROM posts WHERE post_id = 123;'
```

If you changed `POSTGRES_BOOTSTRAP_USER` or `POSTGRES_DB` in `.env`, replace
`bootstrap` or `rbpdb` in the command with those values.

- **Expect:** A header and row containing `post_id` and the non-empty
  `moderation_note_enc` value. The stored value is ciphertext, not
  `Postman moderation note - private`. The `-P footer=off` option suppresses
  psql's `(1 row)` footer so the result is easier to distinguish.
- In Postman, send `GET {{baseUrl}}/api/v1/discussions/posts/{{postId}}` with
  `{{facultyToken}}`.
- **Expect:** `200 OK` with `"moderation_note": "Postman moderation note - private"`.
- Repeat the GET with `{{aliceToken}}`: the author may see the hidden post, but
  should receive `"moderation_note": null` and `"moderator_sub": null`.

Do not inspect, export, or share the configured encryption key. The database
check only needs the stored encrypted field.
