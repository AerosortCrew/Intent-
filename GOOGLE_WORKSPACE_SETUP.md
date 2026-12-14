# Google Workspace setup for INTENT

INTENT supports Google Drive file listing, Google Docs document creation, and Google Slides presentation creation through the user's own Google account.

## 1. Create Google OAuth credentials

1. Open the Google Cloud Console and create/select a project.
2. Enable **Google Drive API**, **Google Docs API**, and **Google Slides API**.
3. Configure Google Auth Platform / OAuth consent screen.
4. For initial testing, choose External and add your own Google account as a test user.
5. Create an OAuth Client ID with application type **Web application**.
6. Add this exact authorised redirect URI:
   `https://YOUR-CODESPACE-HOST/integrations/google/callback`
   Replace the host with the public HTTPS host serving the INTENT backend on port 8000.

Google's OAuth setup guide: https://developers.google.com/identity/protocols/oauth2/web-server

## 2. Add Codespaces secrets

Add these in the repository's Codespaces secrets:

- `GOOGLE_CLIENT_ID` — OAuth web client ID
- `GOOGLE_CLIENT_SECRET` — OAuth web client secret
- `GOOGLE_REDIRECT_URI` — the exact callback URL configured above
- `INTENT_TOKEN_ENCRYPTION_KEY` — a Fernet key

Generate the encryption key in the backend environment:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Copy the generated value directly into the Codespaces secret. Do not commit it, paste it into chat, or put it in source code. Keep the same key permanently; changing it makes previously stored encrypted credentials unreadable.

Restart the Codespace after adding secrets.

## 3. Connect Google from INTENT

Sign in to INTENT and call the authenticated endpoint:

`GET /integrations/google/connect`

The endpoint returns an authorization_url. Open that URL in your browser to approve access. Google then returns to INTENT's callback and the user's OAuth credentials are encrypted before storage. In the API docs, first click Authorize and sign in to INTENT, then call this endpoint and open the returned URL.

The user can inspect connection status with `GET /integrations/google/status` and disconnect with `DELETE /integrations/google`.

## 4. Available Master Agent actions

- Google Drive: `list_files` — lists files available to INTENT through the `drive.file` scope.
- Google Docs: `create_document` — creates a document. Use the title as the query, optionally followed by a newline, `---`, newline, then document content.
- Google Slides: `create_presentation` — creates a blank presentation using the query as its title.

These actions require a connected Google account and the user's INTENT login token. INTENT does not receive or store the Google account password.

## Security notes

- OAuth state is signed and expires after ten minutes.
- Access and refresh tokens are encrypted at rest with Fernet.
- Tokens are never returned by the API.
- Drive access is limited to files the user selects or creates with this app via `drive.file`; Docs and Slides scopes are requested for document and presentation creation.
- Disconnecting removes the stored encrypted credentials from INTENT. Users can also revoke INTENT in their Google Account security settings.
- Google may require OAuth app verification before a public production launch. Testing mode is appropriate only for development and test users.
