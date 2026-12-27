"""Spotify Web API, Authorization Code + PKCE. No client secret."""
import base64, hashlib, json, secrets, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import Request, urlopen

import keyring  # Windows Credential Manager

CLIENT_ID = "1bd28613a8944a91bc78b99d4e16da10"
REDIRECT = "http://127.0.0.1:8888/callback"
SCOPES = ("user-read-private user-read-email playlist-read-private playlist-read-collaborative "
          "user-read-playback-state user-modify-playback-state user-read-currently-playing")
KEY = ("PIXELVERSE Spotify", "refresh_token")


class SpotifyError(Exception):
    pass


def pkce():
    verifier = secrets.token_urlsafe(64)
    digest = hashlib.sha256(verifier.encode()).digest()
    return verifier, base64.urlsafe_b64encode(digest).decode().rstrip("=")


def wait_for_code(state, open_browser, timeout=180):
    result = {}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            url = urlparse(self.path)
            query = {k: v[0] for k, v in parse_qs(url.query).items()}
            ok = url.path == "/callback" and query.get("state") == state
            if ok:
                result.update(query)
            self.send_response(200 if ok else 400)
            self.end_headers()
            self.wfile.write(b"You can close this tab." if ok else b"Invalid request.")

        def log_message(self, *args):  # never log the code
            pass

    try:
        server = HTTPServer(("127.0.0.1", 8888), Handler)
    except OSError:
        raise SpotifyError("Port 8888 is busy. Close the program using it.")
    with server:
        server.timeout = 1
        open_browser()
        end = time.time() + timeout
        while not result and time.time() < end:
            server.handle_request()
    if "code" not in result:
        raise SpotifyError("Permission was denied." if result.get("error") else "Login timed out.")
    return result["code"]


class Spotify:
    def __init__(self):
        self.access, self.expires, self.lock = "", 0, threading.Lock()

    def connected(self):
        return bool(keyring.get_password(*KEY))

    def connect(self):
        verifier, challenge = pkce()
        state = secrets.token_urlsafe(16)
        url = "https://accounts.spotify.com/authorize?" + urlencode(dict(
            client_id=CLIENT_ID, response_type="code", redirect_uri=REDIRECT, scope=SCOPES,
            state=state, code_challenge_method="S256", code_challenge=challenge))
        code = wait_for_code(state, lambda: webbrowser.open(url))
        with self.lock:
            self._token(grant_type="authorization_code", code=code,
                        redirect_uri=REDIRECT, code_verifier=verifier)

    def disconnect(self):
        with self.lock:
            self.access, self.expires = "", 0
            if self.connected():
                keyring.delete_password(*KEY)

    def _send(self, request):
        try:
            with urlopen(request, timeout=15) as reply:
                body = reply.read().strip()
                return json.loads(body) if body.startswith(b"{") else {}
        except HTTPError as error:
            text = error.read().decode(errors="replace")
            for marker, message in (("PREMIUM_REQUIRED", "Spotify Premium is required for this."),
                                    ("NO_ACTIVE_DEVICE", "No active device. Play a song in Spotify first."),
                                    ("invalid_grant", "Login expired. Disconnect and connect again.")):
                if marker in text:
                    raise SpotifyError(message)
            raise SpotifyError(f"Spotify refused the request ({error.code}): {text[:200]}")
        except URLError:
            raise SpotifyError("Cannot reach Spotify. Check your internet.")

    def _token(self, **fields):
        data = urlencode(dict(client_id=CLIENT_ID, **fields)).encode()
        reply = self._send(Request("https://accounts.spotify.com/api/token", data=data))
        self.access, self.expires = reply["access_token"], time.time() + reply["expires_in"] - 60
        if reply.get("refresh_token"):
            keyring.set_password(*KEY, reply["refresh_token"])

    def call(self, path, method="GET"):
        with self.lock:
            if time.time() >= self.expires:
                refresh = keyring.get_password(*KEY)
                if not refresh:
                    raise SpotifyError("Connect Spotify first.")
                self._token(grant_type="refresh_token", refresh_token=refresh)
        url = path if path.startswith("https://") else "https://api.spotify.com/v1" + path
        return self._send(Request(url, method=method, data=None if method == "GET" else b"",
                                  headers={"Authorization": f"Bearer {self.access}"}))

    def pages(self, path):
        found = []
        while path:
            page = self.call(path)
            found += page.get("items", [])
            path = page.get("next")
        return found
