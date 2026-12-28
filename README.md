# SailPoint ISC and Salesforce: External Client App (ECA) setup and test

This guide installs SailPoint's ECA in a Salesforce Developer Edition org, creates an API Only integration user, and tests the OAuth 2.0 Authorization Code flow with a small Python client.

**Scope:** no SailPoint ISC tenant was used. SailPoint's ECA is installed and configured, but authorization from ISC, aggregation and provisioning are **not tested**. The OAuth test uses a separate local ECA.

Account names, org addresses, keys and emails are blacked out in the screenshots.

## Contents

1. [How it works](#how-it-works)
2. [Create the Developer Edition org](#1-create-the-developer-edition-org)
3. [Install SailPoint's ECA](#2-install-sailpoints-eca)
4. [Configure SailPoint's ECA](#3-configure-sailpoints-eca)
5. [Create a local test ECA](#4-create-a-local-test-eca)
6. [Create the integration user](#5-create-the-integration-user)
7. [Test with Python](#6-test-with-python) and [approval scenarios](#approval-scenarios)
8. [Connect from ISC](#7-connect-from-sailpoint-isc-not-tested)
9. [Security notes and troubleshooting](#security-notes)

## How it works

| App | Used by | Client credentials | Callback |
|---|---|---|---|
| SailPoint External Client App (packaged) | SailPoint ISC | Managed by SailPoint | Set by SailPoint |
| ECA_Testing (local) | `mini_isc.py` | Yours | `http://localhost:1717/callback` |

The two apps are independent. They can share the same integration user and permission set.

```mermaid
sequenceDiagram
    participant C as Client (ISC or mini_isc.py)
    participant B as Browser
    participant S as Salesforce
    C->>B: Authorization URL (client_id, PKCE challenge)
    B->>S: Integration user signs in
    S->>B: Redirect with authorization code
    B->>C: Code arrives at the callback
    C->>S: Code + PKCE verifier (+ secret if required)
    S->>C: Access token and refresh token
    C->>S: API call with access token
```

## 1. Create the Developer Edition org

Go to [developer.salesforce.com/signup](https://developer.salesforce.com/signup), fill in the form and select **Sign me up**.

![signup blank](ss-eca/images/01-signup-blank.png)

![signup filled](ss-eca/images/02-signup-filled.png)

![signup check email](ss-eca/images/03-signup-check-email.png)

Open the confirmation email, set your password, sign in as the admin and complete identity verification.

![set password](ss-eca/images/04-set-password.png)

![admin login](ss-eca/images/05-admin-login.png)

![verify identity](ss-eca/images/06-verify-identity.png)

![developer home](ss-eca/images/07-developer-home.png)

## 2. Install SailPoint's ECA

Open the **App Launcher**, choose **View All**, then **Visit AppExchange** (now AgentExchange).

![app launcher](ss-eca/images/08-app-launcher.png)

![all apps](ss-eca/images/09-all-apps.png)

![visit appexchange](ss-eca/images/10-visit-appexchange.png)

![agentexchange home](ss-eca/images/11-agentexchange-home.png)

Search for **SailPoint**, open **SailPoint Identity Security for Salesforce** and select **Get It Now**.

![search sailpoint](ss-eca/images/12-search-sailpoint.png)

![search results](ss-eca/images/13-search-results.png)

![listing](ss-eca/images/14-listing.png)

Log in through Trailblazer.me, choosing **Salesforce**, and use your org's admin account. Select **Allow**.

![get started](ss-eca/images/15-get-started.png)

![trailblazer login](ss-eca/images/16-trailblazer-login.png)

![salesforce login](ss-eca/images/17-salesforce-login.png)

![admin password](ss-eca/images/18-admin-password.png)

![allow trailblazer](ss-eca/images/19-allow-trailblazer.png)

Choose your org, accept the terms, select **Confirm and Install**, and log in again if asked.

![choose org](ss-eca/images/20-choose-org.png)

![confirm install](ss-eca/images/21-confirm-install.png)

![install login](ss-eca/images/22-install-login.png)

This walkthrough chose **Install for Specific Profiles**. Follow your organization's standard. This choice is separate from the app's OAuth policy in the next section.

![install access](ss-eca/images/23-install-access.png)

![install complete](ss-eca/images/24-install-complete.png)

Confirm the package under **Setup** (gear icon) **> Installed Packages**. Version 1.0.1 was installed here.

![setup gear](ss-eca/images/26-setup-gear.png)

![installed packages](ss-eca/images/25-installed-packages.png)

## 3. Configure SailPoint's ECA

Go to **Setup > Apps > External Client Apps > External Client App Manager** and open **SailPoint External Client App**. It started as **All users can self-authorize**.

![app manager](ss-eca/images/27-app-manager.png)

![sailpoint app](ss-eca/images/28-sailpoint-app.png)

Select **Edit**. Under **OAuth Policies**, set **Permitted Users** to **Admin approved users are pre-authorized**. Under **App Policies**, select the profile **Salesforce API Only System Integrations**, then save.

![permitted users](ss-eca/images/29-permitted-users.png)

![app policies before](ss-eca/images/30-app-policies-before.png)

### Permission set

Go to **Setup > Permission Sets > New**. Name it `SailPoint Integration`, leave License as **--None--** and save.

![permission sets](ss-eca/images/31-permission-sets.png)

![new permission set](ss-eca/images/32-new-permission-set.png)

![permission set](ss-eca/images/33-permission-set.png)

An empty permission set grants no data access. For real ISC operations, add the permissions SailPoint requires: see [SailPoint's required permissions](https://documentation.sailpoint.com/connectors/salesforce/va/help/required_permissions.html) (check that the page matches your connector type). Object permissions are under **Object Settings**. None were added for this connection test.

![object settings](ss-eca/images/34-object-settings.png)

Add `SailPoint Integration` to the app's **Selected Permission Sets** and save.

![app policies selected](ss-eca/images/35-app-policies-selected.png)

![app manager preauthorized](ss-eca/images/36-app-manager-preauthorized.png)

> **Least privilege:** a user is approved by **either** a selected profile **or** a selected permission set. These screenshots select both, so every user with that profile is approved. To limit access to assigned users only, **first assign the permission set to the integration user**, then remove the profile.

## 4. Create a local test ECA

You cannot use SailPoint's app from your own script: its callback and credentials belong to SailPoint. In **External Client App Manager**, select **New External Client App**. Name it `ECA_Testing`, with Distribution State **Local**.

![new local app](ss-eca/images/37-new-local-app.png)

Select **Enable OAuth** and set:

| Setting | Value |
|---|---|
| Callback URL | `http://localhost:1717/callback` |
| Scopes | `api`, `refresh_token` |
| Flow Enablement boxes | All unchecked |
| PKCE | Required |

![enable oauth](ss-eca/images/38-enable-oauth.png)

![callback scopes](ss-eca/images/39-callback-scopes.png)

![saved oauth](ss-eca/images/40-saved-oauth.png)

Set its policies the same way: **Admin approved users are pre-authorized**, with `SailPoint Integration` selected.

![test app policies](ss-eca/images/45-test-app-policies.png)

Copy the **Consumer Key** (and secret, if required) from **Settings > OAuth Settings > Consumer Key and Secret**. Never commit them.

## 5. Create the integration user

Go to **Setup > Users > New User**. Use a username different from your admin's.

| Field | Value |
|---|---|
| User License | Salesforce Integration |
| Profile | Salesforce API Only System Integrations |
| Active | Checked |

![new user](ss-eca/images/41-new-user.png)

Salesforce lists this profile as deprecated in favor of **Minimum Access - API Only Integrations**, which was not tested here.

After saving, open the user and:

- add the permission set license **Salesforce API Integration**;
- assign the permission set **SailPoint Integration**.

> **As tested:** `SailPoint Integration` was **not** assigned to the user. Authorization succeeded because the user's profile is selected on the app. Assigning the permission set is needed if you approve users by permission set only.

![no permission set assigned](ss-eca/images/47-no-permission-set-assigned.png)

The user list should show your admin as **System Administrator** and the new user with the API Only profile:

![user list](ss-eca/images/46-user-list.png)

Set the password from the email. This message is expected and confirms that the user cannot use the Salesforce UI:

![api only restricted](ss-eca/images/42-api-only-restricted.png)

## 6. Test with Python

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

![consent screen](ss-eca/images/43-consent-screen.png)

### Result

![script success](ss-eca/images/44-script-success.png)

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

![login history](ss-eca/images/48-login-history.png)

## Approval scenarios

All four runs used `ECA_Testing` with **Admin approved users are pre-authorized** and the same API Only integration user.

| # | Selected on the app | `SailPoint Integration` assigned to user | Result |
|---|---|---|---|
| 1 | Profile and permission set | No | Success |
| 2 | Profile and permission set | Yes | Success |
| 3 | Permission set only | Yes | Success |
| 4 | Permission set only | No | **Refused**: user is not admin approved |

**Conclusion:** either the profile or an assigned permission set approves the user. To limit access to chosen accounts, select the permission set only and assign it to those users. SailPoint's packaged app follows its own policy settings, which were not tested from ISC.

### Scenario 2: profile and permission set

![permission set assigned](ss-eca/images/49-permission-set-assigned.png)

![scenario 2 policy](ss-eca/images/50-scenario2-policy.png)

![scenario 2 result](ss-eca/images/51-scenario2-result.png)

### Scenario 3: permission set only

![scenario 3 policy](ss-eca/images/52-scenario3-policy.png)

### Scenario 4: assignment removed

![no permission set assigned](ss-eca/images/47-no-permission-set-assigned.png)

![scenario 4 result](ss-eca/images/53-scenario4-result.png)

## 7. Connect from SailPoint ISC (not tested)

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
