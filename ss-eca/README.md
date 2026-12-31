# SailPoint and Salesforce integration: a simulation with mini_isc.py

This guide simulates how SailPoint Identity Security Cloud (ISC) authorizes with Salesforce through an External Client App (ECA), using OAuth 2.0 Authorization Code. **No ISC tenant was used.**

**What is being tested:** an ECA setup using an integration user with the **Salesforce API Only System Integrations** profile and a `SailPoint Integration` permission set that is **currently empty**. This initial connectivity test covers the OAuth 2.0 Authorization Code flow: getting an authorization code, access token and refresh token. It also makes one user information API call and uses the refresh token once. It does not test permissions for managing Salesforce data.

| Component in actual integration | What this guide uses | How it was covered |
|---|---|---|
| Salesforce org | Developer Edition org | Real Salesforce |
| SailPoint External Client App | Installed and configured | Real package, never authorized |
| SailPoint External Client App, at sign-in | `ECA_Testing` (local app) | Simulated |
| SailPoint ISC | `mini_isc.py` | Simulated |
| Integration user | API Only user | Real Salesforce user |
| Aggregation and provisioning | None | Not covered |

The simulation shows how, on the Salesforce side, the integration user, its profile, permission set assignment and the app's policy together decide whether the user can authorize the app. The same steps have **not** been tested from SailPoint ISC in this guide.

Account names, org addresses, keys and emails are blacked out in the screenshots.

## Contents

