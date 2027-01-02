# External Client App (ECA) Testing Scenarios & Policy Matrix

This document provides the complete planned testing matrix and the verified empirical test results for Salesforce External Client App (ECA) OAuth policies and least-privilege access using [`mini_isc.py`](../mini_isc.py:1).

---

## Part I: Planned Testing Scenarios & Policy Matrix

### 1. High-Level Policy Truth Table (App Policy vs. User Assignment Matrix)

In Salesforce, **every user must have a Profile** (e.g. `Salesforce API Only System Integrations`). Therefore, the integration user always holds a Profile, and the user-side variable is Permission Set (e.g. `SailPoint Integration`) assigned or not.

When an External Client App is set to **`Admin approved users are pre-authorized`**, Salesforce evaluates authorization using an **OR logic**:
`Access Granted = (User Profile IN App Selected Profiles) OR (User Permission Set IN App Selected Permission Sets)`.

Below is the matrix of App Policy configurations vs. Integration User assignments:

| App: Profile | App: Permission | User: Profile | User: Permission | Consent Screen? | Expected Result | Evaluated Reason & Security Implication | Validated in Part II |
|:---:|:---:|:---:|:---:|:---:|:---:|---|:---:|
| Profile | Permission | Profile | No | N/A | Allowed | Overly Broad: Profile match alone grants authorization. | Test 2.1 / 3.1 |
| Profile | Permission | Profile | Permission | N/A | Allowed | Dual match: User satisfies both Profile and Permission Set policies. | Test 2.1 / 3.1 |
| No profile | Permission | Profile | No | N/A | Refused | User has API Profile but lacks required Permission Set (`user is not admin approved`). | Test 2.4 |
| No profile | Permission | Profile | Permission | N/A | Allowed | Least-Privilege Best Practice: Restricts authorization strictly to accounts holding the permission set. | Test 3.3 |
| Profile | No Permission | Profile | No | N/A | Allowed | Overly Broad: Profile match grants access. | Test 2.2 / 3.2 |
| Profile | No Permission | Profile | Permission | N/A | Allowed | Profile match satisfies policy. | Test 2.2 / 3.2** |
| No Profile | No Permission | Profile | No | N/A | Refused | App has an empty approval list (`user is not admin approved`). | Test 3.4 |

---

### 2. Self-Authorization Mode (`All users can self-authorize`)

When the External Client App's **Permitted Users** setting is configured as **`All users can self-authorize`**, Salesforce bypasses app-level pre-authorization policies (the *Selected Profiles* and *Selected Permission Sets* lists are ignored).

**All users can self-authorize Characteristics:**
- **Interactive Scope Consent:** On first authentication, the integration user is presented with the interactive `Allow Access?` consent dialog displaying requested OAuth scopes (`api`, `refresh_token`).
- **Persistent Grant:** Clicking **Allow** generates an active authorization grant stored on the user's profile under **OAuth Connected Apps**.
- **Scope of Access:** Any authenticated Salesforce user with API permissions can self-authorize unless restricted by IP or login hours.  


| App Permitted Users Setting | App Policies Configured | User Profile | User Perm Set Assigned? | Consent Displayed? | Expected Result | Validated in Part II |
|---|---|---|:---:|:---:|:---:|:---:|
| All users can self-authorize | **Ignored** (N/A) | API Only Profile | **Optional** (None) | **YES** (`Allow Access?`) | **Allowed** | **Test 1.1** |


---

## Part II: Test Results

Below are the empirical test executions using `mini_isc.py` against the Salesforce External Client App (**`ECA_Testing`**) and integration user. Each test captures the exact App Policy, User Policy, interactive consent behavior, visual snapshots, and terminal execution output.

---

### Test # 1.1: All Users Can Self-Authorize

- **App Permitted Users:** `All users can self-authorize`
- **App Policy:** **Ignored** (No app-level profile or permission set policy is required or evaluated)
- **User Policy / Assignment:** `Salesforce API Only System Integrations` profile, no permission assigned
- **Consent Screen Displayed?** **YES** (`Allow Access?` interactive OAuth consent prompt)
- **Observed Result:** **Allowed** — Code received, tokens exchanged, user identity resolved, and active user directory query succeeded (9 active users).

#### Snapshots from Test Execution:

1. **User Setup (Integration License & API Only Profile):**  
   <img src="../images/test-results/test1.1-user-license-profile.png" alt="Test 1.1 User License and Profile" style="width: 60%; height: auto;" />

2. **User Permission Sets (No Permission Set Assigned):**  
   <img src="../images/test-results/test1.1-user-no-permission-set.png" alt="Test 1.1 No Permission Set Assigned" style="width: 60%; height: auto;" />

3. **App Permitted Users Policy (`All users can self-authorize`):**  
   <img src="../images/test-results/test1.1-app-permitted-users-self-authorize.png" alt="Test 1.1 App Permitted Users Policy" style="width: 60%; height: auto;" />

