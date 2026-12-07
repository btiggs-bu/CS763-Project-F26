import json
import os
import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from sqlalchemy import select

from app import security
from app.models import Comment, Post
from app.security import decrypt_moderation_note
from tests.conftest import PRIVATE_KEY, StaticJwksClient


def test_missing_token_is_rejected(api_context):
    client, _ = api_context
    response = client.get("/api/v1/discussions/posts")
    assert response.status_code == 401


def test_database_schema_has_no_user_or_role_tables():
    from app.database import Base

    assert set(Base.metadata.tables) == {"posts", "comments"}


def test_unknown_roles_do_not_grant_privileges_and_malformed_roles_fail(
    api_context,
    monkeypatch,
    token_helpers,
):
    client, _ = api_context
    if os.getenv("TOKEN_ISSUER_URL"):
        unknown_role_token = token_helpers["provider_token"]("alice", ["user"])
    else:
        unknown_role_token = token_helpers["build_token"](roles=["user"])
    assert client.get(
        "/api/v1/discussions/posts",
        headers={"Authorization": f"Bearer {unknown_role_token}"},
    ).status_code == 200
    assert client.post(
        "/api/v1/discussions/posts",
        headers={"Authorization": f"Bearer {unknown_role_token}"},
        json={
            "thread_id": 3001,
            "post_type": "announcement",
            "title": "No authority",
            "content": "Unknown role cannot create this",
        },
    ).status_code == 403
    if os.getenv("TOKEN_ISSUER_URL"):
        monkeypatch.setattr(
            security,
            "get_jwks_client",
            lambda: StaticJwksClient(PRIVATE_KEY.public_key()),
        )
    malformed_roles = token_helpers["build_token"](roles="student")
    assert client.get(
        "/api/v1/discussions/posts",
        headers={"Authorization": f"Bearer {malformed_roles}"},
    ).status_code == 401


def test_asymmetric_algorithms_and_required_claims(api_context, monkeypatch, token_helpers):
    client, _ = api_context
    build_token = token_helpers["build_token"]

    for token in (
        build_token(exp=int(time.time()) - 10),
        build_token(iss="https://wrong.example"),
        build_token(aud="wrong-audience"),
        build_token().rsplit(".", 1)[0] + ".invalid",
        jwt.encode(
            {
                "iss": os.environ["JWT_ISSUER"],
                "sub": "alice",
                "aud": os.environ["JWT_AUDIENCE"],
                "iat": int(time.time()),
                "nbf": int(time.time()) - 1,
                "exp": int(time.time()) + 60,
                "jti": "none",
                "roles": ["student"],
            },
            "",
            algorithm="none",
            headers={"kid": "test-key"},
        ),
    ):
        assert client.get(
            "/api/v1/discussions/posts",
            headers={"Authorization": f"Bearer {token}"},
        ).status_code == 401

    confused = jwt.encode(
        {
            "iss": os.environ["JWT_ISSUER"],
            "sub": "alice",
            "aud": os.environ["JWT_AUDIENCE"],
            "iat": int(time.time()),
            "nbf": int(time.time()) - 1,
            "exp": int(time.time()) + 60,
            "jti": "hs256",
            "roles": ["student"],
        },
        "not-a-public-key",
        algorithm="HS256",
        headers={"kid": "test-key"},
    )
    assert client.get(
        "/api/v1/discussions/posts",
        headers={"Authorization": f"Bearer {confused}"},
    ).status_code == 401

    ec_key = ec.generate_private_key(ec.SECP256R1())
    monkeypatch.setattr(
        security,
        "get_jwks_client",
        lambda: StaticJwksClient(ec_key.public_key()),
    )
    es_token = jwt.encode(
        {
            "iss": os.environ["JWT_ISSUER"],
            "sub": "alice",
            "aud": os.environ["JWT_AUDIENCE"],
            "iat": int(time.time()),
            "nbf": int(time.time()) - 1,
            "exp": int(time.time()) + 60,
            "jti": "es256",
            "roles": ["student"],
        },
        ec_key,
        algorithm="ES256",
        headers={"kid": "test-key"},
    )
    assert client.get(
        "/api/v1/discussions/posts",
        headers={"Authorization": f"Bearer {es_token}"},
    ).status_code == 200


