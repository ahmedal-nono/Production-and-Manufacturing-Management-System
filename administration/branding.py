"""System-wide branding helpers: defaults, palette validation and logo checks."""

import io
import re
from pathlib import Path
from uuid import uuid4

from django.core.exceptions import ValidationError

DEFAULT_BRANDING = {
    'company_name': 'FPMS',
    'company_name_ar': 'FPMS',
    'light_primary': '#c2410c',
    'light_secondary': '#1e293b',
    'dark_primary': '#fb923c',
    'dark_secondary': '#0a101c',
}

HEX_COLOR_RE = re.compile(r'^#[0-9a-fA-F]{6}$')

MAX_LOGO_BYTES = 2 * 1024 * 1024
MIN_LOGO_SIDE = 64
ALLOWED_LOGO_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.webp', '.svg'}
ALLOWED_LOGO_CONTENT_TYPES = {
    'image/png',
    'image/jpeg',
    'image/pjpeg',
    'image/webp',
    'image/svg+xml',
    'image/svg',
}

_SVG_BLOCKED_ELEMENTS = re.compile(
    r'<\s*(script|foreignobject|iframe|object|embed|handler|listener)\b',
    re.IGNORECASE,
)
_SVG_EVENT_ATTR = re.compile(r'\son[a-z]+\s*=', re.IGNORECASE)
_SVG_EXTERNAL_REF = re.compile(
    r'(?:xlink:)?href\s*=\s*["\']\s*(?:https?:)?//',
    re.IGNORECASE,
)


def branding_logo_upload_to(instance, filename):
    """Keep uploads in a dedicated folder with an unguessable name."""
    suffix = Path(filename).suffix.lower()
    return f'branding/logo-{uuid4().hex}{suffix}'


def is_hex_color(value):
    return isinstance(value, str) and bool(HEX_COLOR_RE.match(value))


def _validate_svg(content):
    try:
        text = content.decode('utf-8')
    except UnicodeDecodeError as exc:
        raise ValidationError('The SVG logo must be UTF-8 encoded.') from exc

    if '<!doctype' in text.lower() or '<!entity' in text.lower():
        raise ValidationError('The SVG logo contains unsupported declarations.')
    if _SVG_BLOCKED_ELEMENTS.search(text):
        raise ValidationError('The SVG logo contains active content.')
    if _SVG_EVENT_ATTR.search(text):
        raise ValidationError('The SVG logo contains event handlers.')
    if 'javascript:' in text.lower():
        raise ValidationError('The SVG logo contains unsafe links.')
    if _SVG_EXTERNAL_REF.search(text):
        raise ValidationError('The SVG logo must not load external resources.')

    from xml.etree import ElementTree

    try:
        ElementTree.fromstring(content)
    except ElementTree.ParseError as exc:
        raise ValidationError('The SVG logo is not valid XML.') from exc


def _validate_raster(content):
    from PIL import Image, UnidentifiedImageError

    try:
        with Image.open(io.BytesIO(content)) as image:
            image.verify()
        with Image.open(io.BytesIO(content)) as image:
            width, height = image.size
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ValidationError('The logo file is not a valid image.') from exc

    if width < MIN_LOGO_SIDE or height < MIN_LOGO_SIDE:
        raise ValidationError(
            f'The logo must be at least {MIN_LOGO_SIDE}x{MIN_LOGO_SIDE} pixels.'
        )


def validate_logo_upload(uploaded):
    """Validate an uploaded logo and return the sanitized file object."""
    if uploaded is None:
        return uploaded

    size = getattr(uploaded, 'size', 0) or 0
    if size > MAX_LOGO_BYTES:
        raise ValidationError('The logo must be 2 MB or smaller.')

    suffix = Path(getattr(uploaded, 'name', '')).suffix.lower()
    if suffix not in ALLOWED_LOGO_EXTENSIONS:
        raise ValidationError('Use a PNG, JPG, WebP or SVG file.')

    content_type = (getattr(uploaded, 'content_type', '') or '').lower()
    if content_type and content_type not in ALLOWED_LOGO_CONTENT_TYPES:
        raise ValidationError('Use a PNG, JPG, WebP or SVG file.')

    content = uploaded.read()
    if not content:
        raise ValidationError('The logo file is empty.')
    uploaded.seek(0)

    if suffix == '.svg':
        _validate_svg(content)
    else:
        _validate_raster(content)

    return uploaded
