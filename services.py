"""Gmail OAuth and optional OpenAI-compatible services."""
import base64
import email
from email.message import EmailMessage
from email.policy import default

import requests

from agent import setting, DATA, tool

TOKEN = DATA/'gmail.json'


def connect_gmail():
    from google_auth_oauthlib.flow import InstalledAppFlow
    flow = InstalledAppFlow.from_client_secrets_file(str(DATA/'google_credentials.json'),
        scopes=['https://www.googleapis.com/auth/gmail.readonly','https://www.googleapis.com/auth/gmail.send'])
    creds = flow.run_local_server(port=0)
    TOKEN.write_text(creds.to_json())
    TOKEN.chmod(0o600)


def gmail(endpoint, payload=None, **params):
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import AuthorizedSession
    from google.auth.exceptions import RefreshError
    try:
        creds = Credentials.from_authorized_user_file(str(TOKEN))
        with AuthorizedSession(creds) as session:
            response = session.request('POST' if payload else 'GET',
                'https://gmail.googleapis.com/gmail/v1/users/me/'+endpoint,params=params,json=payload)
    except (RefreshError, FileNotFoundError):
        raise RuntimeError('Gmail needs sign-in. Run ./inhabyt --connect-gmail.') from None
    if not response.ok:
        raise RuntimeError(f'Gmail {response.status_code}: '+response.json()['error']['message'])
    return response.json()


class Services:
    def __init__(self,agent):
        self.agent = agent

    @tool('gmail')
    def inbox_count(self):
        """I check unread and total Gmail inbox counts without opening messages."""
        return gmail('labels/INBOX',fields='messagesTotal,messagesUnread,threadsUnread')

    @tool('gmail')
    def search_mail(self, query:str='in:inbox', page_token:str=''):
        """I find email with Gmail search and review senders, subjects, dates and message IDs. I can continue with the next page token."""
        result = gmail('messages',q=query,maxResults=10,pageToken=page_token or None)
        for m in result.get('messages',[]):
            meta = gmail('messages/'+m['id'],format='metadata',metadataHeaders=['From','Subject','Date'])
            m.update({h['name']:h['value'] for h in meta['payload']['headers']})
        return result

    @tool('gmail')
    def read_mail(self, message_id:str):
        """I read a Gmail message by ID while preserving its read status."""
        raw = gmail('messages/'+message_id,format='raw')['raw']
        m = email.message_from_bytes(base64.urlsafe_b64decode(raw),policy=default)
        body = m.get_body(preferencelist=('plain','html'))
        return dict(sender=m['From'],subject=m['Subject'],date=m['Date'],body=body.get_content() if body else '')

    @tool('gmail')
    def send_mail(self, recipient:str, subject:str, body:str):
        """I send email through Gmail when asked to send it. I clarify an ambiguous recipient first."""
        msg = EmailMessage()
        msg['To'], msg['Subject'] = recipient,subject
        msg.set_content(body)
        return gmail('messages/send',{'raw':base64.urlsafe_b64encode(msg.as_bytes()).decode()})

    @tool('external_ai')
    def ask_service(self, question:str):
        """I ask a configured external AI for help with a task, draft or second opinion on request."""
        url, model = setting('AI_URL'),setting('AI_MODEL')
        if not url or not model:
            raise ValueError('I need INHABYT_AI_URL and INHABYT_AI_MODEL for the external service. My local tools are still available.')
        key = setting('AI_KEY')
        r = requests.post(url,headers={'Authorization':'Bearer '+key} if key else {},
            json=dict(model=model,messages=[dict(role='user',content=question)]))
        r.raise_for_status()
        return r.json()['choices'][0]['message']['content']
