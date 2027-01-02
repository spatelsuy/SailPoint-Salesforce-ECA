# SailPoint and Salesforce Integration: Step-by-Step Setup & Simulation Guide

This comprehensive guide details how to configure SailPoint's External Client App (ECA) within Salesforce and simulate how SailPoint Identity Security Cloud (ISC) authorizes with Salesforce using OAuth 2.0 Authorization Code with PKCE.

> **Note:** This simulation uses a Developer Edition Salesforce org and a local test client (`mini_isc.py`). No live SailPoint ISC tenant is required for these tests.

---

## Contents

1. [Architecture Overview & Documentation References](#architecture-overview)
2. [License, Profile & Permission Set Rationale](#why-this-license-profile-and-permission-set)
3. [Step 1: Create the Developer Edition Org](#1-create-the-developer-edition-org)
4. [Step 2: Install SailPoint's ECA Package](#2-install-sailpoints-eca)
5. [Step 3: Configure SailPoint's ECA Policies](#3-configure-sailpoints-eca)
6. [Step 4: Create Integration User & Test ECA](#4-integration-user-and-test-eca)
7. [Step 5: Run the Initial Simulation with mini_isc.py](#5-run-the-simulation-with-mini_iscpy)
8. [Step 6: Testing Scenarios & Policy Verification](#6-testing-scenarios--policy-verification)
9. [Step 7: Enterprise Integration: Configuring Permissions](#7-enterprise-integration-configuring-permissions)
10. [Step 8: Connecting from SailPoint ISC (Production Notes)](#8-connecting-from-sailpoint-isc-production-handover)

---

## Architecture Overview

| App | Used by | Client credentials | Callback |
|---|---|---|---|
| SailPoint External Client App (packaged) | SailPoint ISC | Managed by SailPoint | Set by SailPoint |
| ECA_Testing (local) | `mini_isc.py` | Yours | `http://localhost:1717/callback` |

The two apps are independent: each has its own credentials, callback and policies. Both use the same integration user and permission set, allowing `ECA_Testing` to test profile and permission set selection without needing a live SailPoint ISC tenant.

> For full sequence diagrams, decision trees, and RFC standards, see **[OAuth Authorization Flow & Decision Tree](authorization-flow.md)**.  
> For the complete policy truth table and testing matrix, see **[Testing Scenarios & Policy Matrix](testing-scenarios.md)**.

---

## Why this license, profile and permission set

In SailPoint's official connector documentation ([VA Connector](https://documentation.sailpoint.com/connectors/salesforce/va/help/required_permissions.html) and [SaaS Connector](https://documentation.sailpoint.com/connectors/salesforce/saas/help/required_permissions.html)), SailPoint's primary recommendation is to assign the integration service user a **System Administrator profile** on a standard Salesforce CRM license for initial setup ease, while allowing a custom profile as an alternative when organizational policies prohibit admin access.

In real-world enterprise environments, security teams enforce **least privilege** and strictly reject assigning over-privileged System Administrator accounts to integrations (to protect business data and prevent interactive UI logins).

| Our selection | Why |
|---|---|
| Salesforce Integration license | Intended for system-to-system accounts, not people |
| Salesforce API Only System Integrations profile | No Salesforce UI access; matches integration best practices |
| `SailPoint Integration` permission set | Approves the user on the app, and is the place to add only the permissions each operation needs |

**Before using it for real operations:**
- **Add permissions to SailPoint Integration:** Give the integration user the specific object/field access required by SailPoint operations, and test each task in sandbox.
- **Consider newer profile:** Salesforce has replaced "Salesforce API Only System Integrations" with "Minimum Access - API Only Integrations" in recent releases.

---

## 1. Create the Developer Edition org

A. Go to [developer.salesforce.com/signup](https://developer.salesforce.com/signup), fill in the form and select **Sign me up**.

<img src="../images/02-signup-filled.png" alt="signup filled" style="width: 70%; height: auto;" />  

B. Open the confirmation email **Welcome to Salesforce: Reset your password** received during sign-up and set your password.  
C. The email also contains your sandbox URL and admin username.  
D. Sign in as admin and complete identity verification to reach the home page. The home page looks like this.

<img src="../images/07-developer-home.png" alt="developer home" style="width: 70%; height: auto;" />

---

## 2. Install SailPoint's ECA

Open the **App Launcher**, choose **View All**, then **Visit AppExchange** (now AgentExchange).

<img src="../images/08-app-launcher.png" alt="app launcher" style="width: 70%; height: auto;" />

Search for **SailPoint**  
Open **SailPoint Identity Security for Salesforce** and select **Get It Now**.

<img src="../images/13-search-results.png" alt="search results" style="width: 70%; height: auto;" />

<img src="../images/14-listing.png" alt="listing" style="width: 70%; height: auto;" />

Follow the prompts to log in via Trailblazer.me with your Salesforce admin account.

Choose your org, accept the terms, select **Confirm and Install**, and log in again if asked.

<img src="../images/20-choose-org.png" alt="choose org" style="width: 70%; height: auto;" />

<img src="../images/21-confirm-install.png" alt="confirm install" style="width: 70%; height: auto;" />

Choose **Install for Specific Profiles**.  
On the profile list find **Salesforce API Only System Integrations** and change its access from **No Access** to **Full Access**, and leave the other profiles as they are. Then continue the installation.

> *Note:* **Full Access** here applies to the contents of SailPoint's package. It does not make the user an administrator, and it is separate from the app's OAuth policy.

<img src="../images/23-install-access.png" alt="install access" style="width: 70%; height: auto;" />

<img src="../images/24-install-complete.png" alt="install complete" style="width: 70%; height: auto;" />\

Confirm the package is installed under **Setup > Installed Packages** (Version 1.0.1):
<img src="../images/25-installed-packages.png" alt="installed packages" style="width: 70%; height: auto;" />

---

## 3. Configure SailPoint's ECA

Go to **Setup > Apps > External Client Apps > External Client App Manager**.  
Open **SailPoint External Client App**.

<img src="../images/27-app-manager.png" alt="app manager" style="width: 70%; height: auto;" />

<img src="../images/28-sailpoint-app.png" alt="sailpoint app" style="width: 70%; height: auto;" />\

Select **Edit**. Under **OAuth Policies**, set **Permitted Users** to **Admin approved users are pre-authorized**.
> **Why pre-authorized:** The admin approves users in advance by configuring approved Profiles or Permission Sets on the app. During authorization, Salesforce checks whether the authenticating integration user matches an approved Profile or Permission Set; if matched, the interactive **Allow Access?** consent screen is skipped and tokens are issued automatically.

<img src="../images/29-permitted-users.png" alt="permitted users" style="width: 70%; height: auto;" />\

Under **App Policies**, select the profile **Salesforce API Only System Integrations**, then save.

<img src="../images/30-app-policies-before.png" alt="app policies before" style="width: 70%; height: auto;" />

### Create Permission Set

Go to **Setup > Permission Sets > New**. Name it `SailPoint Integration`, leave License as **--None--** and save.

<img src="../images/31-permission-sets.png" alt="permission sets" style="width: 70%; height: auto;" />

<img src="../images/32-new-permission-set.png" alt="new permission set" style="width: 70%; height: auto;" />

<img src="../images/33-permission-set.png" alt="permission set" style="width: 70%; height: auto;" />

The empty permission set does not grant data access. For your SailPoint ISC integration, add the required permissions under **Object Settings**.

<img src="../images/34-object-settings.png" alt="object settings" style="width: 70%; height: auto;" />

Now add `SailPoint Integration` to the app's **Selected Permission Sets** and save.

<img src="../images/35-app-policies-selected.png" alt="app policies selected" style="width: 70%; height: auto;" />

<img src="../images/36-app-manager-preauthorized.png" alt="app manager preauthorized" style="width: 70%; height: auto;" />\

>**Now SailPoint ECA is having following**:\
Permitted User: Admin approved users are pre-authorized\
Profile: Salesforce API Only System Integration\
Permission: SailPoint Integration

---

## 4. Integration user and test ECA (ECA_testing)

### Integration user

Go to **Setup > Users > New User**.

| Field | Value |
|---|---|
| User License | Salesforce Integration |
| Profile | Salesforce API Only System Integrations |
| Active | Checked |

<img src="../images/41-new-user.png" alt="new user" style="width: 70%; height: auto;" />

After saving, open the user and assign the permission set **SailPoint Integration** under **Permission Set Assignments**.

The user list displays your admin as **System Administrator** and the new user with the API Only profile:

<img src="../images/46-user-list.png" alt="user list" style="width: 70%; height: auto;" />

Set the password of the integration user from the confirmation email.

This below message is expected and confirms that direct access to the Salesforce Web UI is blocked for the integration user with API only profile (the user can still sign in via the browser on OAuth authorization pages):

<img src="../images/42-api-only-restricted.png" alt="api only restricted" style="width: 70%; height: auto;" />

### Test ECA (ECA_Testing)

In **External Client App Manager**, select **New External Client App** and name it  `ECA_Testing` with Distribution State **Local**.

<img src="../images/37-new-local-app.png" alt="new local app" style="width: 70%; height: auto;" />\

Select **Enable OAuth** and set:

| Setting | Value |
|---|---|
| Callback URL | `http://localhost:1717/callback` |
| Scopes | `api`, `refresh_token` |
| Flow Enablement boxes | All unchecked |
| PKCE | Required |

<img src="../images/38-enable-oauth.png-1.png" alt="enable oauth" style="width: 70%; height: auto;" />

<img src="../images/39-callback-scopes.png" alt="callback scopes" style="width: 70%; height: auto;" />

<img src="../images/40-saved-oauth.png" alt="saved oauth" style="width: 70%; height: auto;" />

Set its policies to **Admin approved users are pre-authorized**, with `SailPoint Integration` selected.

<img src="../images/45-test-app-policies.png" alt="test app policies" style="width: 70%; height: auto;" />

Copy the **Consumer Key** (and secret, if required) from **Settings > OAuth Settings > Consumer Key and Secret**.

---

## 5. Run the simulation with mini_isc.py

With the External Client App (`ECA_Testing`) and integration user configured, you can now run `mini_isc.py` to test the end-to-end OAuth 2.0 PKCE flow.

> **Architecture Reference:**
> For script execution logic and local callback handling, see the **[Execution Flowchart](mini_isc_flowchart.md)** and **[Sequence Diagram](mini_isc_sequence.md)**.

### A. Execute the Script

Run the client from your root repository using Python 3.8+ (no third-party packages required):

```bash
# Windows
py mini_isc.py

# macOS / Linux
python3 mini_isc.py
```

When prompted, enter your connection details:

| Prompt | Value to Enter |
|---|---|
| `host_name` | Your Salesforce My Domain URL (e.g. `yourorg.my.salesforce.com`, without `https://`) |
| `Consumer Key` | The Consumer Key copied from `ECA_Testing` OAuth Settings |
| `Consumer Secret` | Press Enter (leave blank if secret is not required by the app) |

### B. Sign In and Authorize via Browser

1. The script starts a temporary local HTTP server on `http://localhost:1717` and prints an authorization URL containing the PKCE code challenge.
2. Copy and open the printed authorization URL in a **private / incognito browser window** (to ensure you do not reuse an active admin session).
3. Sign in using your **integration user** credentials.
4. If prompted with the OAuth consent screen, select **Allow**.


### C. Observe the Execution Output

Once authorized, Salesforce redirects the browser to `http://localhost:1717/callback` with an authorization code. The script captures the code, completes the token exchange, queries user identity and active users, and validates token refresh.


### D. Audit Login Events in Salesforce Setup

To verify how Salesforce audits these authentication events, navigate to **Setup > Users > Login History** in your Salesforce org. In the **Login Type** column, you will see two types of entries:

- **Browser Sign-In (`Remote Access Client`):** Logs the integration user signing into the browser login page during the authorization step.
- **OAuth 2.0 API Calls (`Remote Access 2.0`):** Logs the script's automated token exchange and REST API requests, displaying the application name (`ECA_Testing`), client platform (`Python`), and source IP address.

Example:  
<img src="../images/48-login-history.png" alt="login history" style="width: 70%; height: auto;" />

---

## 6. Testing Scenarios & Policy Verification

To evaluate how profile and permission set configurations impact pre-authorization, least-privilege security, and API execution, all test cases, truth tables, and observed results are maintained in the dedicated test documentation:

> **Full Test Matrix & Verified Results:**
> For the complete truth table, security analysis, least-privilege best practices, and verified API execution logs across all 6 test combinations, refer to **[Testing Scenarios & Policy Matrix](testing-scenarios.md)**.

---

## 7. Enterprise Integration: Configuring Permissions

Establishing the OAuth connection only proves that SailPoint can authenticate. To achieve business functionality, for example managing Salesforce accounts and entitlements requires granting explicit object-level (CRUD), field-level (FLS), and system permissions to the **`SailPoint Integration`** permission set.

### Baseline Profile and App-Specific Permissions (Least-Privilege Model)

When adopting least-privilege architecture:
- **Profile (`Salesforce API Only System Integrations`):** Provides fixed, generic baseline API capabilities (blocks interactive Web UI portal access and permits basic identity and directory queries). Any service account assigned this profile can authenticate via API and perform basic connectivity operations. Ensure it does not violate the least privilege of your SailPoint ISC integration: the profile alone should not grant access to business functionality or operations that are ISC-specific. If you cannot achieve least privilege with this profile in your org, select an appropriate alternative or leave the app's *Selected Profiles* policy empty and design the permission set accordingly.
- **Dedicated Permission Set (`SailPoint Integration`):** Serves as the container for business-specific permissions required by SailPoint ISC. App-specific lifecycle operations (such as user provisioning, assigning permission sets, or deactivating accounts) are granted exclusively through this permission set to ensure that only designated SailPoint integration accounts can perform full administrative operations.

### Configuring Specific Salesforce Permissions for Production

For real-world operations, administrators should refer official SailPoint connector documentation to configure the exact object, field, and system permissions needed in the `SailPoint Integration` permission set based on organization's operational scope:

- 📖 **[SailPoint Required Permissions — Virtual Appliance (VA) Connector](https://documentation.sailpoint.com/connectors/salesforce/va/help/required_permissions.html)**
- 📖 **[SailPoint Required Permissions — SaaS Connector](https://documentation.sailpoint.com/connectors/salesforce/saas/help/required_permissions.html)**

---

## 8. Connecting from SailPoint ISC (Production Handover)

When moving to a real SailPoint ISC environment:

1. In the ISC Salesforce source, enable **Enable External Client App (ECA)**.
2. Under Client configuration in SailPoint ISC, add key `host_name` with your Salesforce domain (without `https://`).
3. Click **Authorize** and sign in as the integration user.
4. Run **Test Connection**, then test aggregation and provisioning in sandbox.

