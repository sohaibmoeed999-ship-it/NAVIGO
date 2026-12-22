"""Comprehensive integration tests for NAVIGO FastAPI REST API (/api/v1)."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

# Configure isolated test DB and vault directory before importing app
_TMP_DIR = tempfile.mkdtemp(prefix="navigo_api_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_TMP_DIR, 'test_navigo.db').as_posix()}"
os.environ["NAVIGO_VAULT_DIR"] = str(Path(_TMP_DIR, "vault"))

from backend.app.db.models import Base, MissionPK, RegulatoryValue, University, Course, Scholarship, User
from backend.app.db.seed import seed_database
from backend.app.db.session import get_db, init_db
from backend.app.main import app
from backend.app.services.security import hash_password


@pytest.fixture(scope="module")
def client():
    init_db()
    # Seed baseline data into test DB
    db_gen = get_db()
    db = next(db_gen)
    try:
        seed_database(db)
        # Create an ADMIN user for RBAC & regulatory tests
        admin = User(
            email="admin@navigo.pk",
            password_hash=hash_password("AdminPass123"),
            full_name="NAVIGO Admin",
            role="ADMIN",
            is_verified=True,
        )
        db.add(admin)
        db.commit()
    finally:
        try:
            next(db_gen)
        except StopIteration:
            pass

    with TestClient(app) as c:
        yield c


def test_health(client: TestClient):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["database"] == "connected"
    assert "NOT an official German government" in data["disclaimer"]


def test_auth_lifecycle_and_bruteforce_and_rbac(client: TestClient):
    # 1. Register weak password -> 422
    r_weak = client.post(
        "/api/v1/auth/register",
        json={"email": "student1@example.com", "password": "weak", "full_name": "Ali Khan"},
    )
    assert r_weak.status_code == 422

    # 2. Register valid student -> 201 + dev_otp
    r_reg = client.post(
        "/api/v1/auth/register",
        json={"email": "student1@example.com", "password": "Password123", "full_name": "Ali Khan"},
    )
    assert r_reg.status_code == 201
    otp = r_reg.json()["dev_otp"]

    # 3. Duplicate email -> 409
    r_dup = client.post(
        "/api/v1/auth/register",
        json={"email": "student1@example.com", "password": "Password123", "full_name": "Ali Khan"},
    )
    assert r_dup.status_code == 409

    # 4. Verify OTP -> 200
    r_ver = client.post(
        "/api/v1/auth/verify-otp",
        json={"email": "student1@example.com", "otp_code": otp},
    )
    assert r_ver.status_code == 200
    assert r_ver.json()["is_verified"] is True

    # 5. Brute-force lockout: 5 failed logins -> 6th returns 429 even with correct password
    for _ in range(5):
        r_bad = client.post(
            "/api/v1/auth/login",
            json={"email": "student1@example.com", "password": "WrongPassword1"},
        )
        assert r_bad.status_code == 401

    r_locked = client.post(
        "/api/v1/auth/login",
        json={"email": "student1@example.com", "password": "Password123"},
    )
    assert r_locked.status_code == 429

    # 6. Register & verify a second student for active session tests
    r_reg2 = client.post(
        "/api/v1/auth/register",
        json={"email": "sana@example.com", "password": "Password123", "full_name": "Sana Tariq"},
    )
    assert r_reg2.status_code == 201
    otp2 = r_reg2.json()["dev_otp"]
    client.post("/api/v1/auth/verify-otp", json={"email": "sana@example.com", "otp_code": otp2})

    r_login = client.post(
        "/api/v1/auth/login",
        json={"email": "sana@example.com", "password": "Password123"},
    )
    assert r_login.status_code == 200
    assert "navigo_access_token" in r_login.cookies

    # 7. RBAC: student cannot access /admin/* -> 403
    r_admin_denied = client.get("/api/v1/admin/regulatory-values")
    assert r_admin_denied.status_code == 403


def test_onboarding_jurisdiction_and_journey_hard_blocking(client: TestClient):
    # Login as sana@example.com (Punjab -> Islamabad Embassy)
    client.post("/api/v1/auth/login", json={"email": "sana@example.com", "password": "Password123"})

    r_onb = client.post(
        "/api/v1/profile/onboard",
        json={
            "province": "Punjab",
            "city": "Lahore",
            "qualification": "BS 4-Year",
            "target_degree": "Master",
            "grading_scale": "pk_cgpa",
            "obtained_grade": 3.5,
            "target_intake": "Winter",
        },
    )
    assert r_onb.status_code == 200
    data = r_onb.json()
    assert data["jurisdiction"]["mission_id"] == "DE-PAK-ISLAMABAD-EMB"
    assert data["jurisdiction"]["honorary_consul_id"] == "DE-PAK-LAHORE-HC"

    # Fetch journey
    r_jrn = client.get("/api/v1/journey")
    assert r_jrn.status_code == 200
    jrn = r_jrn.json()
    assert jrn["aps_required"] is False
    assert len(jrn["milestones"]) == 4

    m1_items = jrn["milestones"][0]["items"]
    by_key = {i["item_key"]: i for i in m1_items}
    assert "HEC_ATTESTATION" in by_key
    assert "MOFA_APOSTILLE" in by_key
    assert by_key["POLICE_CHARACTER_CERT"]["status"] == "SKIPPED_NOT_APPLICABLE"

    # Attempt to complete MOFA_APOSTILLE before HEC_ATTESTATION -> HTTP 409 HARD_BLOCKING
    r_block = client.put(
        f"/api/v1/checklist/{by_key['MOFA_APOSTILLE']['item_id']}",
        json={"status": "COMPLETED"},
    )
    assert r_block.status_code == 409
    assert r_block.json()["detail"]["error"] == "HARD_BLOCKING_PREREQUISITE_UNMET"

    # Complete prerequisites in order: NADRA -> HEC -> MOFA
    client.put(f"/api/v1/checklist/{by_key['NADRA_IDENTITY_CHECK']['item_id']}", json={"status": "COMPLETED"})
    client.put(f"/api/v1/checklist/{by_key['HEC_ATTESTATION']['item_id']}", json={"status": "COMPLETED"})
    r_ok = client.put(f"/api/v1/checklist/{by_key['MOFA_APOSTILLE']['item_id']}", json={"status": "COMPLETED"})
    assert r_ok.status_code == 200
    assert r_ok.json()["item"]["status"] == "COMPLETED"

    # Sindh -> Karachi CG
    r_sindh = client.get("/api/v1/missions?province=Sindh&city=Karachi")
    assert r_sindh.status_code == 200
    assert r_sindh.json()["resolved_jurisdiction"]["mission_id"] == "DE-PAK-KARACHI-CG"


def test_calculators_and_document_dag(client: TestClient):
    # Bavarian Grade: 82% -> 2.08 (2.1 Gut)
    r_bav1 = client.post(
        "/api/v1/tools/bavarian-grade",
        json={"obtained_grade": 82, "max_grade": 100, "min_passing_grade": 50},
    )
    assert r_bav1.status_code == 200
    assert r_bav1.json()["exact_grade"] == 2.08
    assert r_bav1.json()["rounded_grade"] == 2.1
    assert r_bav1.json()["classification"] == "Gut"

    # Bavarian Grade: 3.5 CGPA -> 1.75 (1.8 Gut)
    r_bav2 = client.post(
        "/api/v1/tools/bavarian-grade",
        json={"obtained_grade": 3.5, "max_grade": 4.0, "min_passing_grade": 2.0},
    )
    assert r_bav2.status_code == 200
    assert r_bav2.json()["exact_grade"] == 1.75

    # Sperrkonto: 12 months, 0 scholarship -> 11904
    r_sp1 = client.post("/api/v1/tools/sperrkonto", json={"duration_months": 12})
    assert r_sp1.status_code == 200
    assert r_sp1.json()["net_required_eur"] == 11904.0

    # Sperrkonto: non-qualifying university scholarship -> does NOT reduce balance (BR-007)
    r_sp2 = client.post(
        "/api/v1/tools/sperrkonto",
        json={"duration_months": 12, "monthly_scholarship_eur": 500, "scholarship_qualifies_for_visa": False},
    )
    assert r_sp2.status_code == 200
    assert r_sp2.json()["net_required_eur"] == 11904.0
    assert r_sp2.json()["scholarship_warning"] is not None

    # Conditional Document DAG: HSSC vs A-Levels
    r_hssc = client.get("/api/v1/tools/document-dag?qualification=HSSC")
    assert r_hssc.status_code == 200
    hssc_keys = [s["step_key"] for s in r_hssc.json()["steps"]]
    assert "BISE_VERIFICATION" in hssc_keys
    assert "IBCC_ATTESTATION" in hssc_keys
    assert r_hssc.json()["aps_required"] is False

    r_alvl = client.get("/api/v1/tools/document-dag?qualification=A-Levels")
    assert r_alvl.status_code == 200
    alvl_keys = [s["step_key"] for s in r_alvl.json()["steps"]]
    assert "BISE_VERIFICATION" not in alvl_keys
    assert "IBCC_EQUIVALENCE" in alvl_keys


def test_catalog_and_rag_and_vault_and_export_delete(client: TestClient):
    # Catalog endpoints
    assert client.get("/api/v1/universities").status_code == 200
    assert client.get("/api/v1/courses?degree_level=Master&teaching_language=English").status_code == 200
    assert client.get("/api/v1/scholarships").status_code == 200
    assert client.get("/api/v1/visa-rules").status_code == 200
    assert client.get("/api/v1/pakistan-authorities").status_code == 200

    # RAG endpoint
    r_rag = client.post(
        "/api/v1/rag/query",
        json={"query_text": "Is APS required for Pakistan? My CNIC is 35202-1234567-1.", "top_k": 3},
    )
    assert r_rag.status_code == 200
    assert r_rag.json()["pii_redacted"] is True

    # Vault upload, download, update, export, delete account
    client.post("/api/v1/auth/login", json={"email": "sana@example.com", "password": "Password123"})
    pdf_bytes = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n"
    r_up = client.post(
        "/api/v1/vault/documents",
        files={"file": ("passport.pdf", pdf_bytes, "application/pdf")},
        data={"doc_category": "PASSPORT"},
    )
    assert r_up.status_code == 201
    doc_id = r_up.json()["doc_id"]
    assert r_up.json()["standardized_filename"] == "Tariq_Sana_PASSPORT_1.pdf"

    r_dl = client.get(f"/api/v1/vault/documents/{doc_id}/download")
    assert r_dl.status_code == 200
    assert r_dl.content == pdf_bytes

    r_exp = client.get("/api/v1/profile/export")
    assert r_exp.status_code == 200
    assert len(r_exp.json()["documents"]) == 1

    r_del = client.request("DELETE", "/api/v1/profile", json={"password": "Password123"})
    assert r_del.status_code == 200

    # Confirm deleted user can no longer access profile
    assert client.get("/api/v1/profile").status_code == 401
