import logging
import os

from dotenv import load_dotenv
from sqlalchemy.orm import Session

from app.cache.user_cache import delete_cached_user
from app.config import PROJECT_ROOT
from app.database import SessionLocal
from app.models import ROLE_SUPER_ADMIN, User
from app.utils.password import hash_password


logger = logging.getLogger(__name__)


def bootstrap_manager(db: Session, email: str, password: str) -> User:
    manager_email = email.strip().lower()
    manager = db.query(User).filter(User.email == manager_email).first()

    if manager is None:
        manager = User(
            name="Task Manager",
            email=manager_email,
            password=hash_password(password),
            role=ROLE_SUPER_ADMIN,
        )
        db.add(manager)
    else:
        manager.password = hash_password(password)
        manager.role = ROLE_SUPER_ADMIN

    db.commit()
    db.refresh(manager)
    delete_cached_user(manager.id)
    return manager


def main() -> None:
    load_dotenv(PROJECT_ROOT / ".env")
    email = os.environ.get("TASK_MANAGER_EMAIL")
    password = os.environ.get("TASK_MANAGER_PASSWORD")
    if not email or not password:
        raise RuntimeError(
            "Set TASK_MANAGER_EMAIL and TASK_MANAGER_PASSWORD before "
            "running this command."
        )

    db = SessionLocal()
    try:
        manager = bootstrap_manager(db, email, password)
        logger.info("Manager administrator provisioned | user_id=%s", manager.id)
    finally:
        db.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
