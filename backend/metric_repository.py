from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from database import SessionLocal
from models import StockMetric


def save_stock_metrics_batch(
    metrics: list[dict],
    db: Session | None = None,
) -> None:
    """Insert or update an entire validated metric set atomically."""
    if not metrics:
        return

    owns_session = db is None
    session = db or SessionLocal()

    try:
        statement = insert(StockMetric).values(metrics)
        update_columns = {
            column: getattr(statement.excluded, column)
            for column in (
                "roe",
                "eps",
                "per",
                "pbr",
                "momentum_score",
                "total_score",
            )
        }
        statement = statement.on_conflict_do_update(
            index_elements=["stock_code", "measured_at"],
            set_=update_columns,
        )
        session.execute(statement)

        if owns_session:
            session.commit()
    except Exception:
        if owns_session:
            session.rollback()
        raise
    finally:
        if owns_session:
            session.close()


def save_stock_metric(metric: dict) -> None:
    """Backward-compatible single-metric entry point."""
    save_stock_metrics_batch([metric])