4. **Interactive Consent Screen Displayed on Browser Login:**  
   <img src="../images/test-results/test1.1-oauth-consent-dialog.png" alt="Test 1.1 Interactive OAuth Consent Dialog" style="width: 25%; height: auto;" />

5. **Terminal Execution Output (`mini_isc.py`):**  
   <img src="../images/test-results/test1.1-terminal-execution-success.png" alt="Test 1.1 Terminal Execution Success" style="width: 60%; height: auto;" />

---

### Test # 3.4: Pre-Authorized with Empty Policies

- **App Permitted Users:** `Admin approved users are pre-authorized`
- **App Policy:** Selected Profiles = **None (Empty)** | Selected Permission Sets = **None (Empty)**
- **User Policy / Assignment:** `Salesforce API Only System Integrations` profile, permission set NOT assigned.
- **Consent Screen Displayed?** **N/A**
- **Observed Result:** **Refused** — Access denied (`user is not admin approved to access this app`).

#### Snapshots from Test Execution:

1. **User Setup (Associated OAuth App Revoked / Removed):**  
   <img src="../images/test-results/test3.4-user-oauth-revoked.png" alt="Test 3.4 User OAuth Consent Revoked" style="width: 60%; height: auto;" />

2. **App Permitted Users Setting (`Admin approved users are pre-authorized`):**  
   <img src="../images/test-results/test3.4-app-preauthorized-setting.png" alt="Test 3.4 App Pre-authorized Setting" style="width: 60%; height: auto;" />

3. **App Selected Profiles Policy (Empty):**  
   <img src="../images/test-results/test3.4-app-empty-profiles.png" alt="Test 3.4 Empty Profiles Policy" style="width: 60%; height: auto;" />

4. **App Selected Permission Sets Policy (Empty):**  
   <img src="../images/test-results/test3.4-app-empty-permsets.png" alt="Test 3.4 Empty Permission Sets Policy" style="width: 60%; height: auto;" />

5. **Browser Sign-In Access Notification:**  
   <img src="../images/test-results/test3.4-browser-access-denied.png" alt="Test 3.4 Browser Notification" style="width: 50%; height: auto;" />

6. **Terminal Execution Output (Access Denied):**  
   <img src="../images/test-results/test3.4-terminal-access-denied.png" alt="Test 3.4 Terminal Access Denied Output" style="width: 60%; height: auto;" />

```text
Authorization failed: user is not admin approved to access this app
```

---

### Test # 2.2 / 3.2: Profile-Based Pre-Authorization

- **App Permitted Users:** `Admin approved users are pre-authorized`
- **App Policy:** Selected Profiles = `Salesforce API Only System Integrations` | Selected Permission Sets = **None (Empty)**
- **User Policy / Assignment:** `Salesforce API Only System Integrations` profile, permission set NOT assigned.
- **Consent Screen Displayed?** **N/A**
- **Observed Result:** **Allowed** — Profile match granted authorization.
- **Security Assessment:** ✅ **Acceptable (Minimum Permission Profile).** The profile is generic, not specific to SailPoint ISC, so any user with it is pre-authorized. Since `Salesforce API Only System Integrations` only grants minimal API-only permissions, the exposure is limited. Use a permission set (Test 3.3) if you need ISC-specific scoping.

#### Snapshots from Test Execution:

1. **App Policy Configuration (Profile Selected: `Salesforce API Only System Integrations`, Perm Sets Empty):**  
   <img src="../images/test-results/test2.2-app-profile-only.png" alt="Test 2.2 App Policy Profile Selected" style="width: 60%; height: auto;" />

2. **Terminal Execution Output (`mini_isc.py`):**  
   <img src="../images/test-results/test2.2-terminal-execution-success.png" alt="Test 2.2 Terminal Execution Output" style="width: 60%; height: auto;" />


---

### Test # 2.1 / 3.1: Pre-Authorized Mode with Dual Selection (Profile + Permission Set)

> **Policy Alignment:** This test execution validates that when both Profile and Permission Set are configured on the app, matching the user's Profile alone automatically bypasses the interactive consent screen and issues tokens.

- **App Permitted Users:** `Admin approved users are pre-authorized`
- **App Policy:** Selected Profiles = `Salesforce API Only System Integrations` | Selected Permission Sets = `SailPoint Integration`
- **User Policy / Assignment:** `Salesforce API Only System Integrations` profile, permission set NOT assigned.
- **Consent Screen Displayed?** **N/A**
- **Observed Result:** **Allowed** — User satisfied policy criteria (Pre-authorized; code, tokens, userinfo & SOQL query succeeded).

#### Snapshots from Test Execution:

1. **App Policy Configuration (Dual Selection: Profile + Permission Set Selected):**  
   <img src="../images/test-results/test2.1-app-dual-policy.png" alt="Test 2.1 App Dual Policy Selected" style="width: 60%; height: auto;" />

2. **Terminal Execution Output (`mini_isc.py`):**  
   <img src="../images/test-results/test2.1-terminal-execution-success.png" alt="Test 2.1 Terminal Execution Output" style="width: 60%; height: auto;" />


