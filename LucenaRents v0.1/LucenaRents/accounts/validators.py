import re
from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _


class StrongPasswordValidator:
    def validate(self, password, user=None):
        if not re.search(r'[A-Z]', password):
            raise ValidationError(_("Password must contain at least one uppercase letter (A-Z)."), code='password_no_upper')
        if not re.search(r'[a-z]', password):
            raise ValidationError(_("Password must contain at least one lowercase letter (a-z)."), code='password_no_lower')
        if not re.search(r'\d', password):
            raise ValidationError(_("Password must contain at least one numeric digit (0-9)."), code='password_no_digit')
        if not re.search(r'[!@#$%^&*(),.?":{}|<>_\-+=\[\]\\\/~`]', password):
            raise ValidationError(_("Password must contain at least one special character (e.g. @, #, $, !, %)."), code='password_no_special')

    def get_help_text(self):
        return _("Your password must be at least 10 characters long and include uppercase, lowercase, a number, and a special character.")


def validate_ph_phone(value):
    cleaned = re.sub(r'[\s\-()]', '', value or '')
    if not re.match(r'^(09|\+639)\d{9}$', cleaned):
        raise ValidationError(_("Enter a valid Philippine mobile number (e.g., 09171234567 or +639171234567)."))
    return cleaned


def sanitize_plain_text(value):
    if not value:
        return ''
    cleaned = value.replace('\x00', '')
    cleaned = re.sub(r'<[^>]*?>', '', cleaned)
    return cleaned.strip()
