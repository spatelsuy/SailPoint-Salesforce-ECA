# mini_isc.py flow chart

For the sequence diagram, see [mini_isc_sequence.md](mini_isc_sequence.md).

```mermaid
flowchart TD
    A([Start]) --> B[/Input: host, Consumer Key, Consumer Secret/]
    B --> C[Generate PKCE verifier, challenge and random state]
    C --> D[Start local server on localhost:1717]
    D --> E[Print Salesforce authorize URL]
    E --> F[User opens URL in private window and signs in]
    F --> G[Salesforce redirects to localhost:1717/callback?code&state]
    G --> H[Callback handler stores query params in result]
    H --> I{state matches<br/>and code present?}
    I -- No --> X1([Exit: Authorization failed])
    I -- Yes --> J[1. Authorization code received]
    J --> K[POST /services/oauth2/token<br/>grant_type=authorization_code + code_verifier]
    K --> L{HTTP OK?}
    L -- No --> X2([Exit: FAILED code, body])
    L -- Yes --> M[2. Access token received]
    M --> N[GET instance_url/services/oauth2/userinfo<br/>Bearer access_token]
    N --> O[3. API call succeeded as preferred_username]
    O --> O2[SOQL Query Active Users<br/>GET /services/data/v60.0/query?q=SELECT...User]
    O2 --> P{refresh_token<br/>in response?}
    P -- Yes --> Q[POST /services/oauth2/token<br/>grant_type=refresh_token]
    Q --> R[4. Refresh token works]
    P -- No --> S[4. No refresh token: check refresh_token scope]
    R --> Z([End])
    S --> Z
```
