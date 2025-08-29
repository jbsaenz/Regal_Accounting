from __future__ import annotations
import base64, os
from typing import List, Dict, Tuple
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request

SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/drive.file'
]

def get_credentials() -> Credentials:
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
    return creds

def build_gmail(creds: Credentials):
    return build('gmail', 'v1', credentials=creds)

def build_sheets(creds: Credentials):
    return build('sheets', 'v4', credentials=creds)

def build_drive(creds: Credentials):
    return build('drive', 'v3', credentials=creds)

def gmail_search_json_msgs(gmail, after: str, before: str) -> List[Dict]:
    query = f'has:attachment filename:json after:{after.replace("-", "/")} before:{before.replace("-", "/")}'
    results, page_token = [], None
    while True:
        resp = gmail.users().messages().list(userId='me', q=query, pageToken=page_token, maxResults=100).execute()
        results.extend(resp.get('messages', []))
        page_token = resp.get('nextPageToken')
        if not page_token:
            break
    return results

def fetch_json_attachments(gmail, msg_id: str) -> List[Tuple[str, dict]]:
    msg = gmail.users().messages().get(userId='me', id=msg_id, format='full').execute()
    parts = msg.get('payload', {}).get('parts', []) or []
    out = []
    for part in parts:
        filename = part.get('filename', '')
        body = part.get('body', {})
        if part.get('mimeType') == 'application/json' or filename.endswith('.json'):
            attach_id = body.get('attachmentId')
            if attach_id:
                attach = gmail.users().messages().attachments().get(userId='me', messageId=msg_id, id=attach_id).execute()
                data = base64.urlsafe_b64decode(attach.get('data', '').encode('UTF-8'))
                try:
                    import json
                    out.append((filename or 'invoice.json', json.loads(data)))
                except Exception:
                    continue
    return out

def get_thread_id(gmail, msg_id: str) -> str:
    msg = gmail.users().messages().get(userId='me', id=msg_id, format='metadata').execute()
    return msg.get('threadId', '')
