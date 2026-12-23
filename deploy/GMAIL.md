# Sending sign-in emails through Gmail (Gmail API)

**Why.** Mail services such as Brevo cannot send "from" an `@gmail.com` address: Google only allows its own servers to
send as `@gmail.com`, so the messages fail (Brevo's log shows `Sent` followed by `Error`). This sends through Google itself,
over HTTPS, so nothing is blocked and no domain is needed. Free; about 500 emails a day.

**What it can do.** The permission you give is **send email only** (scope `gmail.send`). It cannot read the inbox.
The server keeps only an encrypted refresh token. Only the site owner (the account in `ADMIN_EMAILS`) can connect or
disconnect it.

## One-time setup (about 10 minutes)

### 1. Google Cloud (console.cloud.google.com, the project that holds your sign-in OAuth client)
1. **APIs & Services -> Library** -> search **Gmail API** -> **Enable**.
2. **Google Auth Platform -> Clients** (older name: *APIs & Services -> Credentials*) -> open your OAuth client ->
   **Authorized redirect URIs** -> **Add URI**, exactly:
   `https://codeingo.vercel.app/api/admin/gmail/callback`   (the Admin screen also shows it) -> Save.
3. **Google Auth Platform -> Data access** -> **Add or remove scopes** -> search "Gmail API" and tick
   `.../auth/gmail.send` -> Update -> Save.
4. **Google Auth Platform -> Audience** -> **Publish app** (status "In production").
   If you leave it in *Testing*, Google deletes the connection after **7 days**, and only listed test users can use it.
   Publishing needs no review for this use: Google just shows an "unverified app" warning once, to you.

### 2. Render (the API service, `codeingo-redis-sg` -> Environment)
- Add `GMAIL_API_ENABLED` = `true` -> Save (it redeploys). Keep `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` and `PUBLIC_URL`
  (`https://codeingo.vercel.app`) as they are. You can leave `BREVO_API_KEY` in place: once Gmail is connected, Gmail wins.

### 3. Connect (in the site, signed in as the owner)
1. **Admin -> Email check -> Connect Gmail**.
2. On Google's page choose the Gmail account that should send the codes.
3. If Google says "Google hasn't verified this app": **Advanced -> Go to ... (unsafe)** -> **Continue** (it is your own app).
4. Tick **Send email on your behalf** -> **Continue**. You land back on the Admin screen: "Gmail is connected".
5. Press **Send me a test email**. It says `Gmail accepted it ... sent it as you@gmail.com`.

Codes now arrive from that Gmail address. (If you test with the same address as the sender, look in the inbox, **Sent** and
**All Mail**: Gmail files "to myself" mail there. Try a second address too.)

## If something goes wrong
| What you see | Meaning | Fix |
|---|---|---|
| Back on Admin with "Google's answer could not be used" | wrong redirect address, Gmail API off, or the permission box not ticked | redo steps 1.1-1.3, then Connect again |
| `Error 400: redirect_uri_mismatch` on Google's page | the redirect address is not in the OAuth client | step 1.2, exactly as shown on the Admin screen |
| `HTTP 403 ... Gmail API has not been used ... or it is disabled` | Gmail API not enabled | step 1.1 |
| `invalid_grant` / "permission is no longer valid" | the app was in Testing (7-day limit), or access was removed | publish (1.4), then Connect again |
| "Access blocked / not a test user" | the app is in Testing and your account is not a test user | publish (1.4) |
| Connect works but no refresh token | the account approved this app before | remove it at myaccount.google.com/permissions, Connect again |

**Disconnect** anytime: Admin -> Email check -> Disconnect Gmail (it also revokes the permission at Google).
If `ENCRYPTION_KEY` is ever changed, the saved permission cannot be read: Disconnect and connect again.
