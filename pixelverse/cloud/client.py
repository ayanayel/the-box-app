import base64, json, os, threading, time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import keyring

URL = os.environ.get("SUPABASE_URL", "https://sjsaqcumtjochbbvjlns.supabase.co")
CONFIG = Path.home() / ".pixelverse" / "cloud.json"
KEY = ("PIXELVERSE Supabase", "refresh_token")


class CloudError(Exception):
    pass


def api_key():
    saved = json.loads(CONFIG.read_text()).get("key", "") if CONFIG.exists() else ""
    return os.environ.get("SUPABASE_ANON_KEY", saved)


def save_key(key):
    part = (key.split(".") + [""])[1]
    if key.startswith("sb_secret_") or b"service_role" in base64.urlsafe_b64decode(part + "=="):
        raise CloudError("That is a secret key. Use the publishable or anon key only.")
    CONFIG.parent.mkdir(exist_ok=True)
    CONFIG.write_text(json.dumps({"key": key}))


class Cloud:
    def __init__(self):
        self.access, self.expires, self.lock = "", 0, threading.Lock()

    def signed_in(self):
        return bool(api_key() and keyring.get_password(*KEY))

    def request(self, path, body=None, method=None, prefer=None, token=None):
        headers = {"apikey": api_key(), "Content-Type": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        if prefer:
            headers["Prefer"] = prefer
        data = None if body is None else json.dumps(body).encode()
        try:
            with urlopen(Request(URL + path, data, headers, method=method), timeout=15) as reply:
                text = reply.read()
                return json.loads(text) if text else None
        except HTTPError as error:
            raise CloudError(f"Server refused ({error.code}): {error.read().decode(errors='replace')[:200]}")
        except URLError:
            raise CloudError("Offline: cannot reach Supabase.")

    def _session(self, reply):
        if not reply.get("access_token"):
            raise CloudError("Check your email to confirm the account, then log in.")
        self.access, self.expires = reply["access_token"], time.time() + reply["expires_in"] - 60
        keyring.set_password(*KEY, reply["refresh_token"])

    def login(self, email, password, new=False):
        path = "/auth/v1/signup" if new else "/auth/v1/token?grant_type=password"
        self._session(self.request(path, {"email": email, "password": password}))

    def logout(self):
        self.access, self.expires = "", 0
        if keyring.get_password(*KEY):
            keyring.delete_password(*KEY)

    def rest(self, path, body=None, method=None, prefer=None):
        with self.lock:
            if time.time() >= self.expires:
                refresh = keyring.get_password(*KEY)
                if not refresh:
                    raise CloudError("Log in first.")
                self._session(self.request("/auth/v1/token?grant_type=refresh_token", {"refresh_token": refresh}))
        return self.request("/rest/v1/" + path, body, method, prefer, self.access)
