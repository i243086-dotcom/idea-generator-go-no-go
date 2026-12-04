from sqlalchemy import select
from sqlalchemy.orm import Session

from services.profile.models.tables import Profile, Run, User


class Repository:
    def __init__(self, session: Session):
        self.session = session

    def user(self, user_id: str, lock: bool = False) -> User | None:
        query = select(User).where(User.id == user_id)
        if lock:
            query = query.with_for_update()
        return self.session.scalar(query)

    def user_by_email(self, email: str) -> User | None:
        return self.session.scalar(select(User).where(User.email == email))

    def profile(self, user_id: str) -> Profile | None:
        return self.session.get(Profile, user_id)

    def idempotent_run(self, user_id: str, key: str) -> Run | None:
        return self.session.scalar(select(Run).where(Run.user_id == user_id, Run.idempotency_key == key))

    def owned_run(self, run_id: str, user_id: str, lock: bool = False) -> Run | None:
        query = select(Run).where(Run.id == run_id, Run.user_id == user_id)
        if lock:
            query = query.with_for_update()
        return self.session.scalar(query)
