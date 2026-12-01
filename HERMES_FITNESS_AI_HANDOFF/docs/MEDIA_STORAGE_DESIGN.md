# MEDIA_STORAGE_DESIGN.md — Encrypted Media Lifecycle

**Version:** 1.0  
**Date:** 2026-12-01  
**Status:** Design Phase (ARCH-001 Resolution — GAP-2)  
**Audience:** Backend developers, database engineers, DevOps

---

## 1. Overview

Media objects (photos, body scan images) are stored **encrypted on disk** outside the web root. This document defines:

1. **Filesystem layout** and naming scheme
2. **Encryption strategy** (AES-256-GCM per file)
3. **Lifecycle events** (upload, delete, purge)
4. **Cascading deletion** when user is deleted
5. **Soft delete + retention policy** (GDPR compliance)
6. **Thumbnail generation** and storage
7. **Backup encryption** and restore

---

## 2. Filesystem Layout

### 2.1 Directory Structure

```
/data/                           # Outside web root, root-owned, 0700
├── media/                       # Encrypted media files
│   └── {user_id}/               # Grouped by user UUID
│       ├── {media_id}.bin       # Encrypted binary (ciphertext)
│       ├── {media_id}.meta      # JSON metadata (nonce, mime, size, hash)
│       └── ...
├── thumbnails/                  # Encrypted thumbnails
│   └── {user_id}/
│       ├── {media_id}_thumb.bin # 300x300 encrypted JPEG
│       └── ...
├── temp/                        # Temporary upload buffer (purged hourly)
│   └── {upload_session_id}.tmp
└── backups/                     # Encrypted backups (optional)
    └── 2026-12-01_full.tar.gz.encrypted
```

### 2.2 Directory Permissions

- `/data/`: `0700` (rwx------)
- `/data/media/`, `/data/thumbnails/`: `0700`
- Each `{user_id}/` dir: `0700`
- Media files: `0600` (rw-------)
- Metadata files: `0600` (read-only by backend)

```bash
# Setup script
mkdir -p /data/media /data/thumbnails /data/temp /data/backups
chmod 0700 /data /data/media /data/thumbnails /data/temp /data/backups
chown backend:backend /data /data/media /data/thumbnails /data/temp /data/backups
```

---

## 3. Encryption & Storage

### 3.1 Media Object Encryption

Each uploaded file is encrypted with **AES-256-GCM** (Authenticated Encryption with Associated Data).

**Key derivation:**
- Master key: `MEDIA_ENCRYPTION_KEY` (32 bytes, random, stored in env)
- Per-file nonce: Random 96-bit (12 bytes, unique per upload)
- Associated data: `{user_id}:{media_id}:{created_at}` (audit trail)

**Storage:**
- **Ciphertext**: `/data/media/{user_id}/{media_id}.bin`
- **Nonce**: Stored in `{media_id}.meta` as hex string
- **Metadata**: JSON in `/data/media/{user_id}/{media_id}.meta`

### 3.2 Metadata File Format

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "user_id": "550e8400-e29b-41d4-a716-446655440001",
  "created_at": "2026-12-01T12:08:51Z",
  "mime_type": "image/jpeg",
  "size_encrypted_bytes": 245123,
  "size_original_bytes": 245000,
  "nonce_hex": "a1b2c3d4e5f6g7h8i9j0",
  "hash_sha256": "abcdef0123456789...",
  "retention_until": "2027-12-01T23:59:59Z",
  "deleted_at": null,
  "soft_deleted": false,
  "thumbnail_id": "550e8400-e29b-41d4-a716-446655440002",
  "purpose": "food_photo | body_scan_front | body_scan_side | body_scan_back",
  "ai_analysis_job_id": "ai-job-123"
}
```

### 3.3 Encryption Implementation

```python
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import hashes
import json
from pathlib import Path
from datetime import datetime, timedelta

