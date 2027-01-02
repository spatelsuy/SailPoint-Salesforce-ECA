# SailPoint ISC and Salesforce External Client App (ECA) Integration & Simulation

This repository documents the Salesforce configuration for SailPoint's External Client App (ECA) and provides a lightweight Python simulation (`mini_isc.py`) to test and analyze OAuth 2.0 Authorization Code with PKCE, app pre-authorization policies, and license/profile impacts without requiring a live SailPoint Identity Security Cloud (ISC) tenant.

---

## Simulation Context & What Is Being Tested

### 1. Two ECAs: Packaged vs. Local Simulation
- **SailPoint External Client App (Packaged):** Installed from AppExchange and configured with pre-authorization policies as required for real SailPoint ISC integrations. Because we do not have an active SailPoint ISC tenant, we do not initiate authorization through this app.
- **`ECA_Testing` (Local App):** A local External Client App created in the same org. It mirrors SailPoint's OAuth policies, scopes, and callback mechanism, allowing us to test and validate the exact authentication and consent flows using `mini_isc.py`.

### 2. Permissions: Pre-Authorization vs. Data Operations
- **The Profile (`Salesforce API Only System Integrations`):**
  - **What it provides:** Basic API access (`API Enabled`), allowing the user to complete OAuth token exchange and call baseline identity endpoints (such as `/services/oauth2/userinfo`).
  - **What it restricts:** Blocks direct access to the Salesforce Web UI (the user can authenticate on the OAuth sign-in page to authorize the app, but cannot log in directly to browse the Salesforce CRM portal).
  - **What it lacks:** Minimal to no object-level CRUD permissions on business objects.
- **The Permission Set (`SailPoint Integration`):**
  - **In this simulation:** Created **empty** with no object/field permissions. Its purpose here is strictly to test **app access policy / pre-authorization** (verifying how assigning or removing the permission set grants or denies OAuth authorization).
  - **In actual:** Administrators must grant specific object and system permissions (e.g. Read/Create/Edit on Users, Permission Set Assignments) based on their specific SailPoint ISC use cases (aggregation, provisioning, deactivation).

---

## Component Matrix

| Component | Actual SailPoint Integration | What This Repository Uses | Purpose in This Guide |
|---|---|---|---|
| **Salesforce Org** | Production / Sandbox Org | Developer Edition Org | Real Salesforce Environment |
| **Packaged ECA** | Installed from AppExchange | Installed & Configured | Setup documentation for SailPoint ECA |
| **OAuth Client** | SailPoint ISC Connector | `ECA_Testing` (Local ECA) + `mini_isc.py` | Simulates OAuth 2.0 PKCE flow & consent |
| **Integration User** | Dedicated System User | API Only Integration User | Validates license & profile restrictions |
| **Permission Set** | Scoped CRUD Permissions | Empty Permission Set | Validates app pre-authorization policies |
| **Data Operations** | Aggregation & Provisioning | None | Out of scope (requires live ISC tenant) |

---

## Architecture & OAuth Flow

The simulation implements the standard **OAuth 2.0 Authorization Code Grant with PKCE (RFC 7636)**:

```mermaid
sequenceDiagram
    participant C as Client (mini_isc.py or ISC)
    participant B as Admin's Browser (sign-in only)
    participant S as Salesforce
    C->>B: Authorization URL (client_id, PKCE challenge)
    B->>S: Integration user signs in (identity verification)
    S->>B: Redirect with authorization code
    B->>C: Code arrives at callback (redirect URI)
    C->>S: Code + PKCE verifier (+ secret if required)
    S->>C: Access token & Refresh token
    C->>S: API call with access token (userinfo)
```