def test_owner_is_taken_from_token_and_updates_are_row_scoped(api_context, token_helpers):
    client, _ = api_context
    created = client.post(
        "/api/v1/discussions/posts",
        headers=token_helpers["auth"]("alice"),
        json={
            "thread_id": 1001,
            "post_type": "discussion",
            "title": "Row authorization",
            "content": "Only Alice owns this row.",
            "author_sub": "bob",
            "user_id": 45,
        },
    )
    assert created.status_code == 422

    created = client.post(
        "/api/v1/discussions/posts",
        headers=token_helpers["auth"]("alice"),
        json={
            "thread_id": 1001,
            "post_type": "discussion",
            "title": "Row authorization",
            "content": "Only Alice owns this row.",
        },
    )
    assert created.status_code == 201
    post_id = created.json()["post_id"]
    assert created.json()["author_sub"] == "alice"

    assert client.get(
        f"/api/v1/discussions/posts/{post_id}",
        headers=token_helpers["auth"]("bob"),
    ).status_code == 200
    assert client.patch(
        f"/api/v1/discussions/posts/{post_id}",
        headers=token_helpers["auth"]("bob"),
        json={"title": "not mine"},
    ).status_code == 404
    assert client.delete(
        f"/api/v1/discussions/posts/{post_id}",
        headers=token_helpers["auth"]("bob"),
    ).status_code == 404
    assert client.patch(
        f"/api/v1/discussions/posts/{post_id}",
        headers=token_helpers["auth"]("alice"),
        json={"title": "edited"},
    ).status_code == 200

    outsider = client.post(
        "/api/v1/discussions/posts",
        headers=token_helpers["auth"]("charlie"),
        json={
            "thread_id": 1001,
            "post_type": "discussion",
            "title": "No membership",
            "content": "Should not be admitted to a restricted course.",
        },
    )
    assert outsider.status_code == 404
    if not os.getenv("TOKEN_ISSUER_URL"):
        claim_based_membership = token_helpers["build_token"](
            sub="charlie",
            roles=["student"],
            course_memberships=[1001],
            lab_memberships=[2001],
        )
        assert client.post(
            "/api/v1/discussions/posts",
            headers={"Authorization": f"Bearer {claim_based_membership}"},
            json={
                "thread_id": 1001,
                "post_type": "discussion",
                "title": "Claims cannot grant membership",
                "content": "The local map controls access.",
            },
        ).status_code == 404


def test_comment_crud_enforces_owner_and_parent_scope(api_context, token_helpers):
    client, _ = api_context
    post = client.post(
        "/api/v1/discussions/posts",
        headers=token_helpers["auth"]("alice"),
        json={
            "thread_id": 1001,
            "post_type": "discussion",
            "title": "Comments",
            "content": "Post body",
        },
    ).json()
    path = f"/api/v1/discussions/posts/{post['post_id']}/comments"
    comment = client.post(
        path,
        headers=token_helpers["auth"]("alice"),
        json={"content": "Alice's comment", "author_handle": "alice-commenter"},
    )
    assert comment.status_code == 201
    comment_id = comment.json()["comment_id"]
    assert client.get(
        path,
        headers=token_helpers["auth"]("alice"),
        params={"keyword": "alice-commenter"},
    ).json()["count"] == 1
    assert client.get(
        path,
        headers=token_helpers["auth"]("alice"),
        params={"author_handle": "alice-commenter"},
    ).json()["count"] == 1

    assert client.patch(
        f"{path}/{comment_id}",
        headers=token_helpers["auth"]("bob"),
        json={"content": "Bob changes Alice's comment"},
    ).status_code == 404
    assert client.patch(
        f"{path}/{comment_id}",
        headers=token_helpers["auth"]("alice"),
        json={"content": "Updated"},
    ).status_code == 200
    assert client.post(
        path,
        headers=token_helpers["auth"]("alice"),
        json={"content": "Bad parent", "p_comment_id": 987654},
    ).status_code == 422
    child = client.post(
        path,
        headers=token_helpers["auth"]("alice"),
        json={"content": "Child", "p_comment_id": comment_id},
    ).json()
    grandchild = client.post(
        path,
        headers=token_helpers["auth"]("alice"),
        json={"content": "Grandchild", "p_comment_id": child["comment_id"]},
    ).json()
    assert client.delete(
        f"{path}/{comment_id}",
        headers=token_helpers["auth"]("bob"),
    ).status_code == 404
    assert client.delete(
        f"{path}/{comment_id}",
        headers=token_helpers["auth"]("alice"),
    ).status_code == 204
    assert client.get(
        f"{path}/{grandchild['comment_id']}",
        headers=token_helpers["auth"]("alice"),
    ).status_code == 404