class MediaStorage:
    def __init__(self, master_key: bytes, storage_root: Path):
        assert len(master_key) == 32, "Master key must be 32 bytes"
        self.master_key = master_key
        self.storage_root = storage_root
    
    def encrypt_and_store(
        self,
        user_id: str,
        file_data: bytes,
        mime_type: str,
        purpose: str,  # "food_photo" | "body_scan_front" | ...
        retention_days: int = 90
    ) -> dict:
        """
        Encrypt file and store with metadata.
        
        Args:
            user_id: UUID
            file_data: Raw bytes
            mime_type: "image/jpeg", "image/png", etc.
            purpose: Use case identifier
            retention_days: Days until soft deletion (GDPR retention policy)
        
        Returns:
            {
                "media_id": "uuid",
                "storage_path": "/data/media/...",
                "nonce_hex": "...",
                "size_encrypted": int
            }
        """
        from uuid import uuid4
        import hashlib
        
        media_id = str(uuid4())
        created_at = datetime.utcnow().isoformat() + "Z"
        
        # 1. Generate random nonce
        nonce = os.urandom(12)  # 96-bit nonce for GCM
        
        # 2. Build associated data for authentication
        associated_data = f"{user_id}:{media_id}:{created_at}"
        
        # 3. Encrypt
        cipher = AESGCM(self.master_key)
        ciphertext = cipher.encrypt(nonce, file_data, associated_data.encode())
        
        # 4. Compute file hash
        file_hash = hashlib.sha256(file_data).hexdigest()
        
        # 5. Create storage directory if needed
        user_dir = self.storage_root / "media" / user_id
        user_dir.mkdir(parents=True, exist_ok=True)
        
        # 6. Write encrypted file
        media_file = user_dir / f"{media_id}.bin"
        with open(media_file, "wb") as f:
            f.write(ciphertext)
        os.chmod(media_file, 0o600)
        
        # 7. Write metadata
        retention_until = (
            datetime.utcnow() + timedelta(days=retention_days)
        ).isoformat() + "Z"
        
        metadata = {
            "id": media_id,
            "user_id": user_id,
            "created_at": created_at,
            "mime_type": mime_type,
            "size_encrypted_bytes": len(ciphertext),
            "size_original_bytes": len(file_data),
            "nonce_hex": nonce.hex(),
            "hash_sha256": file_hash,
            "retention_until": retention_until,
            "deleted_at": None,
            "soft_deleted": False,
            "thumbnail_id": None,
            "purpose": purpose,
            "ai_analysis_job_id": None
        }
        
        meta_file = user_dir / f"{media_id}.meta"
        with open(meta_file, "w") as f:
            json.dump(metadata, f, indent=2)
        os.chmod(meta_file, 0o600)
        
        return {
            "media_id": media_id,
            "storage_path": str(media_file),
            "nonce_hex": nonce.hex(),
            "size_encrypted": len(ciphertext),
            "retention_until": retention_until
        }
    
    def decrypt_and_read(
        self,
        user_id: str,
        media_id: str
    ) -> bytes:
        """
        Decrypt and return file contents.
        
        Raises:
            FileNotFoundError: Media not found or already deleted
            InvalidTag: Decryption failed (tampering detected)
        """
        user_dir = self.storage_root / "media" / user_id
        media_file = user_dir / f"{media_id}.bin"
        meta_file = user_dir / f"{media_id}.meta"
        
        if not media_file.exists() or not meta_file.exists():
            raise FileNotFoundError(f"Media {media_id} not found")
        
        # 1. Read metadata
        with open(meta_file, "r") as f:
            metadata = json.load(f)
        
        if metadata.get("soft_deleted"):
            raise FileNotFoundError(f"Media {media_id} has been deleted")
        
        # 2. Read ciphertext
        with open(media_file, "rb") as f:
            ciphertext = f.read()
        
        # 3. Decrypt
        nonce = bytes.fromhex(metadata["nonce_hex"])
        created_at = metadata["created_at"]
        associated_data = f"{user_id}:{media_id}:{created_at}"
        
        cipher = AESGCM(self.master_key)
        try:
            plaintext = cipher.decrypt(
                nonce,
                ciphertext,
                associated_data.encode()
            )
        except Exception as e:
            raise InvalidTag(f"Decryption failed: {e}")
        
        return plaintext
