# mini_isc.py sequence diagram

The callback happens only once, when the browser is redirected after login. The token, userinfo and refresh calls are made directly by the script to Salesforce and do not use the callback.

```mermaid
sequenceDiagram
    actor User
    participant Browser
    participant Script as mini_isc.py
    participant Local as Local server<br/>(localhost:1717)
    participant SF as Salesforce

    User->>Script: Enter host, Consumer Key, Consumer Secret
    Script->>Script: Generate verifier, challenge (SHA-256) and state
    Script->>Local: Start HTTPServer on port 1717
    Script->>User: Print authorize URL
    Note over Script,Local: while not result: handle_request()<br/>(loops until the callback fills result)

    User->>Browser: Open URL in private window
    Browser->>SF: GET /services/oauth2/authorize<br/>(client_id, redirect_uri, state, code_challenge)
    SF-->>Browser: Login page
    User->>Browser: Sign in as integration user
    Browser->>SF: Submit credentials
    SF-->>Browser: 302 redirect to localhost:1717/callback?code&state

    Browser->>Local: GET /callback?code&state
    Local->>Script: Callback.do_GET fills result
    Local-->>Browser: "Done. Close this window..."
    Script->>Script: Loop ends, close local server

    Script->>Script: Check state matches and code present

    Script->>SF: POST /services/oauth2/token<br/>(authorization_code, code, redirect_uri, code_verifier)
    SF-->>Script: access_token, instance_url, refresh_token (if scope granted)

    Script->>SF: GET instance_url/services/oauth2/userinfo<br/>(Bearer access_token)
    SF-->>Script: preferred_username

    Script->>SF: GET /services/data/v60.0/query?q=SELECT Id, Username... FROM User<br/>(Bearer access_token)
    SF-->>Script: Active User Records (Directory)

    alt refresh_token returned
        Script->>SF: POST /services/oauth2/token<br/>(grant_type=refresh_token)
        SF-->>Script: new access_token
        Script->>User: 4. Refresh token works
    else no refresh_token
        Script->>User: 4. No refresh token: check refresh_token scope
    end
```

## How the wait for the callback works

1. The script prints the authorize URL and then loops on `while not result: server.handle_request()`.
   The `while` loop keeps repeating as long as `result` is empty. Each pass calls `handle_request()`,
   which handles exactly one HTTP request on port 1717 and returns (it sits idle until a request arrives,
   so the loop does not spin the CPU).
2. You paste the URL into a browser and log in to Salesforce.
3. Salesforce replies to your **browser** with a redirect to `http://localhost:1717/callback?code=...&state=...`.
   The callback is made by the browser, not by the Salesforce server (which cannot reach your localhost).
4. The local server receives that request. `Callback.do_GET` copies the query parameters into `result`.
5. The loop condition `not result` is now false, so the loop ends and the script continues.

Other requests (for example `/favicon.ico`) get a 404 and leave `result` empty, so the loop keeps waiting.
If login fails, Salesforce still redirects to the callback with `error` and `error_description`.
That also fills `result`, and the script then exits with "Authorization failed".
