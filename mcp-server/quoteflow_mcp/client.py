"""HTTP client for the existing QuoteFlow API, signed in as a separate agent account.

Credentials come only from environment variables (or a local, git-ignored mcp-server/.env). The Supabase URL and the
publishable key are read from the backend's public GET /api/config, so the server needs no other configuration.
The agent signs in exactly like the web app (Supabase Auth, password grant); the backend still checks the token, the
active session in auth.sessions and the business roles in PostgreSQL on every request.
"""
from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / '.env', override=False)
logging.getLogger('httpx').setLevel(logging.WARNING)  # no per-request log lines on the agent's stderr

DEFAULT_API_URL = 'http://localhost:8000/api'


class ConfigError(Exception):
    """Missing or invalid configuration; the message never contains secrets."""


class ApiError(Exception):
    def __init__(self, status: int, detail: str):
        super().__init__(f'{status}: {detail}')
        self.status, self.detail = status, detail


@dataclass(frozen=True)
class Settings:
    api_url: str
    email: str
    password: str

    @classmethod
    def from_env(cls) -> Settings:
        email, password = os.getenv('QUOTEFLOW_AGENT_EMAIL', '').strip(), os.getenv('QUOTEFLOW_AGENT_PASSWORD', '')
        if not email or not password:
            raise ConfigError('Manjkata QUOTEFLOW_AGENT_EMAIL in QUOTEFLOW_AGENT_PASSWORD (glej mcp-server/.env.example).')
        api_url = os.getenv('QUOTEFLOW_API_URL', DEFAULT_API_URL).rstrip('/')
        if not api_url.startswith(('http://localhost', 'http://127.0.0.1', 'https://')):
            raise ConfigError('QUOTEFLOW_API_URL mora uporabljati https (http je dovoljen samo za localhost).')
        return cls(api_url, email, password)


def detail_of(response: httpx.Response) -> str:
    try:
        detail = response.json().get('detail')
    except (ValueError, AttributeError):
        return response.reason_phrase or 'Napaka strežnika.'
    if isinstance(detail, list):  # FastAPI 422: list of validation errors
        return '; '.join(f"{'.'.join(str(p) for p in e.get('loc', [])[1:])}: {e.get('msg', '')}" for e in detail)
    return str(detail or response.reason_phrase)


class QuoteFlowClient:
    def __init__(self, settings: Settings, http: httpx.Client | None = None):
        self.settings = settings
        self.http = http or httpx.Client(timeout=20)
        self._token: str | None = None

    def token(self) -> str:
        """Sign in like the web app: Supabase Auth password grant (URL and public key from GET /api/config)."""
        if self._token: return self._token
        r = self.http.get(f'{self.settings.api_url}/config')
        if r.status_code != 200: raise ApiError(r.status_code, detail_of(r))
        config = r.json()
        r = self.http.post(f"{config['supabase_url']}/auth/v1/token", params={'grant_type': 'password'},
                           json={'email': self.settings.email, 'password': self.settings.password},
                           headers={'apikey': config['supabase_publishable_key']})
        if r.status_code != 200:
            raise ApiError(401, 'Prijava agentnega računa ni uspela. Preverite QUOTEFLOW_AGENT_EMAIL in QUOTEFLOW_AGENT_PASSWORD.')
        self._token = r.json()['access_token']
        return self._token

    def request(self, method: str, path: str, body: Any = None) -> Any:
        for attempt in (1, 2):
            r = self.http.request(method, f'{self.settings.api_url}{path}', json=body,
                                  headers={'Authorization': f'Bearer {self.token()}'})
            if r.status_code == 401 and attempt == 1:  # token expired or session ended: sign in again once
                self._token = None
                continue
            if r.status_code >= 400: raise ApiError(r.status_code, detail_of(r))
            return r.json() if r.content else None
        raise AssertionError('unreachable')

    def get(self, path: str) -> Any: return self.request('GET', path)
    def put(self, path: str, body: Any) -> Any: return self.request('PUT', path, body)
