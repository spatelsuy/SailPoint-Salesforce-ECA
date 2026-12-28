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
 
1. [How it works](#how-it-works) and [why this selection](#why-this-license-profile-and-permission-set)
2. [Create the Developer Edition org](#1-create-the-developer-edition-org)
3. [Install SailPoint's ECA](#2-install-sailpoints-eca)
4. [Configure SailPoint's ECA](#3-configure-sailpoints-eca)
5. [Create the simulation ECA](#4-create-a-local-test-eca)
6. [Create the integration user](#5-create-the-integration-user)
7. [Run the simulation](#6-run-the-simulation-with-mini_iscpy)
8. [Approval scenarios](#approval-scenarios)
9. [Permissions for operations](#permissions-for-operations)
10. [Connect from ISC](#7-connect-from-sailpoint-isc-not-tested)
11. [Security notes](#security-notes) and [troubleshooting](#troubleshooting)
 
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
 
## Why this license, profile and permission set
 
SailPoint's [required permissions page](https://documentation.sailpoint.com/connectors/salesforce/va/help/required_permissions.html) (VA-based connector) recommends a System Administrator profile, and allows a custom profile where organizational policy prohibits that. It also says most users need a standard Salesforce user license. We read that statement as being about ordinary users, not a requirement for the connector's account. This is our interpretation.
 
Although SailPoint's general recommendation is a System Administrator profile, many organizations may not accept it. It carries the highest level of privilege, and corporate security policy typically follows **least privilege**: an integration account gets only the access it needs. SailPoint's page allows for this by offering a custom profile as the alternative. Our selection follows that principle.
 
| Our selection | Why |
|---|---|
| Salesforce Integration license | Intended for system-to-system accounts, not people |
| Salesforce API Only System Integrations profile | No Salesforce UI access; matches the work setup instructions |
| `SailPoint Integration` permission set | Approves the user on the app, and is the place to add only the permissions each operation needs |
 
**How this differs from SailPoint's page:** the page does not mention this license or profile. SailPoint's custom-profile alternative asks for full access to a list of objects for most operations. Our permission set is empty, so this setup does **not** meet that requirement yet; it covers the connectivity test only.
 
**Before using it for real operations:**
 
- Grant the access SailPoint lists, as far as the Integration license allows, and test each operation from ISC.
- If the license cannot grant a required permission, use a standard Salesforce license with a restricted custom profile.
- Review the profile choice: Salesforce lists it as deprecated in favor of Minimum Access - API Only Integrations.
 
## 1. Create the Developer Edition org
 
Go to [developer.salesforce.com/signup](https://developer.salesforce.com/signup), fill in the form and select **Sign me up**.
 
![signup filled](images/02-signup-filled.png)
 
Open the confirmation email and set your password.
 
![set password](images/04-set-password.png)
 
Sign in as the admin and complete identity verification. You land on the Developer Edition home page.
 
![developer home](images/07-developer-home.png)
 
## 2. Install SailPoint's ECA
 
Open the **App Launcher**, choose **View All**, then **Visit AppExchange** (now AgentExchange).
 
![app launcher](images/08-app-launcher.png)
 
![all apps](images/09-all-apps.png)
 
![visit appexchange](images/10-visit-appexchange.png)
 
Search for **SailPoint**, open **SailPoint Identity Security for Salesforce** and select **Get It Now**.
 
![search sailpoint](images/12-search-sailpoint.png)
 
![search results](images/13-search-results.png)
 
![listing](images/14-listing.png)
 
Log in through Trailblazer.me, choosing **Salesforce**, and use your org's admin account. Select **Allow**.
 
![get started](images/15-get-started.png)
 
![trailblazer login](images/16-trailblazer-login.png)
 
![salesforce login](images/17-salesforce-login.png)
 
![admin password](images/18-admin-password.png)
 
![allow trailblazer](images/19-allow-trailblazer.png)
 
Choose your org, accept the terms, select **Confirm and Install**, and log in again if asked.
 
![choose org](images/20-choose-org.png)
 
![confirm install](images/21-confirm-install.png)
 
![install login](images/22-install-login.png)
 
This walkthrough chose **Install for Specific Profiles**. Follow your organization's standard. This choice is separate from the app's OAuth policy in the next section.
 
![install access](images/23-install-access.png)
 
![install complete](images/24-install-complete.png)
 
Confirm the package under **Setup** (gear icon) **> Installed Packages**. Version 1.0.1 was installed here.
 
![setup gear](images/26-setup-gear.png)
 
![installed packages](images/25-installed-packages.png)
 
## 3. Configure SailPoint's ECA
 
Go to **Setup > Apps > External Client Apps > External Client App Manager** and open **SailPoint External Client App**. It started as **All users can self-authorize**.
 
![app manager](images/27-app-manager.png)
 
![sailpoint app](images/28-sailpoint-app.png)
 
Select **Edit**. Under **OAuth Policies**, set **Permitted Users** to **Admin approved users are pre-authorized**. Under **App Policies**, select the profile **Salesforce API Only System Integrations**, then save.
 
![permitted users](images/29-permitted-users.png)
 
![app policies before](images/30-app-policies-before.png)
 
### Permission set
 
Go to **Setup > Permission Sets > New**. Name it `SailPoint Integration`, leave License as **--None--** and save.
 
![permission sets](images/31-permission-sets.png)
 
![new permission set](images/32-new-permission-set.png)
 
![permission set](images/33-permission-set.png)
 
An empty permission set grants no data access. For real ISC operations, add the permissions SailPoint requires: see [SailPoint's required permissions](https://documentation.sailpoint.com/connectors/salesforce/va/help/required_permissions.html) (check that the page matches your connector type). Object permissions are under **Object Settings**. None were added for this connection test.
 
![object settings](images/34-object-settings.png)
 
Add `SailPoint Integration` to the app's **Selected Permission Sets** and save.
 
![app policies selected](images/35-app-policies-selected.png)
 
![app manager preauthorized](images/36-app-manager-preauthorized.png)
 
> **Least privilege:** a user is approved by **either** a selected profile **or** a selected permission set. These screenshots select both, so every user with that profile is approved. To limit access to assigned users only, **first assign the permission set to the integration user**, then remove the profile.
 
## 4. Create a local test ECA
 
You cannot use SailPoint's app from your own script: its callback and credentials belong to SailPoint. In **External Client App Manager**, select **New External Client App**. Name it `ECA_Testing`, with Distribution State **Local**.
 
![new local app](images/37-new-local-app.png)
 
Select **Enable OAuth** and set:
 
| Setting | Value |
|---|---|
| Callback URL | `http://localhost:1717/callback` |
| Scopes | `api`, `refresh_token` |
| Flow Enablement boxes | All unchecked |
| PKCE | Required |
 
![enable oauth](images/38-enable-oauth.png)
 
![callback scopes](images/39-callback-scopes.png)
 
![saved oauth](images/40-saved-oauth.png)
 
Set its policies the same way: **Admin approved users are pre-authorized**, with `SailPoint Integration` selected.
 
![test app policies](images/45-test-app-policies.png)
 
Copy the **Consumer Key** (and secret, if required) from **Settings > OAuth Settings > Consumer Key and Secret**. Never commit them.
 
## 5. Create the integration user
 
Go to **Setup > Users > New User**. Use a username different from your admin's.
 
| Field | Value |
|---|---|
| User License | Salesforce Integration |
| Profile | Salesforce API Only System Integrations |
| Active | Checked |
 
![new user](images/41-new-user.png)
 
Salesforce lists this profile as deprecated in favor of **Minimum Access - API Only Integrations**, which was not tested here.
 
After saving, open the user and:
 
- add the permission set license **Salesforce API Integration**;
- assign the permission set **SailPoint Integration**.
 
> **As tested:** `SailPoint Integration` was **not** assigned to the user. Authorization succeeded because the user's profile is selected on the app. Assigning the permission set is needed if you approve users by permission set only.
 
![no permission set assigned](images/47-no-permission-set-assigned.png)
 
The user list should show your admin as **System Administrator** and the new user with the API Only profile:
 
![user list](images/46-user-list.png)
 
Set the password from the email. This message is expected and confirms that the user cannot use the Salesforce UI:
 
![api only restricted](images/42-api-only-restricted.png)
 
## 6. Run the simulation with mini_isc.py
 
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
 
![consent screen](images/43-consent-screen.png)
 
### Result
 
![script success](images/44-script-success.png)
 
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
 
![login history](images/48-login-history.png)
 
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
 
![permission set assigned](images/49-permission-set-assigned.png)
 
![scenario 2 policy](images/50-scenario2-policy.png)
 
![scenario 2 result](images/51-scenario2-result.png)
 
### Scenario 3: permission set only
 
![scenario 3 policy](images/52-scenario3-policy.png)
 
### Scenario 4: assignment removed
 
![no permission set assigned](images/47-no-permission-set-assigned.png)
 
![scenario 4 result](images/53-scenario4-result.png)
 
## Permissions for operations
 
Allowing the connection does not grant permission to manage Salesforce. For each operation required from SailPoint ISC, add the necessary object, field and system permissions to `SailPoint Integration`, or another permission set, and keep it assigned to the integration user. Grant only what each operation needs, and test it in a sandbox.
 
`SailPoint Integration` was empty in this simulation. The Integration license may restrict some permissions. New operations or platform changes require retesting.
 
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
 
## References
 
SailPoint documentation for the VA-based Salesforce connector. Check that it matches your connector type.
 
- [Salesforce Required Permissions](https://documentation.sailpoint.com/connectors/salesforce/va/help/required_permissions.html)
- [Configuring Salesforce ECA Authentication](https://documentation.sailpoint.com/connectors/salesforce/va/help/configuring_eca_authentication.html)
- [Connecting SailPoint and Salesforce](https://documentation.sailpoint.com/connectors/salesforce/va/help/connecting.html)
 
