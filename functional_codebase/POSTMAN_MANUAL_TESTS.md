# Manual API Tests in Postman

This guide covers every HTTP operation currently registered by the API: health
checks, users, threads, posts, comments, and timelines.

## Before you start

- From `functional_codebase`, rebuild and start the local stack, apply the
  database migration, and populate the seed fixtures:
  ```powershell
  docker compose up -d --build
  docker compose exec app alembic upgrade head
  docker compose exec app python -m app.seed
  ```
- Confirm `GET http://localhost:8000/health/db` returns `200 OK`.
- Open Postman and create an environment with `baseUrl` set to
  `http://localhost:8000`.
- There is no authentication. The API accepts `user_id` values in request
  bodies; this is for local testing only.
- For requests with JSON bodies, select **Body → raw → JSON** and send the
  `Content-Type: application/json` header.
- The guide is grouped by resource, not strict execution order. First run the
  create requests for user, thread, post, and comment (in that dependency
  order) to populate the Postman environment IDs. Then run their list, get,
  update, report, moderation, and timeline tests. Run deletes last.

The local API's Swagger UI is available at `{{baseUrl}}/docs`.

## Health

### 1. Check API health

- **Request:** `GET {{baseUrl}}/health`
- **Expect:** `200 OK`, with `{"status":"healthy"}`.

### 2. Check database health

- **Request:** `GET {{baseUrl}}/health/db`
- **Expect:** `200 OK`, with `{"status":"healthy"}`. A `503` means the API
  cannot reach PostgreSQL.

## Users

### 3. List users

- **Request:** `GET {{baseUrl}}/api/v1/users`
- **Expect:** `200 OK`, with a `count` and a `results` array of users.
- Seeded users have valid `@example.com` email addresses, so they pass response
  validation.
- Optional filters: `role_id` and `thread_id`.

### 4. Create a user

- **Request:** `POST {{baseUrl}}/api/v1/users`
- **Body:**
  ```json
  {
    "username": "pm_{{$guid}}",
    "email": "pm_{{$guid}}@example.com",
    "display_name": "Postman Manual Test",
    "roles": ["student"]
  }
  ```
- **Expect:** `201 Created`, with a positive `user_id`.
- **Post-response script:**
  ```javascript
  pm.environment.set("userId", pm.response.json().user_id);
  ```

### 5. Get a user

- **Request:** `GET {{baseUrl}}/api/v1/users/{{userId}}`
- **Expect:** `200 OK`; the response has the saved `user_id` and the created
  profile. A nonexistent ID returns `404`.

### 6. Update a user

- **Request:** `PATCH {{baseUrl}}/api/v1/users/{{userId}}`
- **Body:**
  ```json
  {
    "display_name": "Postman Manual Test Updated",
    "roles": ["faculty_instructor"]
  }
  ```
- **Expect:** `200 OK`, with the updated display name and
  `"roles": ["faculty_instructor"]`. This confirms the API accepts and persists
  the renamed role. The assigned user can also create announcements and use
  explicit post restriction overrides below.

### 7. Soft-delete a user

- **Request:** `DELETE {{baseUrl}}/api/v1/users/{{userId}}`
- Run this near the end, after using this user for thread, post, and comment
  tests.
- **Expect:** `204 No Content` and an empty response body. The user is
  soft-deleted; `GET /api/v1/users/{{userId}}` still returns the user with a
  non-null `deleted_at`.

## Threads

### 8. List threads

- **Request:** `GET {{baseUrl}}/api/v1/discussions/threads?thread_type=lab&user_id={{userId}}`
- **Expect:** `200 OK`, with a `count` and `results` array. After creating the
  lab below, it should include that thread.
- Other supported filters: `restriction_level`, `tag_id`, and
  `parent_thread_id`.

### 9. Create a thread

