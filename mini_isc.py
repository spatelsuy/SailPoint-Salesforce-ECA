"""
Mini ISC: a test client for a Salesforce External Client App.
Uses OAuth 2.0 Authorization Code with PKCE. Python 3.8+, no extra packages.
For a Developer Edition or sandbox test only.

Flow overview (see mini_isc_flowchart.md and mini_isc_sequence.md for the diagrams):
  1. Ask the user for the Salesforce host, Consumer Key and (optional) Secret.
  2. Generate PKCE verifier/challenge and a random `state` value.
  3. Start a local web server on localhost:1717 and print the authorize URL.
  4. The user signs in in a browser; Salesforce redirects back to the local
     server with ?code=...&state=... which is captured in `result`.
  5. Validate `state`, then exchange the code (+ PKCE verifier) for tokens.
  6. Use the access token to call the userinfo endpoint (proves the token works).
  7. Query active users using REST SOQL API (demonstrates account aggregation).
  8. If a refresh token was issued, use it to get a new access token.
"""

import base64, getpass, hashlib, json, secrets
import urllib.error, urllib.parse, urllib.request

from http.server import BaseHTTPRequestHandler, HTTPServer

# Redirect URI: must exactly match the Callback URL configured on the
# Salesforce External Client App.
REDIRECT = "http://localhost:1717/callback"

# The callback handler fills in the query parameters sent back by Salesforce:
#   - Login worked : "code" (the authorization code) and "state"
#   - Login failed : "error" and "error_description"
# The main program waits for the parameters value.
result = {}


class Callback(BaseHTTPRequestHandler):
    """Tiny HTTP handler that captures the OAuth redirect from Salesforce."""

    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        # Ignore anything that is not the expected callback path (e.g. /favicon.ico).
        if url.path != "/callback":
            self.send_error(404)
            return
        # Store the query string (code, state, error...) as a dict in `result`.
        result.update(urllib.parse.parse_qsl(url.query))
        # Show a simple confirmation page in the user's browser.
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Done. Close this window and return to the script.")

    def log_message(self, *args):
        pass  # keeps the authorization code out of the console


def call(url, data=None, token=None):
    """Make an HTTP request and return the parsed JSON response.

    url   -- endpoint to call
    data  -- optional dict; if given, sent as a form-encoded POST body
    token -- optional access token; if given, sent as a Bearer header
    Exits the script with the server's error message on any HTTP error.
    """
    # Passing a body makes urllib use POST; no body means GET.
    body = urllib.parse.urlencode(data).encode() if data else None
    headers = {"Authorization": "Bearer " + token} if token else {}
    try:
        with urllib.request.urlopen(urllib.request.Request(url, body, headers)) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"FAILED ({e.code}): {e.read().decode()}")


# ---------------------------------------------------------------------------
# Step 0: Collect connection details from the user
# ---------------------------------------------------------------------------
host = input("host_name (excluding https://): ").strip().rstrip("/")
client_id = input("Consumer Key: ").strip()
# getpass hides the secret while typing; blank is allowed (public client / PKCE only).
client_secret = getpass.getpass("Consumer Secret (Enter if not required): ").strip()
base = "https://" + host

