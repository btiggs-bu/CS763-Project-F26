# Tool: GitHub Copilot
# AI Contribution: 100%
# Verification: tests/test_security.py

import json
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Response
from fastapi.responses import PlainTextResponse
from sqlalchemy import and_, delete, func, or_, select
from sqlalchemy.orm import Session

from app.database import Base, engine, get_db
from app.mock_data import THREADS
from app.models import Comment, Post, utc_now
from app.schemas import (
    CommentCreate,
    CommentList,
    CommentRead,
    CommentUpdate,
    ModerationUpdate,
    PostCreate,
    PostList,
    PostRead,
    PostUpdate,
)
from app.security import (
    Principal,
    current_principal,
    decrypt_moderation_note,
    encrypt_moderation_note,
    validate_encryption_key,
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    validate_encryption_key()
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Secure Research Blog & Project Discussion Board",
    version="1.0.0",
    lifespan=lifespan,
)
Caller = Annotated[Principal, Depends(current_principal)]
Database = Annotated[Session, Depends(get_db)]


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}


def _is_staff(caller: Principal) -> bool:
    return caller.is_moderator


def _level_access(level: str, thread_id: int, caller: Principal) -> bool:
    thread = THREADS.get(thread_id)
    if thread is None:
        return False
    if level == "open":
        return True
    if level == "closed":
        return caller.is_moderator
    if level == "restricted":
        members = thread["members"] | thread["instructors"]
        return caller.is_moderator or caller.sub in members
    return False


def _post_level(post: Post) -> str:
    return str(THREADS[post.thread_id]["restriction"]) if post.restriction_level == "inherited" else post.restriction_level


def _visible_status_clause(model: type[Post] | type[Comment], caller: Principal):
    if caller.is_moderator:
        return True
    return or_(
        model.mod_status != "hidden_by_moderator",
        model.author_sub == caller.sub,
    )


def _post_access_clause(caller: Principal):
    by_thread = []
    for thread_id, thread in THREADS.items():
        for post_level in ("inherited", "open", "restricted", "closed"):
            effective_level = thread["restriction"] if post_level == "inherited" else post_level
            if _level_access(str(effective_level), thread_id, caller):
                by_thread.append(
                    and_(
                        Post.thread_id == thread_id,
                        Post.restriction_level == post_level,
                    )
                )
    return or_(*by_thread) if by_thread else False


def _can_read_post(post: Post, caller: Principal) -> bool:
    return (
        _level_access(_post_level(post), post.thread_id, caller)
        and (
            post.mod_status != "hidden_by_moderator"
            or post.author_sub == caller.sub
            or caller.is_moderator
        )
    )


def _require_post(post_id: int, db: Session, caller: Principal) -> Post:
    post = db.get(Post, post_id)
    if post is None or not _can_read_post(post, caller):
        raise HTTPException(status_code=404, detail="Post not found")
    return post


def _require_comment(post_id: int, comment_id: int, db: Session, caller: Principal) -> Comment:
    _require_post(post_id, db, caller)
    comment = db.scalar(
        select(Comment).where(
            Comment.post_id == post_id,
            Comment.comment_id == comment_id,
        )
    )
    if comment is None or (
        comment.mod_status == "hidden_by_moderator"
        and comment.author_sub != caller.sub
        and not caller.is_moderator
    ):
        raise HTTPException(status_code=404, detail="Comment not found")
    return comment


def _require_owner_or_admin(owner_sub: str, caller: Principal) -> None:
    if owner_sub != caller.sub and not caller.is_admin:
        raise HTTPException(status_code=404, detail="Record not found")


def _post_data(post: Post, caller: Principal) -> dict[str, object]:
    return {
        "post_id": post.post_id,
        "thread_id": post.thread_id,
        "post_type": post.post_type,
        "author_sub": post.author_sub,
        "author_handle": post.author_handle,
        "title": post.title,
        "content": post.content,
        "tags": json.loads(post.tags_json),
        "restriction_level": post.restriction_level,
        "mod_status": post.mod_status,
        "moderation_note": (
            decrypt_moderation_note(post.moderation_note_enc)
            if caller.is_moderator and post.moderation_note_enc
            else None
        ),
        "moderator_sub": post.moderator_sub if caller.is_moderator else None,
        "created_at": post.created_at,
        "updated_at": post.updated_at,
    }