def test_announcements_and_moderation_require_faculty(api_context, token_helpers):
    client, _ = api_context
    payload = {
        "thread_id": 1001,
        "post_type": "announcement",
        "title": "Faculty notice",
        "content": "Notice text",
    }
    assert client.post(
        "/api/v1/discussions/posts",
        headers=token_helpers["auth"]("alice"),
        json=payload,
    ).status_code == 403
    response = client.post(
        "/api/v1/discussions/posts",
        headers=token_helpers["auth"]("faculty-ada", ["faculty_instructor"]),
        json=payload,
    )
    assert response.status_code == 201
    post_id = response.json()["post_id"]
    assert client.patch(
        f"/api/v1/discussions/posts/{post_id}/moderation",
        headers=token_helpers["auth"]("alice"),
        json={"mod_status": "hidden_by_moderator", "moderation_note": "Policy review"},
    ).status_code == 403


def test_hidden_content_lists_and_encrypted_moderation_notes(api_context, token_helpers):
    client, factory = api_context
    post_response = client.post(
        "/api/v1/discussions/posts",
        headers=token_helpers["auth"]("alice"),
        json={
            "thread_id": 1001,
            "post_type": "discussion",
            "title": "Visible parent for hidden comment",
            "content": "Parent content stays visible",
            "author_handle": "alice-handle",
        },
    )
    post_id = post_response.json()["post_id"]
    comment_path = f"/api/v1/discussions/posts/{post_id}/comments"
    comment_response = client.post(
        comment_path,
        headers=token_helpers["auth"]("alice"),
        json={"content": "A comment that will be hidden"},
    )
    comment_id = comment_response.json()["comment_id"]

    moderator = token_helpers["auth"]("faculty-ada", ["faculty_instructor"])
    post_note = "Private faculty assessment for the post"
    comment_note = "Private faculty assessment for the comment"
    assert client.patch(
        f"{comment_path}/{comment_id}/moderation",
        headers=moderator,
        json={"mod_status": "hidden_by_moderator", "moderation_note": comment_note},
    ).status_code == 200

    assert client.get(
        comment_path,
        headers=token_helpers["auth"]("bob"),
    ).json()["count"] == 0
    assert client.get(
        f"{comment_path}?format=txt",
        headers=token_helpers["auth"]("bob"),
    ).text == ""
    author_comment = client.get(
        f"{comment_path}/{comment_id}",
        headers=token_helpers["auth"]("alice"),
    ).json()
    assert author_comment["moderation_note"] is None
    staff_comment = client.get(
        f"{comment_path}/{comment_id}",
        headers=moderator,
    ).json()
    assert staff_comment["moderation_note"] == comment_note

    hidden_post = client.post(
        "/api/v1/discussions/posts",
        headers=token_helpers["auth"]("alice"),
        json={
            "thread_id": 1001,
            "post_type": "discussion",
            "title": "Moderated entry",
            "content": "Sensitive case details",
            "author_handle": "alice-handle",
        },
    ).json()
    hidden_post_id = hidden_post["post_id"]
    post_note = "Private faculty assessment for the post"
    assert client.patch(
        f"/api/v1/discussions/posts/{hidden_post_id}/moderation",
        headers=moderator,
        json={"mod_status": "hidden_by_moderator", "moderation_note": post_note},
    ).status_code == 200

    assert client.get(
        f"/api/v1/discussions/posts/{hidden_post_id}",
        headers=token_helpers["auth"]("bob"),
    ).status_code == 404
    assert client.get(
        "/api/v1/discussions/posts",
        headers=token_helpers["auth"]("bob"),
        params={"keyword": "Moderated entry"},
    ).json()["count"] == 0
    assert client.get(
        "/api/v1/discussions/scopes/course/1001/timeline",
        headers=token_helpers["auth"]("bob"),
    ).json()["count"] == 1

    author_read = client.get(
        f"/api/v1/discussions/posts/{hidden_post_id}",
        headers=token_helpers["auth"]("alice"),
    ).json()
    assert author_read["mod_status"] == "hidden_by_moderator"
    assert author_read["moderation_note"] is None
    assert author_read["moderator_sub"] is None
    staff_read = client.get(
        f"/api/v1/discussions/posts/{hidden_post_id}",
        headers=moderator,
    ).json()
    assert staff_read["moderation_note"] == post_note
    assert staff_read["moderator_sub"] == "faculty-ada"
    with factory() as session:
        stored_post = session.get(Post, hidden_post_id)
        stored_comment = session.get(Comment, comment_id)
        assert stored_post is not None and stored_post.moderation_note_enc != post_note
        assert stored_comment is not None and stored_comment.moderation_note_enc != comment_note
        assert decrypt_moderation_note(stored_post.moderation_note_enc) == post_note
        assert decrypt_moderation_note(stored_comment.moderation_note_enc) == comment_note
        assert post_note not in stored_post.moderation_note_enc
        assert comment_note not in stored_comment.moderation_note_enc


