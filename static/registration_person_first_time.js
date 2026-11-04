
function showNotification(message, type = 'success') {
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.innerHTML = `
        <i class="fas fa-${type === 'success' ? 'check' : 'exclamation'}"></i>
        ${message}
    `;

    // Стили для уведомления (добавить в CSS)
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


async function RegPersonForFirstTime(event) {
    event.preventDefault();
    const name = document.getElementById("name").value;
    const surname = document.getElementById("surname").value;
    const email = document.getElementById("email").value;
    const phone = document.getElementById("phone").value;
    const password = document.getElementById("password").value;

    const password2 = document.getElementById('password2').value;
        if (password !== password2) {
            showNotification('Пароли не совпадают', 'error');
            return;
        }

    const RegData = {
        name: name,
        middle_name: "",
        surname : surname,
        email: email,
        phone: phone,
        password: password
    };

    try {
        const response = await fetch('/registration/person', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(RegData)
        });

        const result = await response.json().catch(() => ({}));





        if (response.ok && result.status) {
            showNotification('Пользователь успешно зарегистрирован!');
            document.getElementById('regForm').reset();
        } else {
            showNotification(result.detail || 'Не удалось зарегистрировать', 'error');
        }
    } catch (error) {
        console.error('Ошибка:', error);
        showNotification('Произошла ошибка', 'error');
    }
}