def _comment_data(comment: Comment, caller: Principal) -> dict[str, object]:
    return {
        "comment_id": comment.comment_id,
        "post_id": comment.post_id,
        "p_comment_id": comment.p_comment_id,
        "author_sub": comment.author_sub,
        "author_handle": comment.author_handle,
        "content": comment.content,
        "mod_status": comment.mod_status,
        "moderation_note": (
            decrypt_moderation_note(comment.moderation_note_enc)
            if caller.is_moderator and comment.moderation_note_enc
            else None
        ),
        "moderator_sub": comment.moderator_sub if caller.is_moderator else None,
        "created_at": comment.created_at,
        "updated_at": comment.updated_at,
    }


def _bounded_list(page_size: int, offset: int) -> None:
    if page_size < 1 or page_size > 100 or offset < 0 or offset > 1_000_000:
        raise HTTPException(status_code=422, detail="Invalid pagination parameters")


@app.get("/api/v1/discussions/posts", response_model=PostList, tags=["posts"])
def list_posts(
    caller: Caller,
    db: Database,
    keyword: Annotated[str | None, Query(max_length=100)] = None,
    thread_id: Annotated[int | None, Query(gt=0)] = None,
    author_sub: Annotated[str | None, Query(max_length=200)] = None,
    author_handle: Annotated[str | None, Query(max_length=80)] = None,
    post_type: Literal["discussion", "announcement"] | None = None,
    tag: Annotated[str | None, Query(min_length=1, max_length=40)] = None,
    mod_status: Literal["active", "reported", "hidden_by_moderator"] | None = None,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=1_000_000)] = 0,
) -> PostList:
    filters = [_post_access_clause(caller), _visible_status_clause(Post, caller)]
    if keyword:
        term = f"%{keyword}%"
        filters.append(or_(Post.title.ilike(term), Post.content.ilike(term), Post.tags_json.ilike(term), Post.author_handle.ilike(term)))
    if thread_id is not None:
        filters.append(Post.thread_id == thread_id)
    if author_sub:
        filters.append(Post.author_sub == author_sub)
    if author_handle:
        filters.append(Post.author_handle.ilike(f"%{author_handle}%"))
    if post_type:
        filters.append(Post.post_type == post_type)
    if tag:
        filters.append(Post.tags_json.ilike(f'%"{tag}"%'))
    if mod_status:
        filters.append(Post.mod_status == mod_status)
    count = db.scalar(select(func.count(Post.post_id)).where(*filters)) or 0
    rows = db.scalars(
        select(Post)
        .where(*filters)
        .order_by(Post.created_at.desc(), Post.post_id.desc())
        .limit(page_size)
        .offset(offset)
    ).all()
    return PostList(count=count, results=[PostRead.model_validate(_post_data(row, caller)) for row in rows])