1. [How it works](#how-it-works) and [why this selection](#why-this-license-profile-and-permission-set), with the [OAuth standard](#the-standard-oauth-20-authorization-code)
2. [Create the Developer Edition org](#1-create-the-developer-edition-org)
3. [Install SailPoint's ECA](#2-install-sailpoints-eca)
4. [Configure SailPoint's ECA](#3-configure-sailpoints-eca)
5. [Integration user and test ECA](#4-integration-user-and-test-eca)
6. [Run the simulation](#5-run-the-simulation-with-mini_iscpy)
7. [Testing scenarios](#testing-scenarios-who-can-access-the-app)
8. [Permissions for operations](#permissions-for-operations)
9. [Connect from ISC](#6-connect-from-sailpoint-isc-not-tested)
10. [Security notes](#security-notes) and [troubleshooting](#troubleshooting)

## How it works

| App | Used by | Client credentials | Callback |
|---|---|---|---|
| SailPoint External Client App (packaged) | SailPoint ISC | Managed by SailPoint | Set by SailPoint |
| ECA_Testing (local) | `mini_isc.py` | Yours | `http://localhost:1717/callback` |

The two apps are independent: each has its own credentials, callback and policies. Both can use the same integration user and permission set, so `ECA_Testing` can show how profile and permission set selection affects authorization without SailPoint ISC.

The browser is part of the real ISC flow too: selecting **Authorize** opens Salesforce's login page, so ISC never sees the password. Once tokens are issued, API calls and refresh happen without a browser.

```mermaid
sequenceDiagram
    participant C as Client (ISC or mini_isc.py)
    participant B as Admin's browser (sign-in only)
    participant S as Salesforce
    C->>B: Authorization URL (client_id, PKCE challenge)
    B->>S: Integration user signs in
    S->>B: Redirect with authorization code
    B->>C: Code arrives at the callback
    C->>S: Code + PKCE verifier (+ secret if required)
    S->>C: Access token and refresh token
    C->>S: API call with access token
```

## The standard: OAuth 2.0 Authorization Code

The ECA here uses the OAuth 2.0 **Authorization Code** grant.

- **Authentication:** Salesforce verifies who the user is. If the browser already has a valid session, the login screen may not appear. Use a private window so the intended user signs in.
- **Authorization:** the app is permitted to act for that user, either by the user on the consent screen or in advance by an admin.

| Specification | Covers |
|---|---|
| [RFC 6749, section 4.1](https://www.rfc-editor.org/rfc/rfc6749#section-4.1) | Authorization Code grant |
| [RFC 7636](https://www.rfc-editor.org/rfc/rfc7636) | PKCE, which protects the authorization code |
| [RFC 9700](https://www.rfc-editor.org/rfc/rfc9700) | OAuth 2.0 security best current practice |
| [OpenID Connect Core 1.0](https://openid.net/specs/openid-connect-core-1_0.html) | OIDC, an identity layer on top of OAuth 2.0 |

## Why this license, profile and permission set

SailPoint's [required permissions page](https://documentation.sailpoint.com/connectors/salesforce/va/help/required_permissions.html) (VA-based connector) recommends a System Administrator profile, and allows a custom profile where organizational policy prohibits that. It also says most users need a standard Salesforce user license. We read that statement as being about ordinary users, not a requirement for the connector's account. This is our interpretation.

SailPoint generally recommends a System Administrator profile. Many organizations may not accept this, because it has the highest level of access. They follow **least privilege**, which means an account gets only the access it needs. SailPoint also allows a custom profile for such cases, and our selection follows this principle.

| Our selection | Why |
|---|---|
| Salesforce Integration license | Intended for system-to-system accounts, not people |
| Salesforce API Only System Integrations profile | No Salesforce UI access; matches the work setup instructions |
| `SailPoint Integration` permission set | Approves the user on the app, and is the place to add only the permissions each operation needs |

**How this differs from SailPoint's page:** the page does not mention this license or profile. SailPoint's custom-profile alternative asks for full access to a list of objects for most operations. Our permission set is empty, so this setup does **not** meet that requirement yet; it covers the connectivity test only.

**Before using it for real operations:**

- **Add permissions:** give the integration user the access SailPoint lists, then test each task (such as creating or disabling a user) from ISC.
- **If a permission cannot be added:** the Integration license may not allow it. In that case, use a regular Salesforce license with a custom profile that has only the access needed.
- **Consider the newer profile:** Salesforce has replaced the "Salesforce API Only System Integrations" profile used here with "Minimum Access - API Only Integrations". Test the newer one for new setups.

## 1. Create the Developer Edition org

A. Go to [developer.salesforce.com/signup](https://developer.salesforce.com/signup), fill in the form and select **Sign me up**.

<img src="images/02-signup-filled.png" alt="signup filled" style="width: 70%; height: auto;" />

B. Open the confirmation email **Welcome to Salesforce: Reset your password** you have received as part of the sign up process and set your password.  
C. The email should have your sandbox URL and username also, which is admin user.  
D. Sign in (using the sandbox URL) as  admin and complete identity verification. You land on the Developer Edition home page.

<img src="images/07-developer-home.png" alt="developer home" style="width: 70%; height: auto;" />

## 2. Install SailPoint's ECA

Open the **App Launcher**, choose **View All**, then **Visit AppExchange** (now AgentExchange).

<img src="images/08-app-launcher.png" alt="app launcher" style="width: 70%; height: auto;" />

Search for **SailPoint**, open **SailPoint Identity Security for Salesforce** and select **Get It Now**.

<img src="images/13-search-results.png" alt="search results" style="width: 70%; height: auto;" />

<img src="images/14-listing.png" alt="listing" style="width: 70%; height: auto;" />

Follow the on-screen prompts to complete the login: choose **Salesforce** under Trailblazer.me, sign in with your **admin** account, and select **Allow**.

Choose your org, accept the terms, select **Confirm and Install**, and log in again if asked.

<img src="images/20-choose-org.png" alt="choose org" style="width: 70%; height: auto;" />

<img src="images/21-confirm-install.png" alt="confirm install" style="width: 70%; height: auto;" />

Choose **Install for Specific Profiles**. On the profile list find **Salesforce API Only System Integrations** and change its access from **No Access** to **Full Access**, and leave the other profiles as they are. Then continue the installation.

Note: **Full Access** here applies to the contents of SailPoint's package. It does not make the user an administrator, and it is separate from the app's OAuth policy in the next section.

<img src="images/23-install-access.png" alt="install access" style="width: 70%; height: auto;" />

<img src="images/24-install-complete.png" alt="install complete" style="width: 70%; height: auto;" />

Confirm the package is installed successfully: under **Setup > Installed Packages**. Version 1.0.1 is installed here.

<img src="images/25-installed-packages.png" alt="installed packages" style="width: 70%; height: auto;" />

## 3. Configure SailPoint's ECA

Go to **Setup > Apps > External Client Apps > External Client App Manager** and open **SailPoint External Client App**. It started as **All users can self-authorize**.

<img src="images/27-app-manager.png" alt="app manager" style="width: 70%; height: auto;" />

<img src="images/28-sailpoint-app.png" alt="sailpoint app" style="width: 70%; height: auto;" />

Select **Edit**. Under **OAuth Policies**, set **Permitted Users** to **Admin approved users are pre-authorized**.  
> **Why pre-authorized:** the admin approves users in advance, so the **Allow Access?** consent page is skipped. During authorization the user only enters their credentials and completes identity verification (MFA) if asked. It also limits the app to the approved users.

Under **App Policies**, select the profile **Salesforce API Only System Integrations**, then save.

<img src="images/29-permitted-users.png" alt="permitted users" style="width: 70%; height: auto;" />

<img src="images/30-app-policies-before.png" alt="app policies before" style="width: 70%; height: auto;" />

Let create a permission set and set-up the permission. 

### Permission set

Go to **Setup > Permission Sets > New**. Name it `SailPoint Integration`, leave License as **--None--** and save.

<img src="images/31-permission-sets.png" alt="permission sets" style="width: 70%; height: auto;" />

<img src="images/32-new-permission-set.png" alt="new permission set" style="width: 70%; height: auto;" />

<img src="images/33-permission-set.png" alt="permission set" style="width: 70%; height: auto;" />

The empty permission set grants no data access. For real ISC operations, add the permissions SailPoint requires: see [SailPoint's required permissions](https://documentation.sailpoint.com/connectors/salesforce/va/help/required_permissions.html) (check that the page matches your connector type). Object permissions are under **Object Settings**. None were added for this connection test.

<img src="images/34-object-settings.png" alt="object settings" style="width: 70%; height: auto;" />

Add `SailPoint Integration` to the app's **Selected Permission Sets** and save.

<img src="images/35-app-policies-selected.png" alt="app policies selected" style="width: 70%; height: auto;" />

<img src="images/36-app-manager-preauthorized.png" alt="app manager preauthorized" style="width: 70%; height: auto;" />

Basic setup selects both the profile and the permission set. What each one does is tested in [testing scenarios](#testing-scenarios-who-can-access-the-app).

**Basic setup of SailPoint's ECA on the Salesforce side is complete.** The real integration also needs an integration user, created in the next section.

## 4. Integration user and test ECA

The user is created here for test ECA for the simulation, but the steps are the same for the real integration with SailPoint ECA.

### Integration user

Go to **Setup > Users > New User**. Use a username different from your admin's.

| Field | Value |
|---|---|
| User License | Salesforce Integration |
| Profile | Salesforce API Only System Integrations |
| Active | Checked |

<img src="images/41-new-user.png" alt="new user" style="width: 70%; height: auto;" />

Salesforce lists this profile as deprecated in favor of **Minimum Access - API Only Integrations**, which was not tested here.

After saving, open the user and assign the permission set **SailPoint Integration** under **Permission Set Assignments**.

The user list should show your admin as **System Administrator** and the new user with the API Only profile:

<img src="images/46-user-list.png" alt="user list" style="width: 70%; height: auto;" />

Set the password from the email. This message is expected and confirms that the user cannot use the Salesforce UI:

<img src="images/42-api-only-restricted.png" alt="api only restricted" style="width: 70%; height: auto;" />

### Test ECA

SailPoint's ECA setup in Salesforce can be tested only from SailPoint ISC. To test the ECA concept that SailPoint uses, let's create our own ECA named `ECA_Testing`, with Distribution State **Local**. In **External Client App Manager**, select **New External Client App**.

<img src="images/37-new-local-app.png" alt="new local app" style="width: 70%; height: auto;" />

Select **Enable OAuth** and set:

| Setting | Value |
|---|---|
| Callback URL | `http://localhost:1717/callback` |
| Scopes | `api`, `refresh_token` |
| Flow Enablement boxes | All unchecked |
| PKCE | Required |

<img src="images/38-enable-oauth.png-1.png" alt="enable oauth" style="width: 70%; height: auto;" />

<img src="images/39-callback-scopes.png" alt="callback scopes" style="width: 70%; height: auto;" />

<img src="images/40-saved-oauth.png" alt="saved oauth" style="width: 70%; height: auto;" />

Set its policies the same way: **Admin approved users are pre-authorized**, with `SailPoint Integration` selected.

<img src="images/45-test-app-policies.png" alt="test app policies" style="width: 70%; height: auto;" />

Copy the **Consumer Key** (and secret, if required) from **Settings > OAuth Settings > Consumer Key and Secret**. Never commit them.

## 5. Run the simulation with mini_isc.py

You need Python 3.8 or later. No extra packages are needed. From the folder containing [`mini_isc.py`](mini_isc.py):

```
py mini_isc.py          # Windows
python3 mini_isc.py     # macOS / Linux
```

| Prompt | Enter |
|---|---|
| `host_name` | Your My Domain, once, without `https://` |
| Consumer Key | From `ECA_Testing` |
| Consumer Secret | Press Enter if the app does not require it |

Open the printed link in a **private window** and sign in as the **integration user**.

If Salesforce shows **Allow Access?**, the app is letting the user self-authorize. With pre-authorization in effect, you normally go straight to the "Done" page. The screen below lists what the app requests.

<img src="images/43-consent-screen.png" alt="consent screen" style="width: 70%; height: auto;" />

### Result

<img src="images/44-script-success.png" alt="script success" style="width: 70%; height: auto;" />

| Check | Result |
|---|---|
| UI access for the API Only user | Blocked |
| Authorization code | Received |
| Access token | Received |
| API call (`userinfo`) | Succeeded as the integration user |
| Refresh token | Worked |
| SailPoint ECA authorization from ISC | Not tested |
| Aggregation and provisioning | Not tested |

### Login History

The integration user's browser sign-in appears as **Remote Access Client**. The script's token requests appear as **Remote Access 2.0**, browser `Python`, application `ECA_Testing`. Usernames, IP address and org URL are blacked out; the other rows include admin and normal sign-ins.

<img src="images/48-login-history.png" alt="login history" style="width: 70%; height: auto;" />

## Testing scenarios: who can access the app

**Why test this:** during setup we selected both the "Salesforce API Only System Integrations" profile and the `SailPoint Integration` permission set on the app. These four tests show what each selection does.

All tests use `ECA_Testing` with **Admin approved users are pre-authorized** and the same integration user. After each change, save, wait a few minutes, run `mini_isc.py` and sign in in a new private window.

| Test | Selected on the app | Permission set assigned to user | Result |
|---|---|---|---|
| 1 | Profile and permission set | No | Allowed |
| 2 | Profile and permission set | Yes | Allowed |
| 3 | Permission set only | Yes | Allowed |
| 4 | Permission set only | No | **Refused** |

### Test 1: both selected, permission set not assigned

This is the setup as first run in [section 5](#5-run-the-simulation-with-mini_iscpy). `SailPoint Integration` was **not** assigned to the user at this point. The user was still **allowed**, because the profile is selected on the app. So the profile alone is enough.

### Test 2: both selected, permission set assigned

Assign `SailPoint Integration` to the user.

<img src="images/49-permission-set-assigned.png" alt="permission set assigned" style="width: 70%; height: auto;" />

<img src="images/50-scenario2-policy.png" alt="test 2 policy" style="width: 70%; height: auto;" />

Result: **allowed**.

<img src="images/51-scenario2-result.png" alt="test 2 result" style="width: 70%; height: auto;" />

### Test 3: permission set only

Remove the profile from **Selected Profiles** on the app.

<img src="images/52-scenario3-policy.png" alt="test 3 policy" style="width: 70%; height: auto;" />

Result: **allowed**, so the permission set alone is enough.

### Test 4: permission set only, assignment removed

Keep the app as in test 3 and remove the permission set assignment from the user.

<img src="images/47-no-permission-set-assigned.png" alt="no permission set assigned" style="width: 70%; height: auto;" />

Result: **refused**, "user is not admin approved".

<img src="images/53-scenario4-result.png" alt="test 4 result" style="width: 70%; height: auto;" />

### What we learned

Salesforce allows a user who matches **either** a selected profile **or** a selected permission set.

**Least privilege recommendation:** a profile can be shared by several accounts, so selecting it allows all of them. To allow only chosen accounts, assign `SailPoint Integration` to the SailPoint user first, then remove the profile from the app's **Selected Profiles**. This changes only the app's approval list. The user keeps the profile and its permissions.

Being allowed to authorize does not give permission to manage Salesforce. SailPoint's own app was not tested from ISC.

## Permissions for operations

Allowing the connection does not grant permission to manage Salesforce. For each operation required from SailPoint ISC, add the necessary object, field and system permissions to `SailPoint Integration`, or another permission set, and keep it assigned to the integration user. Grant only what each operation needs, and test it in a sandbox.

`SailPoint Integration` was empty in this simulation. The Integration license may restrict some permissions. New operations or platform changes require retesting.

## 6. Connect from SailPoint ISC (not tested)

After creating the integration user in Salesforce, give the ISC admin these details:

| Detail | Use in ISC |
|---|---|
| My Domain, without `https://` | Value of `host_name` |
| Integration username | Account to sign in with after selecting **Authorize** |

Do not send the password or MFA codes by email or chat. Use your organization's password vault, or have the account's custodian sign in during authorization.

Then, in ISC:

1. In the Salesforce source, turn on **Enable External Client App (ECA)**.
2. Under Client configuration, add the key `host_name` with your My Domain, without `https://`.
3. Select **Authorize** and sign in as the integration user.
4. Run **Test Connection**, then test aggregation, create, access changes and disable in a sandbox.

No Consumer Key or secret is entered: they belong to SailPoint's packaged app.

## Security notes

- Never commit the Consumer Secret, authorization codes or tokens.
- Use a dedicated integration user with only the permissions it needs.
- API Only blocks the UI, not API use by someone holding credentials or tokens. Monitor **Login History**.
- Disable `ECA_Testing` when testing ends.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Certificate warning with a doubled hostname | `host_name` was pasted twice; run again |
| `missing required code challenge` | The authorization URL has no PKCE values |
| Consent screen appears | Set the app to pre-authorized and save |
| User cannot authorize | Select the user's profile on the app, or select a permission set **and** assign it to the user |
| Cannot stop the script | Close the terminal window |

## References

SailPoint documentation for the VA-based Salesforce connector. Check that it matches your connector type.

- [Salesforce Required Permissions](https://documentation.sailpoint.com/connectors/salesforce/va/help/required_permissions.html)
- [Configuring Salesforce ECA Authentication](https://documentation.sailpoint.com/connectors/salesforce/va/help/configuring_eca_authentication.html)
- [Connecting SailPoint and Salesforce](https://documentation.sailpoint.com/connectors/salesforce/va/help/connecting.html)
