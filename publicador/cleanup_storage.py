"""Limpeza segura de arquivos antigos no bucket de mídia temporária do Supabase Storage.

Usa exclusivamente a Storage API (nunca SQL em storage.objects) para remover os blobs físicos
no backend S3 e liberar corretamente a cota de armazenamento.
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

import requests

DEFAULT_BUCKET = "instagram-carousels"
DEFAULT_PREFIX = "otalogia"
LIST_PAGE_SIZE = 1000
DELETE_BATCH_SIZE = 50


def _headers(service_key: str) -> Dict[str, str]:
    return {
        "Authorization": f"Bearer {service_key}",
        "apikey": service_key,
        "Content-Type": "application/json",
    }

def _parse_iso(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    text = str(value).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)

def list_objects_recursive(
    supabase_url: str,
    service_key: str,
    bucket: str,
    prefix: str = "",
    timeout: int = 60,
) -> List[Dict[str, Any]]:
    """Lista recursivamente todos os objetos (arquivos) sob prefix via Storage API."""
    url = f"{supabase_url}/storage/v1/object/list/{bucket}"
    headers = _headers(service_key)
    files: List[Dict[str, Any]] = []
    clean_prefix = prefix.strip("/")
    stack = [clean_prefix]

    while stack:
        current = stack.pop()
        offset = 0
        while True:
            body = {
                "prefix": current,
                "limit": LIST_PAGE_SIZE,
                "offset": offset,
                "sortBy": {"column": "name", "order": "asc"},
            }
            res = requests.post(url, json=body, headers=headers, timeout=timeout)
            if res.status_code != 200:
                raise RuntimeError(
                    f"Falha ao listar '{current}' no bucket '{bucket}' "
                    f"({res.status_code}): {res.text[:300]}"
                )
            items = res.json()
            if not isinstance(items, list) or not items:
                break
            for item in items:
                name = str(item.get("name") or "").strip("/")
                if not name:
                    continue
                full_path = f"{current}/{name}" if current else name
                is_folder = item.get("id") is None and item.get("metadata") is None
                if is_folder:
                    stack.append(full_path)
                else:
                    size = 0
                    meta = item.get("metadata")
                    if isinstance(meta, dict):
                        try:
                            size = int(meta.get("size") or 0)
                        except (TypeError, ValueError):
                            size = 0
                    files.append({
                        "path": full_path,
                        "size": size,
                        "created_at": item.get("created_at"),
                    })
            if len(items) < LIST_PAGE_SIZE:
                break
            offset += len(items)

    return files

def delete_objects_batched(
    supabase_url: str,
    service_key: str,
    bucket: str,
    paths: List[str],
    batch_size: int = DELETE_BATCH_SIZE,
    timeout: int = 60,
) -> int:
    """Remove objetos via DELETE /storage/v1/object/{bucket} em lotes."""
    if not paths:
        return 0
    url = f"{supabase_url}/storage/v1/object/{bucket}"
    headers = _headers(service_key)
    deleted = 0
    for i in range(0, len(paths), batch_size):
        batch = paths[i : i + batch_size]
        res = requests.delete(url, json={"prefixes": batch}, headers=headers, timeout=timeout)
        if res.status_code not in (200, 204):
            raise RuntimeError(
                f"Falha ao deletar lote {i // batch_size + 1} no bucket '{bucket}' "
                f"({res.status_code}): {res.text[:300]}"
            )
        deleted += len(batch)
    return deleted

def run_cleanup(
    supabase_url: str,
    service_key: str,
    bucket: str = DEFAULT_BUCKET,
    prefix: str = DEFAULT_PREFIX,
    max_age_days: float = 7.0,
    dry_run: bool = False,
    now: Optional[datetime] = None,
) -> Dict[str, Any]:
    ref_now = now or datetime.now(timezone.utc)
    cutoff = ref_now - timedelta(days=max_age_days)
    all_files = list_objects_recursive(supabase_url, service_key, bucket, prefix=prefix)

    to_delete: List[Dict[str, Any]] = []
    kept: List[Dict[str, Any]] = []
    for item in all_files:
        created = _parse_iso(item.get("created_at"))
        if created is not None and created <= cutoff:
            to_delete.append(item)
        else:
            kept.append(item)

    delete_bytes = sum(x["size"] for x in to_delete)
    kept_bytes = sum(x["size"] for x in kept)
    deleted_count = 0
    if to_delete and not dry_run:
        deleted_count = delete_objects_batched(
            supabase_url, service_key, bucket, [x["path"] for x in to_delete]
        )

    return {
        "bucket": bucket,
        "prefix": prefix,
        "max_age_days": max_age_days,
        "dry_run": dry_run,
        "cutoff_utc": cutoff.isoformat(),
        "scanned_files": len(all_files),
        "eligible_files": len(to_delete),
        "eligible_mb": round(delete_bytes / (1024 * 1024), 2),
        "deleted_files": deleted_count,
        "kept_files": len(kept),
        "kept_mb": round(kept_bytes / (1024 * 1024), 2),
    }

def main() -> int:
    parser = argparse.ArgumentParser(description="Limpa arquivos antigos do bucket temporário de Instagram")
    parser.add_argument("--bucket", default=os.getenv("INSTAGRAM_MEDIA_BUCKET", DEFAULT_BUCKET))
    parser.add_argument("--prefix", default=DEFAULT_PREFIX)
    parser.add_argument("--max-age-days", type=float, default=7.0)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    supabase_url = os.getenv("NEXT_PUBLIC_SUPABASE_URL", "").strip().rstrip("/")
    service_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    if not supabase_url or not service_key:
        print("❌ Defina NEXT_PUBLIC_SUPABASE_URL e SUPABASE_SERVICE_ROLE_KEY", file=sys.stderr)
        return 1

    summary = run_cleanup(
        supabase_url=supabase_url,
        service_key=service_key,
        bucket=args.bucket,
        prefix=args.prefix,
        max_age_days=args.max_age_days,
        dry_run=args.dry_run,
    )
    action = "Simulação (dry-run)" if summary["dry_run"] else "Limpeza concluída"
    print(
        f"🧹 {action} — bucket={summary['bucket']} prefix={summary['prefix'] or '/'} "
        f"max_age_days={summary['max_age_days']}"
    )
    print(
        f"   Encontrados: {summary['scanned_files']} arq. | "
        f"Elegíveis: {summary['eligible_files']} arq. ({summary['eligible_mb']} MB) | "
        f"Removidos: {summary['deleted_files']} arq. | "
        f"Mantidos: {summary['kept_files']} arq. ({summary['kept_mb']} MB)"
    )
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
