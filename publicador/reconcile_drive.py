"""Compare identifiers only; do not write to Google Drive or print original names."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import re
from urllib.parse import urlencode
from urllib.error import HTTPError
import sys
import audit_drive

FOLDER = audit_drive.FOLDER
SLUG = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,159}')
ID = re.compile(r'[A-Za-z0-9_-]+')

def digest(value):
    return sha256(value.encode()).hexdigest()

def classify(active, published):
    held=set()
    for name, meta in active:
        if not isinstance(meta,dict):
            raise ValueError('active metadata could not be verified')
        held.update([name, meta.get('carousel_id') or name])
    confirmed, conflicts, unknown=Counter(),set(),0
    seen=Counter()
    for name, meta in published:
        key=(meta.get('carousel_id') or name) if isinstance(meta,dict) else name
        if not isinstance(key,str):
            unknown+=1
            continue
        seen[key]+=1
        post=meta.get('post_id') if isinstance(meta,dict) else None
        if not isinstance(meta,dict) or meta.get('postado') is not True or not re.fullmatch(r'[0-9]+',str(post)) or not SLUG.fullmatch(key):
            unknown+=1
            continue
        confirmed[key]+=1
    conflicts.update(k for k in confirmed if seen[k]!=1)
    return {'active':sorted(digest(k) for k in held), 'confirmed':sorted(digest(k) for k in confirmed if k not in held|conflicts), 'conflicts':sorted(digest(k) for k in conflicts), 'unconfirmed_folders':unknown}

def scan(get,root):
    def list_drive(parent, kind):
        if not ID.fullmatch(parent):
            raise ValueError('invalid Drive ID')
        ext=f"mimeType = '{FOLDER}'" if kind=='folders' else "name = 'metadata.json'"
        query={'q':f"'{parent}' in parents and trashed = false and {ext}", 'pageSize':100, 'supportsAllDrives':'true','includeItemsFromAllDrives':'true','fields':'nextPageToken,incompleteSearch,files(id,name,mimeType,modifiedTime)'}
        items=[]
        tokens=set()
        while True:
            r=get('/files?'+urlencode(query))
            if r.get('incompleteSearch') or not isinstance(r.get('files'),list):
                raise ValueError('incomplete Drive listing')
            items.extend(r['files'])
            token=r.get('nextPageToken')
            if not token:
                break
            if not isinstance(token,str) or token in tokens or len(tokens)>=30:
                raise ValueError('invalid Drive page token')
            tokens.add(token)
            query['pageToken']=token
        ids=[x['id'] for x in items]
        if len(set(ids))!=len(ids) or not all(ID.fullmatch(x) for x in ids):
            raise ValueError('invalid or duplicate Drive ID')
        return sorted(items,key=lambda x:x['id'])
    def metadata(folder):
        candidates=list_drive(folder['id'],'metadata')
        if len(candidates)!=1:
            return folder['name'],None
        meta=get('/files/'+candidates[0]['id']+'?alt=media&supportsAllDrives=true')
        if candidates!=list_drive(folder['id'],'metadata'):
            raise ValueError('metadata changed during audit')
        return folder['name'],meta
    initial=list_drive(root,'folders')
    archives=[x for x in initial if x['name'].casefold()=='publicados']
    if len(archives)!=1:
        raise ValueError('expected one archive')
    archive=archives[0]
    published=list_drive(archive['id'],'folders')
    active=[x for x in initial if x['id']!=archive['id']]
    with ThreadPoolExecutor(max_workers=6) as pool:
        result=classify(list(pool.map(metadata,active)),list(pool.map(metadata,published)))
    if initial!=list_drive(root,'folders') or published!=list_drive(archive['id'],'folders'):
        raise ValueError('folders changed during audit')
    print('DRIVE_AUDIT_JSON '+json.dumps(result,separators=(',',':')))
    return len(active),len(published)

if __name__=='__main__':
    audit_drive.snapshot=scan
    try:
        audit_drive.main()
    except HTTPError as exc:
        sys.exit(f'Auditoria bloqueada (HTTP {exc.code}); nenhum arquivo alterado.')
    except (OSError,KeyError,ValueError,TypeError,AttributeError) as exc:
        sys.exit(f'Auditoria bloqueada ({type(exc).__name__}); nenhum arquivo alterado.')
