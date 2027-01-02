# Salesforce External Client App (ECA) OAuth 2.0 Flow & Authorization Decision Tree

This document details the OAuth 2.0 Authorization Code grant with PKCE and the decision logic executed by Salesforce External Client Apps (ECAs) when authorizing clients such as SailPoint Identity Security Cloud (ISC) or the `mini_isc.py` simulation.

---

## 1. OAuth 2.0 Authorization Code Flow with PKCE

The External Client App uses the standard OAuth 2.0 **Authorization Code** grant with **PKCE (RFC 7636)**:

- **Authentication:** Salesforce verifies who the user is. If the browser already has an active session, use a private/incognito window so the intended integration user signs in.
- **Authorization:** The app is permitted to act on behalf of that user—either interactively by the user on the consent screen, or in advance by an administrator via pre-authorization policies.

>The browser is part of the real ISC flow too: selecting Authorize in ISC connector configuration screen opens Salesforce's login page, so ISC never sees the password. Once tokens are issued, API calls and refresh happen without a browser.

```mermaid
sequenceDiagram
    participant C as Client (ISC or mini_isc.py)
    participant B as Admin's browser (sign-in only)
    participant S as Salesforce
    C->>B: Authorization URL (client_id, PKCE challenge)
    B->>S: Integration user signs in (identity verification)
    S->>B: Redirect with authorization code
    B->>C: Code arrives at callback (redirect URI)
    C->>S: Code + PKCE verifier (+ secret if required)
    S->>C: Access token and refresh token
    C->>S: API call with access token (userinfo)
```

### Protocol Specifications & RFCs

| Specification | Standard Title | Role in Integration |
|---|---|---|
| [RFC 6749 §4.1](https://www.rfc-editor.org/rfc/rfc6749#section-4.1) | OAuth 2.0 Authorization Code Grant | Defines authorization code issuance and token exchange (`/authorize` & `/token`). |
| [RFC 7636](https://www.rfc-editor.org/rfc/rfc7636) | Proof Key for Code Exchange (PKCE) | Mandated by Salesforce ECA (`Require PKCE`). Mitigates code interception attacks via `S256` challenge. |
| [RFC 6750](https://www.rfc-editor.org/rfc/rfc6750) | OAuth 2.0 Bearer Token Usage | Defines HTTP header standard (`Authorization: Bearer <token>`) used by SailPoint for REST API calls. |
| [RFC 9700](https://www.rfc-editor.org/rfc/rfc9700) | OAuth 2.0 Security Best Current Practice | Modern industry standard mandating PKCE, strict redirect URI validation, and token lifetime security. |
| [OIDC Core 1.0](https://openid.net/specs/openid-connect-core-1_0.html) | OpenID Connect Core 1.0 | Identity layer for retrieving user attributes via `/services/oauth2/userinfo`. |

---

## 2. Authorization Decision Tree

When an OAuth client initiates the flow, Salesforce evaluates the app's **Permitted Users** policy:

```mermaid
flowchart TD
    Start([1. Client initiates OAuth Flow with PKCE]) --> Login[2. User enters credentials on Salesforce Login page]
    Login --> AuthCheck{Authentication & MFA Success?}
    AuthCheck -->|No| FailAuth[Login Failed: Invalid credentials / Locked]
    AuthCheck -->|Yes| AppPolicyCheck{3. Check ECA Policy: Permitted Users setting}
    
    %% Branch A: Self-Authorize
    AppPolicyCheck -->|"All users can self-authorize"| ShowConsent[4a. Display 'Allow Access?' Consent Screen]
    ShowConsent --> UserConsentDecision{User clicks Allow or Deny?}
    UserConsentDecision -->|Allow| IssueCodeSelf[5. Issue Authorization Code to Redirect URI]
    UserConsentDecision -->|Deny| Denied[Access Denied: User rejected consent]
    
    %% Branch B: Pre-Authorized
    AppPolicyCheck -->|"Admin approved users are pre-authorized"| EvalAdminApproval{4b. Does User have an approved Profile OR Permission Set on the App?}
    EvalAdminApproval -->|YES - Match Found| IssueCodePre[5. Consent SKIPPED: Issue Authorization Code]
    EvalAdminApproval -->|NO - No Match| RefusedPre[Access Blocked: 'user is not admin approved']
    
    %% Token Exchange
    IssueCodeSelf --> TokenExchange[6. Client exchanges Code + PKCE Verifier at /token]
    IssueCodePre --> TokenExchange
    TokenExchange --> IssueTokens[7. Salesforce issues Access Token & Refresh Token]
```

---

## 3. Decision Logic Summary

### Mode A: "All users can self-authorize"
1. The user authenticates on the Salesforce login page.
2. Salesforce presents the **`Allow Access?`** consent screen displaying requested OAuth scopes.
3. If the user clicks **Allow**, Salesforce issues the authorization code to the client's redirect URI.
4. Profiles and permission sets configured on the app are not evaluated for establishing the connection.

### Mode B: "Admin approved users are pre-authorized"
1. The user authenticates on the Salesforce login page.
2. Salesforce evaluates whether:
   - The user's **Profile** is in the app's **Selected Profiles**, **OR**
   - The user is assigned any **Permission Set** in the app's **Selected Permission Sets**.
3. **If a match is found:** The consent screen is skipped entirely, and Salesforce immediately issues the authorization code.
4. **If no match is found:** Salesforce refuses the authorization request with:  
   `error=access_denied` (`"error_description=user is not admin approved"`).
