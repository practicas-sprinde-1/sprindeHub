from sqlalchemy import String, cast, or_, select
from sqlalchemy.orm import Session
from sqlalchemy.sql import Select

from app.security.models.user_client_model import UserClient
from app.security.models.user_model import RoleType, User


def _filter_by_search(
        statement,
        search: str | None,
):
    if search is None:
        return statement

    pattern = f"%{search.strip()}%"
    return statement.where(
        or_(
            User.email.ilike(pattern),
            User.username.ilike(pattern),
            cast(User.role, String).ilike(pattern),
        )
    )


def find_all(
        db: Session,
        offset: int = 0,
        limit: int = 20,
        search: str | None = None,
) -> list[User]:
    statement = select(User)
    statement = _filter_by_search(statement, search)
    statement = (
        statement
        .order_by(User.id)
        .offset(offset)
        .limit(limit)
    )

    return list(db.scalars(statement).all())


def find_all_inactive(
        db: Session,
        offset: int = 0,
        limit: int = 20,
) -> list[User]:
    statement = (
        select(User)
        .where(User.is_active.is_(False))
        .order_by(User.id)
        .offset(offset)
        .limit(limit)
    )

    return list(db.scalars(statement).all())


def find_by_id(
        db: Session,
        user_id: int,
        for_update: bool = False,
) -> User | None:
    if for_update:
        return db.get(User, user_id, populate_existing=True, with_for_update=True)
    return db.get(User, user_id)


def find_active_admin_ids_for_update(db: Session) -> set[int]:
    statement = (
        select(User.id)
        .where(User.role == RoleType.ADMIN, User.is_active.is_(True))
        .order_by(User.id)
        .with_for_update()
    )
    return set(db.scalars(statement))


def find_by_email(
        db: Session,
        email: str,
) -> User | None:
    statement = select(User).where(User.email == email)

    return db.scalar(statement)


def find_by_username(
        db: Session,
        username: str,
) -> User | None:
    statement = select(User).where(User.username == username)

    return db.scalar(statement)


def find_by_client_id(
        db: Session,
        client_id: int,
        offset: int = 0,
        limit: int = 20,
) -> list[User]:
    statement = (
        select(User)
        .join(UserClient, UserClient.user_id == User.id)
        .where(UserClient.client_id == client_id, User.is_active.is_(True))
        .order_by(User.id)
        .offset(offset)
        .limit(limit)
    )

    return list(db.scalars(statement).all())


def save(
        db: Session,
        user: User,
) -> User:
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def delete(
        db: Session,
        user: User,
) -> None:
    db.delete(user)
    db.commit()
