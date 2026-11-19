document.addEventListener('DOMContentLoaded', function () {
    const navToggle = document.getElementById('navToggle');
    const navLinks = document.getElementById('navLinks');
    if (navToggle && navLinks) {
        navToggle.addEventListener('click', () => navLinks.classList.toggle('open'));
    }

    const userMenuBtn = document.getElementById('userMenuBtn');
    const userDropdown = document.getElementById('userDropdown');
    if (userMenuBtn && userDropdown) {
        userMenuBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            userDropdown.classList.toggle('open');
        });
        document.addEventListener('click', () => userDropdown.classList.remove('open'));
    }

    document.querySelectorAll('.js-save-form').forEach((form) => {
        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            const btn = form.querySelector('button');
            const csrfToken = form.querySelector('[name=csrfmiddlewaretoken]').value;
            try {
                const resp = await fetch(form.action, {
                    method: 'POST',
                    headers: { 'X-CSRFToken': csrfToken, 'X-Requested-With': 'XMLHttpRequest' },
                });
                if (resp.ok) {
                    const data = await resp.json();
                    btn.classList.toggle('saved', data.saved);
                    btn.textContent = data.saved ? '♥' : '♡';
                } else if (resp.status === 403 || resp.redirected) {
                    window.location.href = '/accounts/login/';
                }
            } catch (err) {
                form.submit();
            }
        });
    });

    const chatBox = document.getElementById('chatMessagesBox');
    if (chatBox) chatBox.scrollTop = chatBox.scrollHeight;
});
