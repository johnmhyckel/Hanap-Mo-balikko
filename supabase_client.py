import os
import httpx
from pathlib import Path
from dotenv import load_dotenv

# Explicitly load .env from the project root regardless of working directory
_env_path = Path(__file__).parent / ".env"
load_dotenv(dotenv_path=_env_path, override=True)

SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY = os.getenv("SUPABASE_PUBLISHABLE_KEY", "")

_missing = (
    not SUPABASE_URL
    or not SUPABASE_KEY
    or "your-project-id" in SUPABASE_URL
    or "your-anon-public-key-here" in SUPABASE_KEY
)

if _missing:
    print("\n" + "="*55)
    print("  ⚠  WARNING: Supabase credentials not set in .env")
    print("="*55 + "\n")
    SUPABASE_URL = "https://placeholder.supabase.co"
    SUPABASE_KEY = "placeholder"

print(f"[SUPABASE] URL  : {SUPABASE_URL}")
print(f"[SUPABASE] Key  : {SUPABASE_KEY[:30]}...")

_BASE_HEADERS = {
    "apikey":       SUPABASE_KEY,
    "Content-Type": "application/json",
}


class AuthError(Exception):
    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class SupabaseAuth:
    """
    Calls the Supabase Auth REST API directly with httpx.
    Bypasses supabase-py which incorrectly sends sb_publishable_ keys
    on the Authorization: Bearer header, causing 'Invalid JWT' rejections.
    """

    @property
    def _auth_url(self) -> str:
        return f"{SUPABASE_URL}/auth/v1"

    def sign_up(self, email: str, password: str, full_name: str = "") -> dict:
        r = httpx.post(
            f"{self._auth_url}/signup",
            json={
                "email":    email,
                "password": password,
                "data":     {"full_name": full_name},
            },
            headers=_BASE_HEADERS,
        )
        data = r.json()
        print(f"[SIGN UP] status={r.status_code} response={data}")
        if r.status_code not in (200, 201):
            raise AuthError(
                data.get("msg") or data.get("message") or "Sign up failed."
            )
        return data

    def sign_in(self, email: str, password: str) -> dict:
        r = httpx.post(
            f"{self._auth_url}/token?grant_type=password",
            json={"email": email, "password": password},
            headers=_BASE_HEADERS,
        )
        data = r.json()
        print(f"[SIGN IN] status={r.status_code} response={data}")
        if r.status_code != 200:
            raise AuthError(
                data.get("msg")
                or data.get("error_description")
                or data.get("message")
                or "Invalid email or password."
            )
        return data

    def sign_out(self, access_token: str) -> None:
        try:
            httpx.post(
                f"{self._auth_url}/logout",
                headers={**_BASE_HEADERS, "Authorization": f"Bearer {access_token}"},
            )
        except Exception:
            pass

    def reset_password_for_email(self, email: str, redirect_to: str = "") -> None:
        params = {"redirect_to": redirect_to} if redirect_to else {}
        httpx.post(
            f"{self._auth_url}/recover",
            json={"email": email},
            headers=_BASE_HEADERS,
            params=params,
        )

    def update_user(self, access_token: str, password: str) -> dict:
        r = httpx.put(
            f"{self._auth_url}/user",
            json={"password": password},
            headers={**_BASE_HEADERS, "Authorization": f"Bearer {access_token}"},
        )
        data = r.json()
        if r.status_code != 200:
            raise AuthError(
                data.get("msg") or data.get("message") or "Could not update password."
            )
        return data


supabase = SupabaseAuth()
