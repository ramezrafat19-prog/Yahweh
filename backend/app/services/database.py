from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session


def commit_and_refresh(db: Session, instance):
    try:
        db.commit()
        db.refresh(instance)
    except SQLAlchemyError:
        db.rollback()
        raise

    return instance


def commit(db: Session):
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise
