"""Read-only Gmail access through Google's official API and OAuth.

The first run opens a browser so you can sign in and allow read-only access.
The resulting token is saved to token.json and reused afterwards.
"""

import base64
from email.utils import parsedate_to_datetime

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from . import config

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


def _service():
    creds = None
    if config.GMAIL_TOKEN.exists():
        creds = Credentials.from_authorized_user_file(str(config.GMAIL_TOKEN), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not config.GMAIL_CREDENTIALS.exists():
                raise FileNotFoundError(
                    f"Missing {config.GMAIL_CREDENTIALS}. See README, step 3 (Gmail access)."
                )
            flow = InstalledAppFlow.from_client_secrets_file(str(config.GMAIL_CREDENTIALS), SCOPES)
            print(f"Opening your browser: sign in as {config.GMAIL_ACCOUNT or 'your Gmail account'}.")
            extra = {"login_hint": config.GMAIL_ACCOUNT} if config.GMAIL_ACCOUNT else {}
            creds = flow.run_local_server(port=0, prompt="select_account", **extra)
        config.GMAIL_TOKEN.write_text(creds.to_json())
    svc = build("gmail", "v1", credentials=creds, cache_discovery=False)
    if config.GMAIL_ACCOUNT:
        signed_in = svc.users().getProfile(userId="me").execute().get("emailAddress", "").lower()
        if signed_in != config.GMAIL_ACCOUNT:
            config.GMAIL_TOKEN.unlink(missing_ok=True)
            raise PermissionError(
                f"Signed in as {signed_in}, but AUTOBOT_GMAIL_ACCOUNT is {config.GMAIL_ACCOUNT}. "
                "Run again and pick the right account."
            )
    return svc


def _decode(data: str) -> str:
    return base64.urlsafe_b64decode(data.encode()).decode("utf-8", errors="replace")


def _bodies(payload: dict, out: dict) -> None:
    mime = payload.get("mimeType", "")
    data = payload.get("body", {}).get("data")
    if data and mime == "text/html":
        out["html"] += _decode(data)
    elif data and mime == "text/plain":
        out["text"] += _decode(data)
    for part in payload.get("parts", []) or []:
        _bodies(part, out)


def search_messages(query: str, max_results: int = 200) -> list[dict]:
    """Return messages matching a Gmail search, newest first."""
    svc = _service()
    ids, page = [], None
    while len(ids) < max_results:
        resp = svc.users().messages().list(userId="me", q=query, pageToken=page, maxResults=100).execute()
        ids += [m["id"] for m in resp.get("messages", [])]
        page = resp.get("nextPageToken")
        if not page:
            break
    messages = []
    for mid in ids[:max_results]:
        msg = svc.users().messages().get(userId="me", id=mid, format="full").execute()
        headers = {h["name"].lower(): h["value"] for h in msg["payload"].get("headers", [])}
        bodies = {"html": "", "text": ""}
        _bodies(msg["payload"], bodies)
        try:
            sent = parsedate_to_datetime(headers.get("date", "")).date().isoformat()
        except (TypeError, ValueError):
            sent = ""
        messages.append(
            {
                "id": mid,
                "from": headers.get("from", ""),
                "subject": headers.get("subject", ""),
                "date": sent,
                "html": bodies["html"],
                "text": bodies["text"],
            }
        )
    return messages