@app.post("/api/v1/discussions/posts", response_model=PostRead, status_code=201, tags=["posts"])
def create_post(payload: PostCreate, caller: Caller, db: Database) -> PostRead:
    thread = THREADS.get(payload.thread_id)
    if thread is None:
        raise HTTPException(status_code=422, detail="Unknown course, lab, or project scope")
    if payload.post_type == "announcement" and not caller.is_moderator:
        raise HTTPException(status_code=403, detail="Only faculty instructors or admins may create announcements")
    if payload.restriction_level != "inherited" and not caller.is_moderator:
        raise HTTPException(status_code=403, detail="Only faculty instructors or admins may set restrictions")
    level = str(thread["restriction"]) if payload.restriction_level == "inherited" else payload.restriction_level
    if not _level_access(level, payload.thread_id, caller):
        raise HTTPException(status_code=404, detail="Scope not found")
    now = utc_now()
    post = Post(
        thread_id=payload.thread_id,
        post_type=payload.post_type,
        author_sub=caller.sub,
        author_handle=payload.author_handle or caller.sub,
        title=payload.title,
        content=payload.content,
        tags_json=json.dumps(payload.tags),
        restriction_level=payload.restriction_level,
        mod_status="active",
        created_at=now,
        updated_at=now,
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return PostRead.model_validate(_post_data(post, caller))


@app.get("/api/v1/discussions/posts/{post_id}", response_model=PostRead, tags=["posts"])
def get_post(post_id: int, caller: Caller, db: Database) -> PostRead:
    return PostRead.model_validate(_post_data(_require_post(post_id, db, caller), caller))


@app.patch("/api/v1/discussions/posts/{post_id}", response_model=PostRead, tags=["posts"])
def update_post(post_id: int, payload: PostUpdate, caller: Caller, db: Database) -> PostRead:
    post = _require_post(post_id, db, caller)
    _require_owner_or_admin(post.author_sub, caller)
    changes = payload.model_dump(exclude_unset=True)
    if "restriction_level" in changes and not caller.is_moderator:
        raise HTTPException(status_code=403, detail="Only faculty instructors or admins may set restrictions")
    if "tags" in changes:
        post.tags_json = json.dumps(changes.pop("tags"))
    for field, value in changes.items():
        setattr(post, field, value)
    post.updated_at = utc_now()
    db.commit()
    db.refresh(post)
    return PostRead.model_validate(_post_data(post, caller))


@app.delete("/api/v1/discussions/posts/{post_id}", status_code=204, tags=["posts"])
def delete_post(post_id: int, caller: Caller, db: Database) -> Response:
    post = _require_post(post_id, db, caller)
    _require_owner_or_admin(post.author_sub, caller)
    db.execute(delete(Comment).where(Comment.post_id == post_id))
    db.delete(post)
    db.commit()
    return Response(status_code=204)


@app.patch("/api/v1/discussions/posts/{post_id}/moderation", response_model=PostRead, tags=["posts"])
def moderate_post(post_id: int, payload: ModerationUpdate, caller: Caller, db: Database) -> PostRead:
    if not caller.is_moderator:
        raise HTTPException(status_code=403, detail="Moderator role required")
    post = db.get(Post, post_id)
    if post is None:
        raise HTTPException(status_code=404, detail="Post not found")
    post.mod_status = payload.mod_status
    post.moderation_note_enc = encrypt_moderation_note(payload.moderation_note)
    post.moderator_sub = caller.sub
    post.updated_at = utc_now()
    db.commit()
    db.refresh(post)
    return PostRead.model_validate(_post_data(post, caller))


@app.get(
    "/api/v1/discussions/scopes/{thread_type}/{thread_id}/timeline",
    response_model=PostList,
    tags=["timeline"],
)
def get_timeline(
    thread_type: Literal["course", "lab", "project"],
    thread_id: int,
    caller: Caller,
    db: Database,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=1_000_000)] = 0,
) -> PostList:
    _bounded_list(page_size, offset)
    thread = THREADS.get(thread_id)
    if thread is None or thread["type"] != thread_type:
        raise HTTPException(status_code=404, detail="Scope not found")
    if not _level_access(str(thread["restriction"]), thread_id, caller):
        raise HTTPException(status_code=404, detail="Scope not found")
    return list_posts(caller, db, thread_id=thread_id, page_size=page_size, offset=offset)


@app.get(
    "/api/v1/discussions/posts/{post_id}/comments",
    response_model=CommentList,
    tags=["comments"],
)
def list_comments(
    post_id: int,
    caller: Caller,
    db: Database,
    keyword: Annotated[str | None, Query(max_length=100)] = None,
    author_sub: Annotated[str | None, Query(max_length=200)] = None,
    author_handle: Annotated[str | None, Query(max_length=80)] = None,
    format: Literal["json", "txt"] = "json",
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=1_000_000)] = 0,
) -> CommentList | PlainTextResponse:
    post = _require_post(post_id, db, caller)
    filters = [
        Comment.post_id == post.post_id,
        _visible_status_clause(Comment, caller),
    ]
    if keyword:
        term = f"%{keyword}%"
        filters.append(or_(Comment.content.ilike(term), Comment.author_handle.ilike(term)))
    if author_sub:
        filters.append(Comment.author_sub == author_sub)
    if author_handle:
        filters.append(Comment.author_handle.ilike(f"%{author_handle}%"))
    count = db.scalar(select(func.count(Comment.comment_id)).where(*filters)) or 0
    rows = db.scalars(
        select(Comment)
        .where(*filters)
        .order_by(Comment.created_at, Comment.comment_id)
        .limit(page_size)
        .offset(offset)
    ).all()
    result = [CommentRead.model_validate(_comment_data(row, caller)) for row in rows]
    if format == "txt":
        body = "\n\n".join(
            f"Comment {item.comment_id} | {item.author_handle} | {item.created_at.isoformat()}\n{item.content}"
            for item in result
        )
        return PlainTextResponse(body, headers={"Content-Disposition": 'attachment; filename="comments.txt"'})
    return CommentList(count=count, results=result)


