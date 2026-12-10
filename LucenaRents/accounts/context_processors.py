from django.forms.utils import ErrorDict, ErrorList
from .forms import SecureLoginForm, SecureRegistrationForm


def auth_modal_forms(request):
    if request.user.is_authenticated:
        return {}

    modal_state = request.session.pop('auth_modal_state', None)
    open_auth_modal = ''
    auth_next_url = request.GET.get('next', '')

    login_form = SecureLoginForm()
    register_form = SecureRegistrationForm()

    if isinstance(modal_state, dict):
        open_auth_modal = modal_state.get('mode', '')
        auth_next_url = modal_state.get('next') or auth_next_url
        saved_post = modal_state.get('post') or {}
        saved_errors = modal_state.get('errors') or {}

        if open_auth_modal == 'login' and saved_post:
            login_form = SecureLoginForm(data=saved_post)
            login_form._errors = ErrorDict({
                field: ErrorList(msgs) for field, msgs in saved_errors.items()
            })
        elif open_auth_modal == 'register' and saved_post:
            register_form = SecureRegistrationForm(data=saved_post)
            register_form._errors = ErrorDict({
                field: ErrorList(msgs) for field, msgs in saved_errors.items()
            })

    return {
        'auth_login_form': login_form,
        'auth_register_form': register_form,
        'open_auth_modal': open_auth_modal,
        'auth_next_url': auth_next_url,
    }