- **Request:** `POST {{baseUrl}}/api/v1/discussions/threads`
- **Body:**
  ```json
  {
    "thread_type": "lab",
    "user_id": {{userId}},
    "name": "Postman Lab {{$guid}}",
    "description": "Manual API test thread.",
    "restriction_level": "open",
    "tags": ["postman-manual"]
  }
  ```
- **Expect:** `201 Created`, with a `thread_id`.
- **Post-response script:**
  ```javascript
  pm.environment.set("threadId", pm.response.json().thread_id);
  ```
- `thread_type` can also be `course` or `project`. Those thread types can
  include `parent_thread_id`; courses require a lab parent, and projects
  require a course parent.

### 10. Get a thread

- **Request:** `GET {{baseUrl}}/api/v1/discussions/threads/{{threadId}}`
- **Expect:** `200 OK`, with the thread's name, type, restriction, and tags. A
  nonexistent ID returns `404`.

### 11. Update a thread

- **Request:** `PATCH {{baseUrl}}/api/v1/discussions/threads/{{threadId}}`
- **Body:**
  ```json
  {
    "description": "Updated by the Postman manual test.",
    "tags": ["postman-manual", "updated"]
  }
  ```
- **Expect:** `200 OK`, with the updated description and tags.

### 12. Delete a thread

- **Request:** `DELETE {{baseUrl}}/api/v1/discussions/threads/{{threadId}}`
- Run after the post and timeline tests; deleting a thread also deletes its
  dependent records.
- **Expect:** `204 No Content` and an empty response body. A second delete
  returns `404`.

## Posts

### 13. List posts

- **Request:**
  `GET {{baseUrl}}/api/v1/discussions/posts?keyword=Postman&thread_id={{threadId}}&user_id={{userId}}&post_type=announcement&mod_status=active`
- **Expect:** `200 OK`; after creating the post below, `results` includes it.
- Other supported filters: `tag_id`.

### 14. Create a post

- **Request:** `POST {{baseUrl}}/api/v1/discussions/posts`
- **Body:**
  ```json
  {
    "post_type": "announcement",
    "user_id": {{userId}},
    "thread_id": {{threadId}},
    "title": "Postman Manual Test Announcement",
    "content": "An announcement created by a faculty_instructor from Postman.",
    "restriction_level": "restricted",
    "tags": ["postman-manual"]
  }
  ```
- **Expect:** `201 Created`, with a `post_id`, `mod_status` of `active`, and
  the created tag and a `restriction_level` of `restricted`. This verifies the
  `faculty_instructor` role permits announcements and explicit restriction
  overrides.
- **Post-response script:**
  ```javascript
  pm.environment.set("postId", pm.response.json().post_id);
  ```
- `post_type` may be `discussion` or `announcement`. Announcements and
  explicit restriction overrides require a `faculty_instructor` or admin user.

### 15. Get a post

- **Request:** `GET {{baseUrl}}/api/v1/discussions/posts/{{postId}}`
- **Expect:** `200 OK`, with the post and its tags. A nonexistent ID returns
  `404`.

### 16. Update a post

- **Request:** `PATCH {{baseUrl}}/api/v1/discussions/posts/{{postId}}`
- **Body:**
  ```json
  {
    "content": "Updated discussion text from Postman."
  }
  ```
- **Expect:** `200 OK`, with the updated content and a changed `updated_at`.
- A student can update the title or content. Changing the restriction level
  requires the post author to have the `faculty_instructor` or admin role.

### 17. Report a post

- **Request:** `PATCH {{baseUrl}}/api/v1/discussions/posts/{{postId}}/report`
- **Body:** none.
- **Expect:** `200 OK`, with `post_id` and `mod_status: "reported"`.

### 18. Moderate a post

- **Request:** `PATCH {{baseUrl}}/api/v1/discussions/posts/{{postId}}/moderation`
- **Body:**
  ```json
  {
    "mod_status": "hidden_by_moderator"
  }
  ```