> **Standards & Detailed Flow:**
> The integration adheres to **[RFC 6749](https://www.rfc-editor.org/rfc/rfc6749)** (OAuth 2.0), **[RFC 7636](https://www.rfc-editor.org/rfc/rfc7636)** (PKCE), **[RFC 6750](https://www.rfc-editor.org/rfc/rfc6750)** (Bearer Tokens), and **[RFC 9700](https://www.rfc-editor.org/rfc/rfc9700)** (Security BCP). For full decision tree diagrams, self-authorization vs. pre-authorization logic, and detailed RFC specifications, refer to **[OAuth Authorization Flow & Standards](docs/authorization-flow.md)**.

---

## Key Testing Scenarios & Least-Privilege Policy

When an External Client App is configured with **Admin approved users are pre-authorized**, Salesforce evaluates access across two layers:

- **The Profile (`Salesforce API Only System Integrations`):** Provides fixed, immutable baseline access (API-enabled, Web UI blocked, basic identity query) generic across all integration service accounts in the org.
- **The Permission Set (`SailPoint Integration` - Recommended):** Acts as the app-specific gatekeeper and privilege grant, pre-authorizing strictly designated accounts for this ECA and scoping specific data management permissions.

> **Detailed Policy Matrix & Verified Results:**
> For the all 6 verified test execution logs and security comparison, refer to **[Testing Scenarios & Policy Matrix](docs/testing-scenarios.md)**.

---

## Quick Start

### 1. Prerequisites
- Python 3.8 or later (standard library only; no `pip install` required).
- A Salesforce Developer Edition org with `ECA_Testing` created.

### 2. Running the Simulation
```bash
# Windows
py mini_isc.py

# macOS / Linux
python3 mini_isc.py
```

1. Enter your Salesforce My Domain (e.g. `yourorg.my.salesforce.com`).
2. Enter the **Consumer Key** from your `ECA_Testing` app.
3. Copy the link provided and Open in a **private browser window** and sign in as the **integration user**.
4. The script captures the callback, exchanges the code for access/refresh tokens, and calls the userinfo endpoint.

---

## Documentation Index

- **[Step-by-Step Setup Guide](docs/step-by-step-guide.md)** — Complete visual walkthrough with screenshots covering org setup, AppExchange ECA package installation, local test ECA configuration, and user creation.
- **[OAuth Authorization Flow](docs/authorization-flow.md)** — Clear decision tree and flowchart detailing how Salesforce evaluates Self-Authorization vs. Pre-Authorization.
- **[Testing Scenarios & Policy Matrix](docs/testing-scenarios.md)** — Complete truth table testing matrix of app policies vs. user profile/permission set assignments with verified execution logs.
- **[mini_isc.py Script Sequence Diagram](docs/mini_isc_sequence.md)** — Detailed technical sequence diagram of the local HTTP callback and token exchange.
- **[mini_isc.py Script Execution Flowchart](docs/mini_isc_flowchart.md)** — Logic flowchart of the Python test client.
- **[Production ISC & Security Notes](docs/step-by-step-guide.md#6-connect-from-sailpoint-isc-not-tested)** — Handover checklist for connecting from a live SailPoint ISC tenant.

---

## Security Best Practices

- **Credential Protection:** Never commit Consumer Secrets, authorization codes, or OAuth tokens into version control.
- **Dedicated Integration Account:** Always use a dedicated service account assigned the API-Only profile rather than an interactive human or administrator user.
- **Permission Set Pre-Authorization:** Control app access strictly through the dedicated `SailPoint Integration` permission set rather than broad profile selection.
- **Audit Logging:** Monitor Salesforce **Login History** regularly for `Remote Access 2.0` authentication events and client IP addresses.

---

## Official Documentation References

These standards and configuration steps are officially documented by Salesforce and SailPoint:

### Salesforce Official Documentation
- **[Salesforce Help — Enabling PKCE for OAuth for External Client and Connected Apps](https://help.salesforce.com/s/articleView?id=005316703&language=en_US&type=1)**
  Official notice mandating PKCE (RFC 7636) for all Salesforce client apps and ISV packages.
- **[Salesforce Developers — OAuth 2.0 Web Server Flow](https://developer.salesforce.com/docs/atlas.en-us.api_rest.meta/api_rest/intro_understanding_web_server_oauth_flow.htm)**
  Technical specification for Salesforce's Authorization Code and PKCE implementation.
- **[Salesforce Help — Create and Configure an External Client App](https://help.salesforce.com/s/articleView?id=xcloud.create_a_local_external_client_app.htm)**
  Configuration guide for ECA OAuth settings and policies.

### SailPoint Official Documentation
- **[SailPoint Connector Documentation — Configuring Salesforce ECA Authentication](https://documentation.sailpoint.com/connectors/salesforce/va/help/configuring_eca_authentication.html)**
  Official setup instructions for the SailPoint Salesforce connector using External Client Apps.
- **[SailPoint Connector Documentation — Required Salesforce Permissions (VA Connector)](https://documentation.sailpoint.com/connectors/salesforce/va/help/required_permissions.html)**
  Official list of required Salesforce profiles, system permissions, and object-level permissions for VA-based sources.
- **[SailPoint Connector Documentation — Required Salesforce Permissions (SaaS Connector)](https://documentation.sailpoint.com/connectors/salesforce/saas/help/required_permissions.html)**
  Official list of required Salesforce profiles, system permissions, and object-level permissions for SaaS sources.
- **[SailPoint Developer Community — Announcement: Salesforce External Client App is Now Available](https://developer.sailpoint.com/discuss/t/announcement-salesforce-external-client-app-is-now-available/214646)**
  Technical migration announcement detailing the OAuth 2.0 Authorization Code Grant with ECA.
