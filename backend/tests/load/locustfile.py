"""
Load testing with Locust.

Simulates concurrent users performing common operations.

Usage:
    pip install locust
    locust -f tests/load/locustfile.py --headless -u 100 -r 10 --run-time 5m
"""

import random
import uuid

from locust import FastHttpUser, between, task


class JobSearchUser(FastHttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        self.user_id = str(uuid.uuid4())
        self.access_token = None
        self._login()

    def _login(self):
        email = f"load_test_{self.user_id[:8]}@example.com"
        password = "LoadTest123!"

        with self.client.post(
            "/api/v1/auth/sign-up",
            json={"email": email, "password": password, "full_name": "Load Test User"},
            catch_response=True,
        ) as resp:
            if resp.status_code not in (201, 400):
                resp.failure(f"Signup failed: {resp.status_code}")

        with self.client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": password},
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                self.access_token = resp.json()["access_token"]
            else:
                resp.failure(f"Login failed: {resp.status_code}")

    def _headers(self):
        if self.access_token:
            return {"Authorization": f"Bearer {self.access_token}"}
        return {}

    @task(5)
    def health_check(self):
        with self.client.get("/health", catch_response=True) as resp:
            if resp.status_code != 200:
                resp.failure("Health check failed")

    @task(10)
    def get_current_user(self):
        with self.client.get(
            "/api/v1/auth/me",
            headers=self._headers(),
            catch_response=True,
            name="/auth/me",
        ) as resp:
            if resp.status_code == 401:
                self._login()
            elif resp.status_code != 200:
                resp.failure(f"Get user failed: {resp.status_code}")

    @task(3)
    def get_dashboard(self):
        with self.client.get(
            "/api/v1/observability/dashboard?days=7",
            headers=self._headers(),
            catch_response=True,
            name="/observability/dashboard",
        ) as resp:
            if resp.status_code not in (200, 401):
                resp.failure(f"Dashboard failed: {resp.status_code}")

    @task(2)
    def get_agents(self):
        with self.client.get(
            "/api/v1/observability/agents?days=30",
            headers=self._headers(),
            catch_response=True,
            name="/observability/agents",
        ) as resp:
            if resp.status_code not in (200, 401):
                resp.failure(f"Agents failed: {resp.status_code}")

    @task(1)
    def get_recent_runs(self):
        with self.client.get(
            "/api/v1/observability/runs?limit=10",
            headers=self._headers(),
            catch_response=True,
            name="/observability/runs",
        ) as resp:
            if resp.status_code not in (200, 401):
                resp.failure(f"Runs failed: {resp.status_code}")

    @task(1)
    def login_attempt(self):
        email = f"random_{uuid.uuid4().hex[:8]}@example.com"
        with self.client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": "WrongPassword"},
            catch_response=True,
            name="/auth/login (invalid)",
        ) as resp:
            if resp.status_code != 401:
                resp.failure(f"Expected 401, got {resp.status_code}")