# ---------------------------------------------------------------------------
# Step 1: PKCE and CSRF protection values
# ---------------------------------------------------------------------------
# verifier  : random secret kept locally, sent later when exchanging the code.
# challenge : SHA-256 hash of the verifier (base64url, no padding), sent now.
#             Salesforce checks that the verifier matches the challenge, so a
#             stolen authorization code is useless without the verifier.
verifier = secrets.token_urlsafe(64)
challenge = base64.urlsafe_b64encode(
    hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
# state: random value echoed back by Salesforce; protects against CSRF.
state = secrets.token_urlsafe(16)

# ---------------------------------------------------------------------------
# Step 2: Start local callback server and print the authorization URL
# ---------------------------------------------------------------------------
server = HTTPServer(("localhost", 1717), Callback)
print("\nOpen this in a PRIVATE/incognito window and sign in as the integration user:\n")
print(base + "/services/oauth2/authorize?" + urllib.parse.urlencode({
    "response_type": "code", "client_id": client_id, "redirect_uri": REDIRECT,
    "state": state, "code_challenge": challenge, "code_challenge_method": "S256"}))

# How the wait works:
#   1. You copy the URL printed above and open it in a browser.
#   2. You log in to Salesforce. On success, Salesforce answers your BROWSER with
#      a redirect to REDIRECT (http://localhost:1717/callback?code=...&state=...).
#      Note: it is the browser that calls the callback, not Salesforce's server
#      (Salesforce cannot reach localhost on your machine).
#   3. The browser's GET request lands on the HTTPServer started above, and
#      Callback.do_GET stores the code/state in `result`.
#   4. Meanwhile, the while loop keeps looping as long as `result` is empty.
#      Each time round, it calls server.handle_request(), which handles exactly
#      ONE incoming request and then returns. (While no request has arrived, that
#      call simply sits idle, so the loop does not spin and use up the CPU.)
#      If the request is not /callback (e.g. /favicon.ico, which gets a 404),
#      `result` is still empty, so the loop goes round again.
#      Once /callback has filled `result`, the loop condition is false and it ends.
# If the login fails, Salesforce still redirects to the callback with
# error/error_description, so `result` is filled and Step 3 reports the failure.
while not result:
    server.handle_request()
server.server_close()

# ---------------------------------------------------------------------------
# Step 3: Validate the redirect (state must match and a code must be present)
# ---------------------------------------------------------------------------
if result.get("state") != state or "code" not in result:
    raise SystemExit(f"Authorization failed: {result.get('error_description', result)}")
print("\n1. Authorization code received")

# Client credentials sent with token requests; secret only if one was supplied.
app = {"client_id": client_id}
if client_secret:
    app["client_secret"] = client_secret

# ---------------------------------------------------------------------------
# Step 4: Exchange the authorization code (plus PKCE verifier) for tokens
# ---------------------------------------------------------------------------
# Note: "redirect_uri" below is NOT used for a redirect here. This is a direct
# server-to-server call and the callback is not involved. OAuth requires the
# value to be the same as in the authorize URL, and Salesforce uses it only as a
# check that this code was issued for this redirect URI.
token_url = base + "/services/oauth2/token"
tokens = call(token_url, {**app, "grant_type": "authorization_code",
                          "code": result["code"], "redirect_uri": REDIRECT,
                          "code_verifier": verifier})
print("2. Access token received")

# ---------------------------------------------------------------------------
# Step 5: Use the access token to call the API (userinfo identifies the user)
# ---------------------------------------------------------------------------
who = call(tokens["instance_url"] + "/services/oauth2/userinfo",
           token=tokens["access_token"])
print("3. API call succeeded as:", who.get("preferred_username"))


# ---------------------------------------------------------------------------
# Step 6: Query active users using REST SOQL API (simulates account aggregation)
# ---------------------------------------------------------------------------
soql = "SELECT Id, Username, Name, Email, IsActive FROM User WHERE IsActive = TRUE"
query_url = tokens["instance_url"] + "/services/data/v60.0/query?q=" + urllib.parse.quote(soql)

try:
    users_data = call(query_url, token=tokens["access_token"])
    print(f"\nFound {users_data.get('totalSize', 0)} active users in Salesforce:")
    for user in users_data.get("records", []):
        print(f" - {user.get('Username')} ({user.get('Name')}) [ID: {user.get('Id')}]")
except Exception as e:
    print("Query failed:", e)


# ---------------------------------------------------------------------------
# Step 7: Verify the refresh token (only issued if the refresh_token scope is granted)
# ---------------------------------------------------------------------------
if "refresh_token" in tokens:
    call(token_url, {**app, "grant_type": "refresh_token",
                     "refresh_token": tokens["refresh_token"]})
    print("\n4. Refresh token works")
else:
    print("\n4. No refresh token: check the refresh_token scope")