```

---

## 4. Lifecycle: Soft Delete & Retention

### 4.1 Soft Delete Workflow

**When user requests deletion:**

```python
async def soft_delete_media(user_id: str, media_id: str, session):
    """Mark media as soft-deleted; purge happens later."""
    media = await session.get(MediaObject, {
        "id": media_id,
        "user_id": user_id
    })
    
    if not media:
        raise NotFound()
    
    # 1. Mark as soft-deleted in DB
    media.deleted_at = datetime.utcnow()
    media.soft_deleted = True
    await session.commit()
    
    # 2. Update metadata file
    meta_file = Path(f"/data/media/{user_id}/{media_id}.meta")
    with open(meta_file, "r") as f:
        metadata = json.load(f)
    
    metadata["deleted_at"] = datetime.utcnow().isoformat() + "Z"
    metadata["soft_deleted"] = True
    
    with open(meta_file, "w") as f:
        json.dump(metadata, f, indent=2)
    
    # 3. Log deletion audit event
    logger.info(
        "media_soft_deleted",
        extra={
            "user_id": user_id,
            "media_id": media_id,
            "deleted_at": metadata["deleted_at"]
        }
    )
```

### 4.2 Retention Policy & Purge

**Daily purge job (3 AM UTC):**

```python
import asyncio
from datetime import datetime, timedelta

async def purge_expired_media():
    """
    Delete files and metadata for media past retention_until date.
    Runs daily; can be triggered manually for GDPR data subject requests.
    """
    from pathlib import Path
    import json
    
    media_root = Path("/data/media")
    now = datetime.utcnow()
    purged_count = 0
    
    for user_dir in media_root.iterdir():
        if not user_dir.is_dir():
            continue
        
        user_id = user_dir.name
        
        for meta_file in user_dir.glob("*.meta"):
            with open(meta_file, "r") as f:
                metadata = json.load(f)
            
            retention_until_str = metadata.get("retention_until")
            if not retention_until_str:
                continue
            
            retention_until = datetime.fromisoformat(
                retention_until_str.replace("Z", "+00:00")
            ).replace(tzinfo=None)
            
            # Purge if past retention date and soft-deleted
            if now > retention_until and metadata.get("soft_deleted"):
                media_id = metadata["id"]
                bin_file = user_dir / f"{media_id}.bin"
                thumb_file = user_dir / f"{media_id}_thumb.bin"
                thumb_meta = user_dir / f"{media_id}_thumb.meta"
                
                # Delete files
                bin_file.unlink(missing_ok=True)
                meta_file.unlink(missing_ok=True)
                thumb_file.unlink(missing_ok=True)
                thumb_meta.unlink(missing_ok=True)
                
                # Update DB
                await session.execute(
                    delete(MediaObject).where(
                        MediaObject.id == media_id,
                        MediaObject.user_id == user_id
                    )
                )
                
                purged_count += 1
                logger.info(
                    "media_purged",
                    extra={"user_id": user_id, "media_id": media_id}
                )
    
    await session.commit()
    logger.info(f"Purge completed: {purged_count} files deleted")
```

---

## 5. Cascading Deletion (Account Deletion)

**When user deletes account (GDPR right to erasure):**

```python
async def delete_user_account(user_id: str, session):
    """
    Delete all user data including encrypted media.
    """
    # 1. Mark media as soft-deleted (retention_until = now)
    media_objects = await session.execute(
        select(MediaObject).where(MediaObject.user_id == user_id)
    )
    
    now = datetime.utcnow()
    for media in media_objects.scalars():
        media.deleted_at = now
        media.soft_deleted = True
        media.retention_until = now  # Immediate purge
    
    # 2. Delete from DB (soft delete via flag)
    await session.commit()
    
    # 3. Trigger immediate purge for this user
    media_root = Path("/data/media")
    user_dir = media_root / user_id
    
    if user_dir.exists():
        import shutil
        shutil.rmtree(user_dir)  # Hard delete entire user directory
        logger.info(f"User media directory purged: {user_id}")
    
    # 4. Delete user record
    user = await session.get(User, user_id)
    await session.delete(user)
    await session.commit()
    
    logger.info(
        "user_account_deleted",
        extra={"user_id": user_id, "deleted_at": now.isoformat()}
    )
```

---

## 6. Thumbnails

### 6.1 Thumbnail Generation & Encryption

**After successful food photo upload:**

```python
from PIL import Image
import io

