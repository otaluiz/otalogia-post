"""Read-only access check for the Otalogia publication queue. No deletion or posting."""
import json
import os
import re
import sys
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

FOLDER = 'application/vnd.google-apps.folder'


def snapshot(get, root):
    def children(parent):
        if not re.fullmatch(r'[A-Za-z0-9_-]+', parent):
            raise ValueError('invalid folder identifier')
        query = {'q': f"'{parent}' in parents and trashed = false and mimeType = '{FOLDER}'", 'pageSize':100, 'supportsAllDrives':'true', 'includeItemsFromAllDrives':'true', 'fields':'nextPageToken,incompleteSearch,files(id,name,mimeType)'}
        seen_tokens, ids = set(), set()
        items = []
        while True:
            result = get('/files?' + urlencode(query))
            if result.get('incompleteSearch') or not isinstance(result.get('files'), list):
                raise ValueError('incomplete or invalid Drive listing')
            for file in result['files']:
                if file.get('mimeType') != FOLDER or not file.get('name') or not file.get('id') or file['id'] in ids:
                    raise ValueError('invalid or repeated folder in Drive listing')
                ids.add(file['id'])
                items.append(file)
            token = result.get('nextPageToken')
            if not token:
                return items
            if not isinstance(token,str) or token in seen_tokens or len(seen_tokens) >= 100:
                raise ValueError('invalid or repeated pagination token')
            seen_tokens.add(token)
            query['pageToken'] = token

    current = children(root)
    archives = [f for f in current if f['name'].casefold() == 'publicados']
    if len(archives) != 1:
        raise ValueError('expected exactly one publicados folder in the active root')
    published = children(archives[0]['id'])
    return len(current)-1, len(published)


def main():
    fields = {'client_id':'GDRIVE_CLIENT_ID', 'client_secret':'GDRIVE_CLIENT_SECRET', 'refresh_token':'GDRIVE_REFRESH_TOKEN'}
    data = {key:os.environ.get(env,'').strip() for key,env in fields.items()}
    root = os.environ.get('GDRIVE_FOLDER_ID_OTALOGIA', '').strip()
    if not root or not all(data.values()):
        raise ValueError('missing existing Drive configuration')
    data['grant_type'] = 'refresh_token'
    with urlopen(Request('https://oauth2.googleapis.com/token', data=urlencode(data).encode()),timeout=20) as response:
        token = json.load(response)['access_token']
    if not isinstance(token,str) or not token:
        raise ValueError('missing OAuth access token')

    def get(path):
        req = Request('https://www.googleapis.com/drive/v3' + path,headers={'Authorization': f'Bearer {token}'},method='GET')
        with urlopen(req,timeout=20) as response:
            return json.load(response)

    live, published = snapshot(get,root)
    print(f'Drive legível: {live} pastas na raiz da fila (excluindo publicados); {published} pastas em publicados. Nenhum arquivo alterado.')


if __name__ == '__main__':
    try:
        main()
    except HTTPError as exc:
        sys.exit(f'Diagnóstico bloqueado (HTTP {exc.code}); nenhum arquivo alterado.')
    except (OSError,KeyError,ValueError,TypeError) as exc:
        sys.exit(f'Diagnóstico bloqueado ({type(exc).__name__}); nenhum arquivo alterado.')