- **Expect:** `200 OK`, with `mod_status: "hidden_by_moderator"`. Allowed
  values are `active`, `reported`, and `hidden_by_moderator`.

### 19. Delete a post

- **Request:** `DELETE {{baseUrl}}/api/v1/discussions/posts/{{postId}}`
- Run after comment and timeline tests; deleting the post also deletes its
  comments.
- **Expect:** `204 No Content` and an empty response body. A subsequent GET
  returns `404`.

## Comments

### 20. List comments

- **Request:** `GET {{baseUrl}}/api/v1/discussions/posts/{{postId}}/comments?keyword=Postman&user_id={{userId}}&mod_status=active`
- First create the comment below so its content includes “Postman”; the
  creation body already includes it.
- **Expect:** `200 OK`, with `count` and a matching `results` array.
- **Text export:** repeat the request with `?format=txt`. Expect `200 OK`,
  `text/plain` content, and a downloadable `comments.txt` response.

### 21. Create a comment

- **Request:** `POST {{baseUrl}}/api/v1/discussions/posts/{{postId}}/comments`
- **Body:**
  ```json
  {
    "user_id": {{userId}},
    "content": "A comment created from Postman."
  }
  ```
- **Expect:** `201 Created`, with a `comment_id` and the associated `post_id`.
- **Post-response script:**
  ```javascript
  pm.environment.set("commentId", pm.response.json().comment_id);
  ```
- To test a reply, include `"p_comment_id": {{commentId}}` using another
  comment on the same post.

### 22. Get a comment

- **Request:**
  `GET {{baseUrl}}/api/v1/discussions/posts/{{postId}}/comments/{{commentId}}`
- **Expect:** `200 OK`, with the comment and its parent ID. A comment that
  does not belong to this post returns `404`.

### 23. Update a comment

- **Request:**
  `PATCH {{baseUrl}}/api/v1/discussions/posts/{{postId}}/comments/{{commentId}}`
- **Body:**
  ```json
  {
    "content": "Updated Postman comment."
  }
  ```
- **Expect:** `200 OK`, with the updated content.

### 24. Report a comment

- **Request:**
  `PATCH {{baseUrl}}/api/v1/discussions/posts/{{postId}}/comments/{{commentId}}/report`
- **Body:** none.
- **Expect:** `200 OK`, with `comment_id` and `mod_status: "reported"`.

### 25. Moderate a comment

- **Request:**
  `PATCH {{baseUrl}}/api/v1/discussions/posts/{{postId}}/comments/{{commentId}}/moderation`
- **Body:**
  ```json
  {
    "mod_status": "hidden_by_moderator"
  }
  ```
- **Expect:** `200 OK`, with `mod_status: "hidden_by_moderator"`. Allowed
  values are `active`, `reported`, and `hidden_by_moderator`.

### 26. Delete a comment

- **Request:**
  `DELETE {{baseUrl}}/api/v1/discussions/posts/{{postId}}/comments/{{commentId}}`
- Run after the comment get, update, report, and moderation tests.
- **Expect:** `204 No Content` and an empty response body. A subsequent GET
  returns `404`.

## Timeline

### 27. Get a thread timeline

- **Request:**
  `GET {{baseUrl}}/api/v1/discussions/scopes/lab/{{threadId}}/timeline`
- Run after creating the post and before deleting it.
- **Expect:** `200 OK`, with the thread's posts ordered from oldest to newest.
  The new Postman post should be included.
- A valid thread ID with a mismatched type returns `404`; an unsupported type
  returns `422`.

## Cleanup and notes

Run the destructive tests last: delete the comment, then the post, then the
thread, and finally the user. Post, thread, and user IDs are stored in the
selected Postman environment; clear or replace these variables before starting
another run. Created users and content persist in the local database until
deleted.

For exact request schemas and response examples, open `{{baseUrl}}/docs` or
`{{baseUrl}}/openapi.json`.
