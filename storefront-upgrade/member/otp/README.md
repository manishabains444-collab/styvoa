# Styvoa V37 • Google sign-in and email codes

Only **styvoa.web.app** is published. Keep the current Google sign-in and App Check settings. Existing Google customers use Continue with Google. The email option uses a separate Styvoa password. Never ask customers for a Google password.

## 1. Isolate the password check

1. In [Firebase Console](https://console.firebase.google.com/), create an **Authentication-only Spark project** with a unique ID such as styvoa-password-xxxxx. Leave Analytics off. Do not add billing, Hosting, Firestore, Storage or other sign-in providers. If a payment method or upgrade is requested, stop.
2. In the new project open Authentication → Get started → Sign-in method. Enable **Email/Password** only. Set a password policy of at least 10 characters in Enforce mode. In Settings → Authorized domains add styvoa.web.app. Under Templates, check the sender name and password reset template.
3. Register a Web app in the new project without Hosting. Copy the projectId and apiKey from its Web configuration. This is a public browser key. Restrict it to the Identity Toolkit API in the new project's Google Cloud credentials settings. Both the browser and Apps Script use this key, so browser-only referrer restrictions will block the server check. Never use a server key or a service account key.
4. Keep password sign-in **disabled** on the primary store project. If it is already enabled, check other customers and applications before making changes. The second project prevents Firebase password tokens from granting access to the store before OTP verification.

## 2. Prepare the store's dedicated signer

In [Cloud Shell](https://shell.cloud.google.com/) as the Styvoa owner, run the following. Inspect setup.sh before typing SETUP. It enables the IAM Credentials API in styvoa and creates a dedicated service account without project roles. It grants the current owner Token Creator only on that service account. Do not give the service account Editor or Owner. No private key download is needed.

```bash
(
set -e
cd ~/styvoa-payu-preview.UvjA20/site
git -C ../patch pull --ff-only origin styvoa-storefront-upgrade
bash ../patch/storefront-upgrade/member/otp/setup.sh
)
```

Copy the project number and generated secret privately. Do not share the output. If the script needs a retry, keep the same secret once configured.

## 3. Create the email sender

1. Open [Apps Script](https://script.google.com/home) as the same owner. Create a **new standalone script** called Styvoa Login. Do not edit the PayU script. Do not share editor access. This app runs as you and can sign Firebase customer tokens.
2. Copy [Code.gs](Code.gs) into Code.gs. Open Project Settings, enable Show appsscript.json, and replace that manifest with [appsscript.json](appsscript.json). Save.
3. Under Google Cloud Platform project in Project Settings, change the script to the **original styvoa project number** printed in step 2. Use the original owner for authorization. Do not change the store's existing OAuth consent settings or publish an unverified app to resolve an authorization error.
4. Add these Script Properties. Keep the secret only in Script Properties.

| Name | Value |
| --- | --- |
| PASSWORD_PROJECT | New password-only project ID |
| PASSWORD_WEB_KEY | Public Firebase Web API key of that new project |
| OTP_SECRET | 64 hex characters generated in step 2 |

5. Run **checkSetup** in the editor. Review the mail, external requests and Cloud permissions before authorizing. It checks the owner can look up accounts and sign tokens and displays remaining mail quota. It sends no email. If the check fails, leave V36 in place.
6. Deploy → New deployment → Web app. Execute as **Me**, access **Anyone**. Copy the deployment URL ending in /exec. Opening that URL should return version 37, the password project ID and its public Web key. No secret should be returned.

## 4. Publish to the existing site

Run after the preceding steps in the same Cloud Shell. Supply the new login deployment URL at the prompt. The script checks the V36 files, runs offline tests and validates the sender readiness response. It updates only Hosting. Never use the PayU endpoint here.

```bash
(
set -e
cd ~/styvoa-payu-preview.UvjA20/site
read -rp 'Styvoa Login /exec URL: ' login_url
test -n "$login_url"
bash ../patch/storefront-upgrade/member/live.sh "$login_url"
)
```

## 5. Verify without placing orders

Use an owner-controlled test address that has never been used for Google sign-in on Styvoa. Create a Styvoa password. Check delivery, enter one incorrect code and verify the account stays closed. Then enter the correct code and confirm the profile opens. Sign out and test email sign-in again. For an existing Google customer, use Continue with Google. Stop before Pay. Check profile, saved addresses and order history permissions independently. Existing Firestore policies may restrict custom-token users. Do not weaken them or App Check to fix an error.

The test suite uses mock providers. Real mail delivery, Firebase custom sign-in, App Check and production profile permissions require these checks. For rollback use the previous V36 release in Firebase Hosting release history. Do not redeploy an older local folder over it.

## Limits and recovery

- Codes expire after 5 minutes, allow 5 attempts and work once. Resend waits 60 seconds, with 6 sends per address per UTC day. Only the latest code works.
- Consumer Apps Script mail quota is normally 100 recipients per day across the sender account. Other scripts count too. Use Google if mail is unavailable. Free quotas can change.
- Password reset uses the isolated Firebase project's own email. It does not create a Styvoa session. A fresh code is still needed.
- Existing Google accounts cannot be taken over by an email-code login. Google and email identities are never merged automatically. Existing anonymous order references should be saved before switching.
- The sender stores short-lived challenge state and rate counts in Script Properties. The mail address is removed when the challenge is consumed or exhausted. Old rows are pruned on later sends. No plaintext password or OTP is stored in those properties.
