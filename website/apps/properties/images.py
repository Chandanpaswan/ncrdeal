"""Photo handling: validate, re-encode to WebP (strips EXIF/GPS), cap at 1600 px."""
import io
import os
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from PIL import Image, ImageOps

ALLOWED = {"image/jpeg", "image/png", "image/webp"}


def validate_photo(f):
    if f.size > settings.MAX_PHOTO_MB * 1024 * 1024:
        raise ValidationError(f"{f.name}: larger than {settings.MAX_PHOTO_MB} MB.")
    ctype = getattr(f, "content_type", "")
    ext = os.path.splitext(f.name)[1].lower()
    if ctype not in ALLOWED and ext not in (".jpg", ".jpeg", ".png", ".webp"):
        raise ValidationError(f"{f.name}: only JPG, PNG or WebP photos are allowed.")
    try:
        img = Image.open(f)
        img.verify()
    except Exception:
        raise ValidationError(f"{f.name}: this file is not a valid image.")
    finally:
        f.seek(0)


def to_webp(f, max_px=1600, quality=82):
    img = Image.open(f)
    img = ImageOps.exif_transpose(img)
    if img.mode not in ("RGB", "RGBA"):
        img = img.convert("RGB")
    img.thumbnail((max_px, max_px))
    buf = io.BytesIO()
    img.save(buf, "WEBP", quality=quality, method=4)
    return ContentFile(buf.getvalue(), name=f"{uuid.uuid4().hex[:12]}.webp")
