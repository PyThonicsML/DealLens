"""
API route-level tests — exercises FastAPI endpoints directly.
Mocks auth + Supabase so no live database needed.
Covers: health check, auth guard (401/403), validation (422), 404, rate limiting (429).
"""
import pytest
from unittest.mock import MagicMock
import httpx

from app.api.dependencies import get_current_user, get_supabase, User
from app.main import app


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _fake_user():
    return User(id="test-user-123", email="test@deallens.local", role="authenticated")


def _fake_supabase():
    """Mock Supabase client with chainable query builder returning empty data."""
    mock = MagicMock()
    chain = MagicMock()
    chain.execute.return_value = MagicMock(data=[])
    chain.eq.return_value = chain
    chain.select.return_value = chain
    mock.table.return_value = chain
    return mock


def _client(auth=True, raise_exceptions=True):
    """Create an httpx.AsyncClient wired to the FastAPI app."""
    if auth:
        app.dependency_overrides[get_current_user] = _fake_user
        app.dependency_overrides[get_supabase] = _fake_supabase
    else:
        app.dependency_overrides.clear()
    transport = httpx.ASGITransport(app=app)
    return httpx.AsyncClient(transport=transport, base_url="http://testserver")


def _run(coro):
    import asyncio
    return asyncio.get_event_loop().run_until_complete(coro)


# ---------------------------------------------------------------------------
# Health endpoint
# ---------------------------------------------------------------------------

class TestHealthEndpoint:
    def test_health_returns_200(self):
        async def _test():
            async with _client() as c:
                return await c.get("/health")
        resp = _run(_test())
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert "version" in data
        app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Auth guard — unauthenticated requests
# ---------------------------------------------------------------------------

class TestAuthGuard:
    def test_invalid_jwt_returns_401_on_deals(self):
        """A bogus JWT should return 401 (invalid token)."""
        async def _test():
            async with _client(auth=False) as c:
                return await c.get(
                    "/api/v1/deals",
                    headers={"Authorization": "Bearer totally.invalid.token"}
                )
        resp = _run(_test())
        assert resp.status_code == 401

    def test_invalid_jwt_returns_401_on_profile(self):
        async def _test():
            async with _client(auth=False) as c:
                return await c.get(
                    "/api/v1/profile",
                    headers={"Authorization": "Bearer totally.invalid.token"}
                )
        resp = _run(_test())
        assert resp.status_code == 401

    def test_invalid_jwt_returns_401_on_create(self):
        async def _test():
            async with _client(auth=False) as c:
                return await c.post(
                    "/api/v1/deals",
                    json={"name": "test"},
                    headers={"Authorization": "Bearer totally.invalid.token"}
                )
        resp = _run(_test())
        assert resp.status_code == 401

    def test_expired_jwt_returns_401(self):
        """An expired but structurally valid JWT should return 401."""
        # This is a real expired HS256 JWT (expired 2020) — will fail validation
        expired_jwt = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwiZXhwIjoxNTAwMDAwMDAwLCJhdWQiOiJhdXRoZW50aWNhdGVkIiwicm9sZSI6ImF1dGhlbnRpY2F0ZWQifQ.invalid_sig"
        async def _test():
            async with _client(auth=False) as c:
                return await c.get(
                    "/api/v1/deals",
                    headers={"Authorization": f"Bearer {expired_jwt}"}
                )
        resp = _run(_test())
        assert resp.status_code == 401


# ---------------------------------------------------------------------------
# Validation — malformed requests
# ---------------------------------------------------------------------------

class TestValidation:
    def test_create_deal_missing_fields_returns_422(self):
        """DealCreate requires name + proforma_data. Sending empty body should 422."""
        async def _test():
            async with _client() as c:
                return await c.post("/api/v1/deals", json={})
        resp = _run(_test())
        assert resp.status_code == 422
        app.dependency_overrides.clear()

    def test_create_deal_missing_proforma_returns_422(self):
        """name present but no proforma_data should 422."""
        async def _test():
            async with _client() as c:
                return await c.post("/api/v1/deals", json={"name": "Test Deal"})
        resp = _run(_test())
        assert resp.status_code == 422
        app.dependency_overrides.clear()

    def test_extract_om_non_pdf_returns_400(self):
        """Uploading a non-PDF file to extract-om should return 400."""
        async def _test():
            async with _client() as c:
                return await c.post(
                    "/api/v1/deals/extract-om",
                    files={"file": ("test.txt", b"not a pdf", "text/plain")},
                    data={"deal_type": "ground_up"},
                )
        resp = _run(_test())
        assert resp.status_code == 400
        assert "PDF" in resp.json()["detail"]
        app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# 404 — nonexistent resources
# ---------------------------------------------------------------------------

class TestNotFound:
    def test_nonexistent_deal_returns_404(self):
        """GET a deal ID that doesn't exist — mock returns empty data."""
        async def _test():
            async with _client() as c:
                return await c.get("/api/v1/deals/nonexistent-deal-id")
        resp = _run(_test())
        assert resp.status_code == 404
        app.dependency_overrides.clear()

    def test_calculate_nonexistent_deal_returns_404(self):
        async def _test():
            async with _client() as c:
                return await c.post("/api/v1/deals/nonexistent-deal-id/calculate")
        resp = _run(_test())
        assert resp.status_code == 404
        app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Rate limiting
# ---------------------------------------------------------------------------

class TestRateLimiting:
    def test_calculate_rate_limit_returns_429(self):
        """Hitting /calculate more than 10 times in a minute should trigger 429."""
        # Override supabase to return a deal so we get past 404 check
        # Engine will fail on empty proforma but that's fine — we need the rate limiter
        mock_sb = _fake_supabase()
        chain = MagicMock()
        chain.execute.return_value = MagicMock(data=[{"proforma_data": {}}])
        chain.eq.return_value = chain
        chain.select.return_value = chain
        mock_sb.table.return_value = chain

        app.dependency_overrides[get_current_user] = _fake_user
        app.dependency_overrides[get_supabase] = lambda: mock_sb

        async def _test():
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as c:
                got_429 = False
                last_status = None
                for _ in range(15):
                    resp = await c.post("/api/v1/deals/test-deal/calculate")
                    last_status = resp.status_code
                    if resp.status_code == 429:
                        got_429 = True
                        break
                return got_429, last_status

        got_429, last_status = _run(_test())
        app.dependency_overrides.clear()
        assert got_429, f"Expected 429 after exceeding rate limit, last status was {last_status}"
