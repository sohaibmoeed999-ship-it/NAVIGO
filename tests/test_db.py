"""Unit tests for NAVIGO SQLAlchemy 2.0 schema and idempotent seed loader."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

from backend.app.db.models import (
    AdmissionReq,
    Base,
    Course,
    DocProcedure,
    MissionPK,
    PKAuthority,
    ProcedureDep,
    RegulatoryValue,
    Scholarship,
    University,
    VisaRule,
)
from backend.app.db.seed import seed_database
from backend.app.db.session import create_engine_from_url, init_db


class TestDatabaseAndSeed(unittest.TestCase):
    """Verify SQLAlchemy 2.0 models, SQLite/PostgreSQL engine factory, and seed."""

    def test_schema_and_idempotent_seed(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test_navigo.db"
            eng = create_engine_from_url(f"sqlite:///{db_path.as_posix()}")
            init_db(eng)
            Session = sessionmaker(bind=eng, autocommit=False, autoflush=False, expire_on_commit=False)

            with Session() as db:
                first = seed_database(db)
                self.assertEqual(first["universities"], 50)
                self.assertGreater(first["courses_added"], 2000)
                self.assertGreater(first["scholarships"], 40)

                second = seed_database(db)
                self.assertEqual(second["courses_added"], 0)

                self.assertEqual(db.scalar(select(func.count()).select_from(University)), 50)
                self.assertEqual(db.scalar(select(func.count()).select_from(MissionPK)), 4)
                self.assertEqual(db.scalar(select(func.count()).select_from(PKAuthority)), 6)
                self.assertEqual(db.scalar(select(func.count()).select_from(RegulatoryValue)), 7)
                self.assertEqual(db.scalar(select(func.count()).select_from(DocProcedure)), 12)
                self.assertEqual(db.scalar(select(func.count()).select_from(ProcedureDep)), 7)
                self.assertEqual(db.scalar(select(func.count()).select_from(VisaRule)), 9)
                self.assertGreater(db.scalar(select(func.count()).select_from(Course)), 2000)
                self.assertGreater(db.scalar(select(func.count()).select_from(AdmissionReq)), 2000)
                self.assertGreater(db.scalar(select(func.count()).select_from(Scholarship)), 40)

                # Verify BR-011 active regulatory values
                sperrkonto = db.scalar(
                    select(RegulatoryValue).where(
                        RegulatoryValue.reg_key == "sperrkonto_monthly_eur",
                        RegulatoryValue.is_active.is_(True),
                    )
                )
                self.assertIsNotNone(sperrkonto)
                self.assertEqual(sperrkonto.numeric_value, 992.0)

                # Verify BR-005 HARD_BLOCKING MOFA dependencies
                mofa_deps = db.scalars(
                    select(ProcedureDep).where(
                        ProcedureDep.proc_id == "mofa_apostille",
                        ProcedureDep.dependency_type == "HARD_BLOCKING",
                    )
                ).all()
                self.assertEqual(len(mofa_deps), 3)
            eng.dispose()


if __name__ == "__main__":
    unittest.main()