---

### Test # 2.4: Permission Set on App, User Lacks Assignment

- **App Permitted Users:** `Admin approved users are pre-authorized`
- **App Policy:** Selected Profiles = **None (Empty)** | Selected Permission Sets = `SailPoint Integration`
- **User Policy / Assignment:** `Salesforce API Only System Integrations` profile, permission set NOT assigned
- **Consent Screen Displayed?** **N/A**
- **Observed Result:** **Refused** — Access denied (`user is not admin approved to access this app`).

#### Snapshots from Test Execution:

1. **App Policy Configuration (Permission Set Only, Profiles Empty):**  
   <img src="../images/test-results/test2.4-app-permset-only.png" alt="Test 2.4 App Policy Permission Set Only" style="width: 60%; height: auto;" />

2. **Terminal Execution Output (Access Denied):**  
   <img src="../images/test-results/test2.4-terminal-access-denied.png" alt="Test 2.4 Terminal Access Denied Output" style="width: 60%; height: auto;" />

```text
Authorization failed: user is not admin approved to access this app
```

---

### Test # 3.3: Permission Set on App, User Assigned Permission Set (Least-Privilege Best Practice)

- **App Permitted Users:** `Admin approved users are pre-authorized`
- **App Policy:** Selected Profiles = **None (Empty)** | Selected Permission Sets = `SailPoint Integration`
- **User Policy / Assignment:** `Salesforce API Only System Integrations` profile **AND** `SailPoint Integration` permission set **ASSIGNED**
- **Consent Screen Displayed?** **N/A**
- **Observed Result:** **Allowed** — Pre-authorized exclusively via permission set.
- **Security Assessment:** This can be **Least-Privilege** provided you do not need app level profile and permission set can meet required functionality.

#### Snapshots from Test Execution:

1. **User Setup (`SailPoint Integration` Permission Set Assigned):**  
   <img src="../images/test-results/test3.3-user-permset-assigned.png" alt="Test 3.3 User Assigned Permission Set" style="width: 60%; height: auto;" />

2. **Terminal Execution Output (`mini_isc.py`):**  
   <img src="../images/test-results/test3.3-terminal-execution-success.png" alt="Test 3.3 Terminal Execution Success Output" style="width: 60%; height: auto;" />


---

## Part III: Key Takeaways & Enterprise Security Best Practices

1. **Recommended: Generic, Limited Profile (Scenario 2.2):** Select a generic, minimum-permission profile such as *Salesforce API Only System Integrations* in the app's policy. Any user with that profile is pre-authorized, and the token carries only what that user's own access allows, so the risk stays low when the profile is limited.
2. **How the App Policy Works (Scenarios 2.1 and 2.4):**
   - The app's policy (the *Selected Profiles* and *Selected Permission Sets* in its OAuth policies) only decides **who may authorize the app**. It grants no access.
   - A user needs to match **either** one (OR). If both are listed, the profile alone is enough (Scenario 2.1), and a user without the permission set is still allowed.
   - A user's actual access comes from their **own** profile and **assigned** permission sets, limited by the app's OAuth scopes. For example, if the user has permissions A, B, C and the app policy lists A, D, E, the user can do A, B, C (within the scopes), not D or E.
3. **Admin Awareness (what to check before selecting a profile):**
   - What the profile allows, since every user with it can authorize the app.
   - Whether those users also have other, broader permission sets, because the token carries the user's full access.
   - Who may be given that profile later.
4. **Optional: Stricter Control with a Permission Set (Scenarios 2.4 and 3.3):** If you need ISC-specific scoping, leave *Selected Profiles* **empty**, select only the *SailPoint Integration* permission set on the app, and assign that permission set to the user. Users without it are refused (Scenario 2.4). This is not required when a generic, limited profile is acceptable.
5. **Exploring Custom Combinations:** Administrators and security engineers can use `mini_isc.py` to test custom combinations (e.g., custom profiles or scoped permission sets) to validate organizational least-privilege policies before deploying to production.

### Scope & Limitations of These Tests

These tests validate **who can authorize the app** under each policy combination. They do not validate the **data access or ISC operations** available once a user is authorized. Data access and ISC operations depend on the permissions in the user's profile and assigned permission sets (not inventoried in this document) and are limited by the app's OAuth scopes. The recommendations above are based on the tested authorization behavior. Before production, review those permissions and confirm that the required ISC operations work under the chosen policy.


---

## Part IV: Additional Controls (Recommended)

Add these controls to limit **where** and **for how long** the token can be used:

1. **IP Restrictions:** Limit logins to SailPoint's known IP ranges (the app's *IP Relaxation* policy and the profile's *Login IP Ranges*). A stolen token or credential then fails from any other network. Keep the allowlist current, because a wrong one breaks the integration.
2. **Refresh Token Policy:** Set an appropriate refresh token expiry in the app's OAuth policies. Confirm the chosen policy works with ISC, because an expiring token may require re-authorization.

> **Note:** These controls were not tested in this project. Validate them in a non-production org before relying on them.