async def generate_encrypted_thumbnail(
    user_id: str,
    media_id: str,
    original_bytes: bytes,
    storage: MediaStorage
) -> str:
    """
    Generate 300x300 thumbnail, encrypt, and store separately.
    
    Returns: thumbnail_media_id
    """
    # 1. Decompress original
    original_image = Image.open(io.BytesIO(original_bytes))
    
    # 2. Resize (maintain aspect ratio, crop to square)
    original_image.thumbnail((300, 300), Image.Resampling.LANCZOS)
    
    # 3. Compress JPEG
    thumb_buffer = io.BytesIO()
    original_image.save(thumb_buffer, format="JPEG", quality=70)
    thumb_bytes = thumb_buffer.getvalue()
    
    # 4. Encrypt and store thumbnail
    result = storage.encrypt_and_store(
        user_id=user_id,
        file_data=thumb_bytes,
        mime_type="image/jpeg",
        purpose="thumbnail"
    )
    
    # 5. Link thumbnail to original in DB
    media = await session.get(MediaObject, media_id)
    media.thumbnail_id = result["media_id"]
    await session.commit()
    
    return result["media_id"]
```

---

## 7. Backup & Restore

### 7.1 Encrypted Backup

**Daily backup (2 AM UTC):**

```python
import tarfile
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

async def backup_media():
    """
    Tar all media, encrypt with separate backup key, and store.
    Backup key: MEDIA_BACKUP_ENCRYPTION_KEY (env variable)
    """
    backup_key = bytes.fromhex(os.getenv("MEDIA_BACKUP_ENCRYPTION_KEY"))
    nonce = os.urandom(12)
    
    # 1. Create tarball of /data/media
    tar_buffer = io.BytesIO()
    with tarfile.open(fileobj=tar_buffer, mode="w:gz") as tar:
        tar.add("/data/media", arcname="media")
    
    tar_data = tar_buffer.getvalue()
    
    # 2. Encrypt
    cipher = AESGCM(backup_key)
    ciphertext = cipher.encrypt(
        nonce,
        tar_data,
        b"backup_archive"
    )
    
    # 3. Write to backup directory
    backup_date = datetime.utcnow().strftime("%Y-%m-%d")
    backup_file = Path(f"/data/backups/{backup_date}_media.tar.gz.encrypted")
    
    with open(backup_file, "wb") as f:
        f.write(nonce + ciphertext)  # Prepend nonce for restore
    
    logger.info(f"Media backup created: {backup_file}")
```

---

## 8. Database Schema (Alembic Migration)

```python
# backend/migrations/versions/001_media_tables.py

def upgrade():
    op.create_table(
        'media_objects',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('mime_type', sa.String(50), nullable=False),
        sa.Column('size_encrypted_bytes', sa.Integer, nullable=False),
        sa.Column('size_original_bytes', sa.Integer, nullable=False),
        sa.Column('hash_sha256', sa.String(64), nullable=False),
        sa.Column('nonce_hex', sa.String(32), nullable=False),  # Stored for retrieval
        sa.Column('retention_until', sa.DateTime(timezone=True), nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('soft_deleted', sa.Boolean, default=False, nullable=False),
        sa.Column('thumbnail_id', sa.String(36), sa.ForeignKey('media_objects.id'), nullable=True),
        sa.Column('purpose', sa.String(50), nullable=False),  # food_photo, body_scan_front, ...
        sa.Column('ai_analysis_job_id', sa.String(36), nullable=True),
        sa.Index('ix_media_user_created', 'user_id', 'created_at'),
        sa.Index('ix_media_deleted', 'soft_deleted', 'retention_until')
    )
```

---

## 9. Deployment Checklist

- [ ] `/data/media`, `/data/thumbnails`, `/data/backups` directories exist with 0700 permissions
- [ ] `MEDIA_ENCRYPTION_KEY` and `MEDIA_BACKUP_ENCRYPTION_KEY` are set (32-byte hex strings)
- [ ] Daily purge job scheduled (3 AM UTC)
- [ ] Daily backup job scheduled (2 AM UTC)
- [ ] Soft delete metadata updated when files are deleted
- [ ] Thumbnails are encrypted separately
- [ ] Cascading deletion works (user delete → all media deleted)
- [ ] Retention policy enforced per GDPR
- [ ] No plaintext media logged or exposed

---

**Next:** Proceed with SCHEMA-001 after this design is confirmed.
