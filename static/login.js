function showNotification(message, type = 'success') {
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;

    // Текст вставляем как текст, а не HTML: сообщение может прийти с сервера
    const icon = document.createElement('i');
    icon.className = `fas fa-${type === 'success' ? 'check' : 'exclamation'}`;
    notification.append(icon, document.createTextNode(' ' + message));

    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: ${type === 'success' ? '#2a9d8f' : '#e63946'};
        color: white;
        padding: 1rem 2rem;
        border-radius: 5px;
        box-shadow: 0 3px 10px rgba(0,0,0,0.2);
        z-index: 1000;
        animation: slideIn 0.3s ease;
    `;

    document.body.appendChild(notification);

    setTimeout(() => {
        notification.remove();
    }, 3000);
}


async function LoginTo(event) {
    event.preventDefault();

    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value;

    try {
        const response = await fetch('/login', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ email: email, password: password })
        });

        // Тело читаем всегда: и при успехе, и при ошибке
        const data = await response.json().catch(() => ({}));

        if (response.ok && data.status) {
            window.location.href = '/personalaccount';
            return;
        }

        showNotification(data.detail || 'Неверный email или пароль', 'error');
    } catch (error) {
        console.error('Ошибка:', error);
        showNotification('Сервер недоступен', 'error');
    }
}