@app.post(
    "/api/v1/discussions/posts/{post_id}/comments",
    response_model=CommentRead,
    status_code=201,
    tags=["comments"],
)
def create_comment(post_id: int, payload: CommentCreate, caller: Caller, db: Database) -> CommentRead:
    post = _require_post(post_id, db, caller)
    if not _level_access(_post_level(post), post.thread_id, caller):
        raise HTTPException(status_code=404, detail="Post not found")
    if payload.p_comment_id is not None:
        parent = db.scalar(
            select(Comment).where(
                Comment.comment_id == payload.p_comment_id,
                Comment.post_id == post_id,
            )
        )
        if parent is None:
            raise HTTPException(status_code=422, detail="Parent comment must belong to this post")
        if (
            parent.mod_status == "hidden_by_moderator"
            and parent.author_sub != caller.sub
            and not caller.is_moderator
        ):
            raise HTTPException(status_code=404, detail="Parent comment not found")
    now = utc_now()
    comment = Comment(
        post_id=post_id,
        p_comment_id=payload.p_comment_id,
        author_sub=caller.sub,
        author_handle=payload.author_handle or caller.sub,
        content=payload.content,
        mod_status="active",
        created_at=now,
        updated_at=now,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return CommentRead.model_validate(_comment_data(comment, caller))


@app.get(
    "/api/v1/discussions/posts/{post_id}/comments/{comment_id}",
    response_model=CommentRead,
    tags=["comments"],
)
def get_comment(post_id: int, comment_id: int, caller: Caller, db: Database) -> CommentRead:
    return CommentRead.model_validate(_comment_data(_require_comment(post_id, comment_id, db, caller), caller))


@app.patch(
    "/api/v1/discussions/posts/{post_id}/comments/{comment_id}",
    response_model=CommentRead,
    tags=["comments"],
)
def update_comment(post_id: int, comment_id: int, payload: CommentUpdate, caller: Caller, db: Database) -> CommentRead:
    comment = _require_comment(post_id, comment_id, db, caller)
    _require_owner_or_admin(comment.author_sub, caller)
    comment.content = payload.content
    comment.updated_at = utc_now()
    db.commit()
    db.refresh(comment)
    return CommentRead.model_validate(_comment_data(comment, caller))


@app.delete(
    "/api/v1/discussions/posts/{post_id}/comments/{comment_id}",
    status_code=204,
    tags=["comments"],
)
def delete_comment(post_id: int, comment_id: int, caller: Caller, db: Database) -> Response:
    comment = _require_comment(post_id, comment_id, db, caller)
    _require_owner_or_admin(comment.author_sub, caller)
    descendants = (
        select(Comment.comment_id)
        .where(
            Comment.post_id == post_id,
            Comment.p_comment_id == comment_id,
        )
        .cte(name="comment_descendants", recursive=True)
    )
    descendants = descendants.union_all(
        select(Comment.comment_id).where(
            Comment.post_id == post_id,
            Comment.p_comment_id == descendants.c.comment_id,
        )
    )
    db.execute(
        delete(Comment).where(
            Comment.post_id == post_id,
            or_(
                Comment.comment_id == comment_id,
                Comment.comment_id.in_(select(descendants.c.comment_id)),
            ),
        )
    )
    db.commit()
    return Response(status_code=204)


@app.patch(
    "/api/v1/discussions/posts/{post_id}/comments/{comment_id}/moderation",
    response_model=CommentRead,
    tags=["comments"],
)
def moderate_comment(
    post_id: int,
    comment_id: int,
    payload: ModerationUpdate,
    caller: Caller,
    db: Database,
) -> CommentRead:
    if not caller.is_moderator:
        raise HTTPException(status_code=403, detail="Moderator role required")
    comment = db.scalar(
        select(Comment).where(
            Comment.post_id == post_id,
            Comment.comment_id == comment_id,
        )
    )
    if comment is None:
        raise HTTPException(status_code=404, detail="Comment not found")
    comment.mod_status = payload.mod_status
    comment.moderation_note_enc = encrypt_moderation_note(payload.moderation_note)
    comment.moderator_sub = caller.sub
    comment.updated_at = utc_now()
    db.commit()
    db.refresh(comment)
    return CommentRead.model_validate(_comment_data(comment, caller))
