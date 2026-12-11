from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from config import DATABASE_URL

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    pass


def get_db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def create_tables():
    import models

    Base.metadata.create_all(bind=engine)
    columns = {column["name"] for column in inspect(engine).get_columns("season_plans")}
    with engine.begin() as connection:
        for name, column_type in (("supply_risk_level", "VARCHAR"), ("level_vs_normal", "VARCHAR"), ("normal_fill", "FLOAT")):
            if name not in columns:
                connection.execute(text(f"ALTER TABLE season_plans ADD COLUMN {name} {column_type}"))
        from plan_service import supply_risk_for

        rows = connection.execute(text("SELECT id, percent_to_cultivate, risk_level FROM season_plans WHERE supply_risk_level IS NULL"))
        for row in rows:
            connection.execute(text("UPDATE season_plans SET supply_risk_level = :supply, level_vs_normal = :level WHERE id = :id"), {"supply": supply_risk_for(row.percent_to_cultivate), "level": row.risk_level, "id": row.id})
