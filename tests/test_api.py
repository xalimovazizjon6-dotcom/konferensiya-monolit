import os
import tempfile

# Testlar uchun vaqtinchalik SQLite bazasini sozlaymiz
_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db.name}"

from fastapi.testclient import TestClient
from app.main import app


def test_health_and_stats():
    with TestClient(app) as client:
        res = client.get("/api/health")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "healthy"
        assert data["architecture"] == "monolith"
        assert data["database_connected"] is True

        stats = client.get("/api/stats")
        assert stats.status_code == 200
        assert stats.json()["totals"]["papers"] >= 1


def test_full_crud_and_acceptance_notification():
    with TestClient(app) as client:
        # 1. Create Author
        a_res = client.post(
            "/api/authors",
            json={
                "full_name": "Dr. Test Muallif",
                "email": "test.muallif@sciconf.uz",
                "affiliation": "TATU Test Lab",
                "academic_title": "PhD",
                "country": "O‘zbekiston",
            },
        )
        assert a_res.status_code == 201
        author_id = a_res.json()["id"]

        # 2. Validation check (invalid email)
        bad_author = client.post(
            "/api/authors",
            json={
                "full_name": "Bad Email",
                "email": "not-an-email",
                "affiliation": "Test",
            },
        )
        assert bad_author.status_code == 422

        # 3. Create Paper with link + upload file
        p_res = client.post(
            "/api/papers",
            json={
                "title": "Test Bulutli Konferensiya Arxitekturasi",
                "abstract": "Bu maqolada bulutli texnologiyalar va monolit tizimlar sinovdan o‘tkaziladi.",
                "keywords": "bulut, monolit, test",
                "track": "Bulutli texnologiyalar",
                "page_count": 8,
                "paper_url": "https://arxiv.org/abs/2601.00001",
                "author_id": author_id,
            },
        )
        assert p_res.status_code == 201
        paper_id = p_res.json()["id"]
        assert p_res.json()["paper_url"] == "https://arxiv.org/abs/2601.00001"

        up_res = client.post(
            f"/api/papers/{paper_id}/upload",
            files={"file": ("ilmiy_maqola.pdf", b"%PDF-1.4 test content", "application/pdf")},
        )
        assert up_res.status_code == 200
        assert up_res.json()["has_file"] is True
        assert up_res.json()["file_name"] == "ilmiy_maqola.pdf"

        dl_res = client.get(f"/api/papers/{paper_id}/file")
        assert dl_res.status_code == 200
        assert dl_res.content == b"%PDF-1.4 test content"

        # 4. Search Paper
        search_res = client.get("/api/papers", params={"q": "Test Bulutli"})
        assert search_res.status_code == 200
        assert any(p["id"] == paper_id for p in search_res.json())

        # 5. Add Review
        r_res = client.post(
            "/api/reviews",
            json={
                "paper_id": paper_id,
                "reviewer_name": "Prof. Test Taqrizchi",
                "reviewer_affiliation": "Ekspert kengashi",
                "score": 9,
                "originality": 9,
                "clarity": 10,
                "recommendation": "accept",
                "comment": "Ajoyib ilmiy ish, nashrga to‘liq tavsiya etiladi.",
            },
        )
        assert r_res.status_code == 201
        review_id = r_res.json()["id"]

        # 6. Change status to 'accepted' -> auto acceptance notification
        statuses = client.get("/api/statuses").json()
        accepted = next(s for s in statuses if s["code"] == "accepted")
        patch_res = client.patch(
            f"/api/papers/{paper_id}/status",
            json={"status_id": accepted["id"], "notify": True, "channel": "email"},
        )
        assert patch_res.status_code == 200
        assert patch_res.json()["status_code"] == "accepted"
        assert patch_res.json()["notification_count"] >= 1

        # 7. Verify notification created
        notifs = client.get("/api/notifications", params={"paper_id": paper_id}).json()
        assert len(notifs) >= 1
        assert "QABUL QILINDI" in notifs[0]["message"]

        # 8. Cleanup (Delete review, paper, author)
        assert client.delete(f"/api/reviews/{review_id}").status_code == 204
        assert client.delete(f"/api/papers/{paper_id}").status_code == 204
        assert client.delete(f"/api/authors/{author_id}").status_code == 204


def test_register_and_login_flow():
    with TestClient(app) as client:
        reg = client.post(
            "/api/auth/register",
            json={
                "full_name": "Azizjon Test",
                "email": "azizjon.test@gmail.com",
                "username": "aziz_test_01",
                "password": "MySecret2026",
                "affiliation": "TATU",
                "academic_title": "Talaba",
            },
        )
        assert reg.status_code == 201
        data = reg.json()
        assert data["access_token"]
        assert data["user"]["username"] == "aziz_test_01"

        # Duplicate username must be rejected
        dup = client.post(
            "/api/auth/register",
            json={
                "full_name": "Boshqa User",
                "email": "boshqa@gmail.com",
                "username": "aziz_test_01",
                "password": "MySecret2026",
                "affiliation": "TATU",
            },
        )
        assert dup.status_code == 409

        # Login with chosen credentials
        login = client.post(
            "/api/auth/login",
            json={"login": "aziz_test_01", "password": "MySecret2026"},
        )
        assert login.status_code == 200
        token = login.json()["access_token"]

        me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me.status_code == 200
        assert me.json()["email"] == "azizjon.test@gmail.com"

        # Admin login with configured credentials
        admin_login = client.post(
            "/api/auth/login",
            json={"login": "azizjon2005", "password": "2005_2007"},
        )
        assert admin_login.status_code == 200
        assert admin_login.json()["user"]["role"] == "admin"

        # Portal cabinet data & pages
        portal_res = client.get("/api/portal/my-data", headers={"Authorization": f"Bearer {token}"})
        assert portal_res.status_code == 200
        assert portal_res.json()["author"]["email"] == "azizjon.test@gmail.com"
        assert client.get("/").status_code == 200
        assert client.get("/admin").status_code == 200