def test_search_pagination_and_input_validation(api_context, token_helpers):
    client, _ = api_context
    for number in range(3):
        response = client.post(
            "/api/v1/discussions/posts",
            headers=token_helpers["auth"]("alice"),
            json={
                "thread_id": 3001,
                "post_type": "discussion",
                "title": f"Keyword result {number}",
                "content": "searchable body",
                "author_handle": "researcher-alice",
                "tags": ["security"],
            },
        )
        assert response.status_code == 201
    page = client.get(
        "/api/v1/discussions/posts",
        headers=token_helpers["auth"]("bob"),
        params={"keyword": "Keyword", "page_size": 2, "offset": 1},
    )
    assert page.status_code == 200
    assert page.json()["count"] == 3
    assert len(page.json()["results"]) == 2
    assert client.get(
        "/api/v1/discussions/posts",
        headers=token_helpers["auth"]("bob"),
        params={"author_handle": "researcher-alice", "page_size": 1},
    ).json()["count"] == 3
    assert client.get(
        "/api/v1/discussions/posts",
        headers=token_helpers["auth"]("bob"),
        params={"page_size": 101},
    ).status_code == 422
    assert client.post(
        "/api/v1/discussions/posts",
        headers=token_helpers["auth"]("alice"),
        json={
            "thread_id": 3001,
            "post_type": "discussion",
            "title": "Bad scope",
            "content": "invalid",
            "tags": ["same", "same"],
        },
    ).status_code == 422


def test_moderation_note_authentication_is_authenticated_encryption(api_context, token_helpers):
    client, _ = api_context
    response = client.post(
        "/api/v1/discussions/posts",
        headers=token_helpers["auth"]("alice"),
        json={
            "thread_id": 1001,
            "post_type": "discussion",
            "title": "Crypto test",
            "content": "Content",
        },
    )
    post_id = response.json()["post_id"]
    staff_headers = token_helpers["auth"]("faculty-ada", ["faculty_instructor"])
    client.patch(
        f"/api/v1/discussions/posts/{post_id}/moderation",
        headers=staff_headers,
        json={"mod_status": "reported", "moderation_note": "Do not alter"},
    )
    with api_context[1]() as session:
        post = session.scalar(select(Post).where(Post.post_id == post_id))
        post.moderation_note_enc = post.moderation_note_enc[:-3] + "abc"
        session.commit()
    corrupted = client.get(
        f"/api/v1/discussions/posts/{post_id}",
        headers=staff_headers,
    )
    assert corrupted.status_code == 500


def test_moderation_note_encryption_uses_fresh_nonces():
    first = security.encrypt_moderation_note("same note")
    second = security.encrypt_moderation_note("same note")
    assert first != second
    assert decrypt_moderation_note(first) == "same note"
    assert decrypt_moderation_note(second) == "same note"


@pytest.mark.skipif(not os.getenv("TOKEN_ISSUER_URL"), reason="integration test runs in Compose")
def test_mock_issuer_negative_tokens_are_rejected(api_context, token_helpers):
    from urllib.request import urlopen

    client, _ = api_context
    with urlopen(f"{os.environ['TOKEN_ISSUER_URL'].rstrip('/')}/negative?sub=alice&other_sub=bob", timeout=5) as response:
        negatives = json.loads(response.read())
    valid_token = negatives["valid"]["token"]
    assert client.get(
        "/api/v1/discussions/posts",
        headers={"Authorization": f"Bearer {valid_token}"},
    ).status_code == 200
    array_audience_token = negatives["valid_aud_array"]["token"]
    assert client.get(
        "/api/v1/discussions/posts",
        headers={"Authorization": f"Bearer {array_audience_token}"},
    ).status_code == 200
    owned = client.post(
        "/api/v1/discussions/posts",
        headers={"Authorization": f"Bearer {token_helpers['provider_token']('alice', ['student'])}"},
        json={
            "thread_id": 1001,
            "post_type": "discussion",
            "title": "Issuer row ownership",
            "content": "Owned by Alice",
        },
    )
    assert owned.status_code == 201
    other_user_token = negatives["valid_other_user"]["token"]
    assert client.patch(
        f"/api/v1/discussions/posts/{owned.json()['post_id']}",
        headers={"Authorization": f"Bearer {other_user_token}"},
        json={"title": "Bob must not update this"},
    ).status_code == 404
    for label, item in negatives.items():
        if item.get("expect") == "reject":
            result = client.get(
                "/api/v1/discussions/posts",
                headers={"Authorization": f"Bearer {item['token']}"},
            )
            assert result.status_code == 401, f"{label} returned {result.status_code}"
