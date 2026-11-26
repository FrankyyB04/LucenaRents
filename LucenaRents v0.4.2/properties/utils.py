import io
import os
import uuid
from PIL import Image, ImageOps
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import InMemoryUploadedFile


ALLOWED_IMAGE_FORMATS = {'JPEG', 'PNG', 'WEBP'}
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB


def validate_and_process_image(uploaded_file, max_width=1600):
    if not uploaded_file:
        return None
    if uploaded_file.size > MAX_UPLOAD_BYTES:
        raise ValidationError("Each image must be 5 MB or smaller.")

    try:
        uploaded_file.seek(0)
        img = Image.open(uploaded_file)
        img.verify()
    except Exception:
        raise ValidationError("Invalid or corrupted image file.")

    uploaded_file.seek(0)
    img = Image.open(uploaded_file)

    if img.format not in ALLOWED_IMAGE_FORMATS:
        raise ValidationError("Unsupported format. Upload JPG, PNG, or WEBP images only.")

    img = ImageOps.exif_transpose(img)

    if img.mode in ('RGBA', 'P'):
        bg = Image.new('RGB', img.size, (255, 255, 255))
        if img.mode == 'RGBA':
            bg.paste(img, mask=img.split()[3])
        else:
            bg.paste(img)
        img = bg
    elif img.mode != 'RGB':
        img = img.convert('RGB')

    if img.width > max_width:
        ratio = max_width / float(img.width)
        new_height = max(1, int(float(img.height) * ratio))
        img = img.resize((max_width, new_height), Image.Resampling.LANCZOS)

    output = io.BytesIO()
    img.save(output, format='JPEG', quality=86, optimize=True)
    output.seek(0)

    new_filename = f"{uuid.uuid4().hex}.jpg"
    return InMemoryUploadedFile(
        output,
        'ImageField',
        new_filename,
        'image/jpeg',
        output.getbuffer().nbytes,
        None,
    )
