"""Standalone CLI to train/re-evaluate ClientIQ churn prediction & K-Means models."""

import json

from app.core.database import SessionLocal
from app.services.churn_ml import train_and_persist_churn_model


def main() -> None:
    db = SessionLocal()
    try:
        res = train_and_persist_churn_model(db)
        print(json.dumps(res["metrics"], indent=2))
        print("Risk distribution:", res["risk_distribution"])
    finally:
        db.close()


if __name__ == "__main__":
    main()
