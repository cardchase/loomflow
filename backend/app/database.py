"""The small database that holds schedules and their history."""
import os

from sqlmodel import SQLModel, create_engine

from app.paths import DATA_DIR

engine = create_engine(f"sqlite:///{os.path.join(DATA_DIR, 'controller.db')}", connect_args={"check_same_thread": False})


def init_db() -> None:
    SQLModel.metadata.create_all(engine)
