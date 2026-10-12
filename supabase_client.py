import os
from pathlib import Path
from urllib.parse import quote

import httpx
from dotenv import load_dotenv


_ENV_PATHS = (Path(__file__).resolve().parent / ".env", Path(__file__).resolve().parent.parent / ".env")
_ENV_PATH = next((path for path in _ENV_PATHS if path.is_file()), None)
if _ENV_PATH:
    load_dotenv(dotenv_path=_ENV_PATH, override=False)

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_PUBLISHABLE_KEY = os.getenv("SUPABASE_PUBLISHABLE_KEY", "")
SUPABASE_SECRET_KEY = os.getenv("SUPABASE_SECRET_KEY", "")
SUPABASE_KEY = SUPABASE_PUBLISHABLE_KEY


class AuthError(Exception):
    def __init__(self, message):
        self.message = message
        super().__init__(message)


class SupabaseError(Exception):
    def __init__(self, message, status_code=None):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def _error_payload(response):
    try:
        payload = response.json()
    except ValueError:
        return {}
    return payload if isinstance(payload, dict) else {}


class SupabaseAuth:
    @property
    def _auth_url(self):
        return f"{SUPABASE_URL}/auth/v1"

    @property
    def _headers(self):
        if not SUPABASE_URL or not SUPABASE_PUBLISHABLE_KEY:
            raise AuthError("Supabase Auth is not configured. Check SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY.")
        return {"apikey": SUPABASE_PUBLISHABLE_KEY, "Content-Type": "application/json"}

    def sign_up(self, email, password, full_name=""):
        response = httpx.post(
            f"{self._auth_url}/signup",
            json={"email": email, "password": password, "data": {"full_name": full_name}},
            headers=self._headers,
            timeout=20,
        )
        data = _error_payload(response)
        if response.status_code not in (200, 201):
            raise AuthError(data.get("msg") or data.get("message") or "Sign up failed.")
        return data

    def sign_in(self, email, password):
        response = httpx.post(
            f"{self._auth_url}/token?grant_type=password",
            json={"email": email, "password": password},
            headers=self._headers,
            timeout=20,
        )
        data = _error_payload(response)
        if response.status_code != 200:
            raise AuthError(
                data.get("msg")
                or data.get("error_description")
                or data.get("message")
                or "Invalid email or password."
            )
        return data

    def sign_out(self, access_token):
        httpx.post(
            f"{self._auth_url}/logout",
            headers={**self._headers, "Authorization": f"Bearer {access_token}"},
            timeout=20,
        )

    def reset_password_for_email(self, email, redirect_to=""):
        params = {"redirect_to": redirect_to} if redirect_to else None
        response = httpx.post(
            f"{self._auth_url}/recover",
            json={"email": email},
            headers=self._headers,
            params=params,
            timeout=20,
        )
        if response.status_code >= 400:
            data = _error_payload(response)
            raise AuthError(data.get("message") or "Could not request a password reset.")

    def update_user(self, access_token, password):
        response = httpx.put(
            f"{self._auth_url}/user",
            json={"password": password},
            headers={**self._headers, "Authorization": f"Bearer {access_token}"},
            timeout=20,
        )
        data = _error_payload(response)
        if response.status_code != 200:
            raise AuthError(data.get("msg") or data.get("message") or "Could not update password.")
        return data


class SupabaseData:
    def _request(self, method, path, *, params=None, json=None, content=None, headers=None, prefer=None):
        if not SUPABASE_URL or not SUPABASE_SECRET_KEY:
            raise SupabaseError("Supabase server access is not configured. Set SUPABASE_SECRET_KEY in .env.")

        request_headers = {"apikey": SUPABASE_SECRET_KEY}
        if json is not None:
            request_headers["Content-Type"] = "application/json"
        if prefer:
            request_headers["Prefer"] = prefer
        if headers:
            request_headers.update(headers)

        try:
            response = httpx.request(
                method,
                f"{SUPABASE_URL}/{path.lstrip('/')}",
                params=params,
                json=json,
                content=content,
                headers=request_headers,
                timeout=30,
            )
        except httpx.HTTPError as error:
            raise SupabaseError("Could not connect to Supabase.") from error

        if response.status_code >= 400:
            payload = _error_payload(response)
            code = payload.get("code")
            if code == "PGRST205":
                message = "Supabase tables are not initialized. Apply the migration in supabase/migrations."
            elif response.status_code == 401 or response.status_code == 403:
                message = "Supabase rejected server access. Check the server secret key and API permissions."
            elif response.status_code == 404 and path.startswith("storage/"):
                message = "The Supabase item-photos storage bucket is not configured."
            else:
                message = f"Supabase request failed (HTTP {response.status_code})."
            raise SupabaseError(message, response.status_code)

        if response.status_code == 204 or not response.content:
            return None
        try:
            return response.json()
        except ValueError:
            return response.text

    def select(self, table, params):
        return self._request("GET", f"rest/v1/{quote(table)}", params=params) or []

    def insert(self, table, record):
        rows = self._request(
            "POST",
            f"rest/v1/{quote(table)}",
            json=record,
            prefer="return=representation",
        )
        return rows[0] if rows else None

    def upsert(self, table, record, conflict_column):
        rows = self._request(
            "POST",
            f"rest/v1/{quote(table)}",
            params={"on_conflict": conflict_column},
            json=record,
            prefer="resolution=merge-duplicates,return=representation",
        )
        return rows[0] if rows else None

    def upload(self, bucket, object_path, data, content_type):
        encoded_path = quote(object_path, safe="/")
        self._request(
            "POST",
            f"storage/v1/object/{quote(bucket)}/{encoded_path}",
            content=data,
            headers={"Content-Type": content_type, "x-upsert": "false"},
        )
        return object_path

    def remove(self, bucket, object_paths):
        if object_paths:
            self._request(
                "DELETE",
                f"storage/v1/object/{quote(bucket)}",
                json={"prefixes": object_paths},
            )

    def create_signed_url(self, bucket, object_path, expires_in=3600):
        encoded_path = quote(object_path, safe="/")
        result = self._request(
            "POST",
            f"storage/v1/object/sign/{quote(bucket)}/{encoded_path}",
            json={"expiresIn": expires_in},
        )
        signed_url = result.get("signedURL", "")
        if signed_url.startswith("http"):
            return signed_url
        if signed_url.startswith("/storage/v1/"):
            return SUPABASE_URL + signed_url
        return f"{SUPABASE_URL}/storage/v1{signed_url}"

    def create_private_bucket(self, bucket, file_size_limit, mime_types):
        return self._request(
            "POST",
            "storage/v1/bucket",
            json={
                "id": bucket,
                "name": bucket,
                "public": False,
                "file_size_limit": file_size_limit,
                "allowed_mime_types": mime_types,
            },
        )


supabase = SupabaseAuth()
supabase_data = SupabaseData()