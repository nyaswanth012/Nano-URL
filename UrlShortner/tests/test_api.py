import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app import database, models
from app.main import app
from app.security import hash_password
from app.services import analytics_service


class TestUrlShortenerApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmpdir = tempfile.TemporaryDirectory()
        db_path = os.path.join(cls._tmpdir.name, "test_url_shortener.db")
        cls.engine = create_engine(
            f"sqlite:///{db_path}",
            connect_args={"check_same_thread": False},
        )

        @event.listens_for(cls.engine, "connect")
        def _set_pragma(dbapi_connection, _record):
            cur = dbapi_connection.cursor()
            cur.execute("PRAGMA foreign_keys=ON")
            cur.close()

        cls.TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=cls.engine)
        models.Base.metadata.create_all(bind=cls.engine)

        # Save originals and redirect DB sessions to temp DB
        cls._orig_session_local = database.SessionLocal
        cls._orig_analytics_session_local = analytics_service.SessionLocal
        database.SessionLocal = cls.TestSessionLocal
        analytics_service.SessionLocal = cls.TestSessionLocal

        def override_get_db():
            db = cls.TestSessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[database.get_db] = override_get_db

        # Seed roles and an admin user
        with cls.TestSessionLocal() as db:
            user_role = models.Role(name=models.RoleName.ROLE_USER)
            admin_role = models.Role(name=models.RoleName.ROLE_ADMIN)
            db.add_all([user_role, admin_role])
            db.commit()
            db.refresh(user_role)
            db.refresh(admin_role)

            admin = models.User(
                email="admin@example.com",
                password=hash_password("AdminPass123"),
                is_blocked=False,
                roles=[user_role, admin_role],
            )
            db.add(admin)
            db.commit()

        cls.client = TestClient(app, follow_redirects=False)

    @classmethod
    def tearDownClass(cls):
        app.dependency_overrides.clear()
        database.SessionLocal = cls._orig_session_local
        analytics_service.SessionLocal = cls._orig_analytics_session_local
        cls.engine.dispose()
        cls._tmpdir.cleanup()

    def _signup_and_headers(self, email: str, password: str = "Secret123"):
        res = self.client.post(
            "/api/v1/auth/signup",
            json={"email": email, "password": password},
        )
        self.assertEqual(res.status_code, 201, res.text)
        data = res.json()["data"]
        return data, {"Authorization": f"Bearer {data['accessToken']}"}

    def test_01_ui_health_and_docs(self):
        res_ui = self.client.get("/")
        self.assertEqual(res_ui.status_code, 200)
        self.assertIn("NanoUrl", res_ui.text)

        res_health = self.client.get("/health")
        self.assertEqual(res_health.status_code, 200)
        self.assertEqual(res_health.json()["status"], "UP")

        res_swagger = self.client.get("/swagger-ui.html")
        self.assertEqual(res_swagger.status_code, 307)
        self.assertEqual(res_swagger.headers["location"], "/docs")

        res_openapi = self.client.get("/api-docs")
        self.assertEqual(res_openapi.status_code, 200)
        self.assertIn("/api/v1/urls/public", res_openapi.json()["paths"])

    def test_02_auth_lifecycle_and_validation(self):
        # Validation failure
        bad = self.client.post(
            "/api/v1/auth/signup",
            json={"email": "not-an-email", "password": "123"},
        )
        self.assertEqual(bad.status_code, 400)
        self.assertFalse(bad.json()["success"])
        self.assertGreaterEqual(len(bad.json()["errors"]), 2)

        # Signup
        tokens, headers = self._signup_and_headers("alice@example.com")
        self.assertIn("ROLE_USER", tokens["roles"])

        # Duplicate email
        dup = self.client.post(
            "/api/v1/auth/signup",
            json={"email": "alice@example.com", "password": "Password123"},
        )
        self.assertEqual(dup.status_code, 409)

        # Login wrong password
        wrong = self.client.post(
            "/api/v1/auth/login",
            json={"email": "alice@example.com", "password": "WrongPassword"},
        )
        self.assertEqual(wrong.status_code, 401)

        # Login valid
        login = self.client.post(
            "/api/v1/auth/login",
            json={"email": "alice@example.com", "password": "Secret123"},
        )
        self.assertEqual(login.status_code, 200)
        new_refresh = login.json()["data"]["refreshToken"]

        # Refresh valid
        ref = self.client.post(
            "/api/v1/auth/refresh",
            json={"refreshToken": new_refresh},
        )
        self.assertEqual(ref.status_code, 200)
        self.assertTrue(ref.json()["data"]["accessToken"])

        # Refresh invalid
        bad_ref = self.client.post(
            "/api/v1/auth/refresh",
            json={"refreshToken": "non-existent-token"},
        )
        self.assertEqual(bad_ref.status_code, 401)

        # Protected route without token
        unauth = self.client.get("/api/v1/urls")
        self.assertEqual(unauth.status_code, 401)
        self.assertIn("Authorization", headers)

    def test_03_public_urls_and_redirect_analytics(self):
        # Create anonymous URL with custom alias
        res = self.client.post(
            "/api/v1/urls/public",
            json={
                "longUrl": "https://example.com/docs?ref=test",
                "customAlias": "py-docs",
            },
        )
        self.assertEqual(res.status_code, 201, res.text)
        data = res.json()["data"]
        self.assertEqual(data["shortCode"], "py-docs")
        self.assertTrue(data["shortUrl"].endswith("/r/py-docs"))

        # Alias conflict
        conflict = self.client.post(
            "/api/v1/urls/public",
            json={"longUrl": "https://example.com/other", "customAlias": "py-docs"},
        )
        self.assertEqual(conflict.status_code, 409)

        # Past expiration rejected
        past = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
        bad_exp = self.client.post(
            "/api/v1/urls/public",
            json={"longUrl": "https://example.com", "expirationDate": past},
        )
        self.assertEqual(bad_exp.status_code, 400)

        # Invalid URL rejected
        bad_url = self.client.post(
            "/api/v1/urls/public",
            json={"longUrl": "javascript:alert(1)"},
        )
        self.assertEqual(bad_url.status_code, 400)

        # Redirect triggers 302 + background analytics capture
        redir = self.client.get(
            "/r/py-docs",
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/126.0.0.0 Safari/537.36",
                "Referer": "https://google.com",
                "X-Forwarded-For": "203.0.113.5, 10.0.0.1",
            },
        )
        self.assertEqual(redir.status_code, 302)
        self.assertEqual(redir.headers["location"], "https://example.com/docs?ref=test")

        # Verify analytics persisted
        with self.TestSessionLocal() as db:
            url_row = db.query(models.Url).filter(models.Url.short_code == "py-docs").first()
            self.assertEqual(url_row.clicks, 1)
            self.assertIsNotNone(url_row.last_accessed)
            analytics_row = db.query(models.Analytics).filter(models.Analytics.url_id == url_row.id).first()
            self.assertEqual(analytics_row.browser, "Chrome")
            self.assertEqual(analytics_row.os, "Windows")
            self.assertEqual(analytics_row.device, "Desktop")
            self.assertEqual(analytics_row.ip_address, "203.0.113.5")
            self.assertEqual(analytics_row.referrer, "https://google.com")

        # Missing short code
        missing = self.client.get("/r/does-not-exist")
        self.assertEqual(missing.status_code, 404)

    def test_04_authenticated_url_crud_search_and_ownership(self):
        _, bob_headers = self._signup_and_headers("bob@example.com")
        _, carol_headers = self._signup_and_headers("carol@example.com")

        # Bob creates URL
        created = self.client.post(
            "/api/v1/urls",
            headers=bob_headers,
            json={"longUrl": "https://fastapi.tiangolo.com/", "customAlias": "fastapi-home"},
        )
        self.assertEqual(created.status_code, 201)
        url_id = created.json()["data"]["id"]

        # Carol cannot access, update, or delete Bob's URL
        self.assertEqual(self.client.get(f"/api/v1/urls/{url_id}", headers=carol_headers).status_code, 401)
        self.assertEqual(
            self.client.put(
                f"/api/v1/urls/{url_id}",
                headers=carol_headers,
                json={"longUrl": "https://evil.example.com"},
            ).status_code,
            401,
        )
        self.assertEqual(self.client.delete(f"/api/v1/urls/{url_id}", headers=carol_headers).status_code, 401)

        # Bob gets, searches, lists, updates
        got = self.client.get(f"/api/v1/urls/{url_id}", headers=bob_headers)
        self.assertEqual(got.status_code, 200)

        listed = self.client.get("/api/v1/urls?page=0&size=10", headers=bob_headers)
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(listed.json()["data"]["totalElements"], 1)
        self.assertTrue(listed.json()["data"]["isLast"])

        searched = self.client.get("/api/v1/urls/search?keyword=fastapi", headers=bob_headers)
        self.assertEqual(searched.status_code, 200)
        self.assertEqual(searched.json()["data"]["totalElements"], 1)

        updated = self.client.put(
            f"/api/v1/urls/{url_id}",
            headers=bob_headers,
            json={"longUrl": "https://fastapi.tiangolo.com/tutorial/"},
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["data"]["longUrl"], "https://fastapi.tiangolo.com/tutorial/")

        # Expired URL redirect returns 400
        with self.TestSessionLocal() as db:
            row = db.query(models.Url).filter(models.Url.id == url_id).first()
            row.expiration_date = datetime.now(timezone.utc) - timedelta(minutes=5)
            db.commit()
        self.assertEqual(self.client.get("/r/fastapi-home").status_code, 400)

        # Bob deletes URL
        deleted = self.client.delete(f"/api/v1/urls/{url_id}", headers=bob_headers)
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(self.client.get(f"/api/v1/urls/{url_id}", headers=bob_headers).status_code, 404)

    def test_05_admin_console_and_blocking(self):
        # Regular user forbidden
        user_tokens, user_headers = self._signup_and_headers("target@example.com")
        self.assertEqual(self.client.get("/api/v1/admin/users", headers=user_headers).status_code, 403)
        self.assertEqual(self.client.get("/api/v1/admin/analytics", headers=user_headers).status_code, 403)

        # Admin login
        admin_login = self.client.post(
            "/api/v1/auth/login",
            json={"email": "admin@example.com", "password": "AdminPass123"},
        )
        self.assertEqual(admin_login.status_code, 200)
        admin_headers = {"Authorization": f"Bearer {admin_login.json()['data']['accessToken']}"}

        # List users
        users_res = self.client.get("/api/v1/admin/users?page=0&size=50", headers=admin_headers)
        self.assertEqual(users_res.status_code, 200)
        users = users_res.json()["data"]["content"]
        target_user = next(u for u in users if u["email"] == "target@example.com")
        admin_user = next(u for u in users if u["email"] == "admin@example.com")

        # Cannot block admin
        self.assertEqual(
            self.client.put(f"/api/v1/admin/users/{admin_user['id']}/block", headers=admin_headers).status_code,
            400,
        )

        # Block target user
        block = self.client.put(f"/api/v1/admin/users/{target_user['id']}/block", headers=admin_headers)
        self.assertEqual(block.status_code, 200)

        # Blocked user cannot access routes, login, or refresh
        self.assertEqual(self.client.get("/api/v1/urls", headers=user_headers).status_code, 401)
        self.assertEqual(
            self.client.post(
                "/api/v1/auth/login",
                json={"email": "target@example.com", "password": "Secret123"},
            ).status_code,
            401,
        )
        self.assertEqual(
            self.client.post(
                "/api/v1/auth/refresh",
                json={"refreshToken": user_tokens["refreshToken"]},
            ).status_code,
            401,
        )

        # Unblock target user
        unblock = self.client.put(f"/api/v1/admin/users/{target_user['id']}/unblock", headers=admin_headers)
        self.assertEqual(unblock.status_code, 200)
        self.assertEqual(self.client.get("/api/v1/urls", headers=user_headers).status_code, 200)

        # Admin deletes any URL
        guest_url = self.client.post(
            "/api/v1/urls/public",
            json={"longUrl": "https://example.org/admin-del", "customAlias": "adm-del"},
        )
        guest_id = guest_url.json()["data"]["id"]
        self.assertEqual(
            self.client.delete(f"/api/v1/admin/urls/{guest_id}", headers=admin_headers).status_code,
            200,
        )

        # Platform analytics
        analytics = self.client.get("/api/v1/admin/analytics", headers=admin_headers)
        self.assertEqual(analytics.status_code, 200)
        stats = analytics.json()["data"]
        self.assertGreaterEqual(stats["totalUsers"], 1)
        self.assertGreaterEqual(stats["totalUrls"], 1)
        self.assertGreaterEqual(stats["totalClicks"], 1)
        self.assertIn("Chrome", stats["browserDistribution"])


if __name__ == "__main__":
    unittest.main()
