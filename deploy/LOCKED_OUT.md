# Locked out because the sign-in email never arrives

Sign-in needs a second step. For an account that uses **emailed codes**, no email means no sign-in. Ways in, easiest first:

1. **A recovery code.** On the code page click **"Use a recovery code"** and type one of the codes shown when 2-step
   verification was set up (each works once).
2. **A passkey or an authenticator app**, if the account already has one: use "Sign in with a passkey" on the home page,
   or the authenticator code on the 2-step page.
3. **Reset the account's 2-step setting (works without email; needs access to the Neon database).**
   Neon dashboard -> your project -> **SQL Editor** -> paste this (put the account's email inside the quotes, in lower case)
   -> **Run**. It should say `UPDATE 1`.

   ```sql
   UPDATE users
   SET mfa_enabled = false, mfa_locked_until = NULL, mfa_failed_count = 0,
       email_code_hash = NULL, email_code_expires_at = NULL, email_code_sent_at = NULL,
       email_code_attempts = 0, email_code_window_start = NULL, email_code_window_count = 0
   WHERE email = 'you@gmail.com';
   ```

   Then sign in with Google as usual. You land on the **"set up 2-step verification"** page. Click **"Use an authenticator
   app instead (extra secure)"**, scan the QR code with Google Authenticator / Microsoft Authenticator / Authy, type the
   6-digit code, and save the recovery codes it shows. Email is not needed at all. (The page may say it could not send an
   email first - ignore that and switch to the authenticator.)

Afterwards, find out why email fails: **Admin -> Email check -> Send me a test email** shows exactly what the mail
service answered. Brevo's own view: Brevo -> **Transactional -> Logs**.

Only the person who can open the database (the owner) can do step 3 - that is by design.
