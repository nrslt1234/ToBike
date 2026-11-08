const stepEmail = document.getElementById('stepEmail');
const stepCode  = document.getElementById('stepCode');
const emailOut  = document.getElementById('emailOut');
const errorBox  = document.getElementById('errorBox');

let currentEmail = '';

const showError = (msg) => { errorBox.textContent = msg; errorBox.hidden = false; };
const clearError = () => { errorBox.hidden = true; };

document.getElementById('formEmail').addEventListener('submit', async (e) => {
    e.preventDefault();
    clearError();

    const email = document.getElementById('email').value.trim();

    const res = await fetch('/password/forgot', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email })
    });
    const data = await res.json().catch(() => ({}));

    if (!res.ok) {
        showError(data.detail || 'Не удалось отправить код');
        return;
    }

    currentEmail = email;
    emailOut.textContent = email;
    stepEmail.hidden = true;
    stepCode.hidden = false;
    document.getElementById('code').focus();
});

document.getElementById('formCode').addEventListener('submit', async (e) => {
    e.preventDefault();
    clearError();

    const code = document.getElementById('code').value.trim();
    const password = document.getElementById('password').value;
    const password2 = document.getElementById('password2').value;

    if (password.length < 8) return showError('Пароль короче 8 символов');
    if (password !== password2) return showError('Пароли не совпадают');

    // 1. проверяем код — сервер выдаёт пропуск в сессию
    const v = await fetch('/password/forgot/code/verify', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: currentEmail, code })
    });
    const vd = await v.json().catch(() => ({}));
    if (!v.ok) return showError(vd.detail || 'Неверный код');

    // 2. меняем пароль — сервер проверяет пропуск
    const n = await fetch('/password/forgot/code/new', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: currentEmail, new_password: password })
    });
    const nd = await n.json().catch(() => ({}));
    if (!n.ok) return showError(nd.detail || 'Не удалось сменить пароль');

    window.location.href = '/login';
});