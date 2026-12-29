(function () {
  'use strict';

  var form = document.getElementById('regForm');
  if (!form) return;

  var submitBtn = document.getElementById('regSubmit');
  var buttonLabel = submitBtn ? submitBtn.textContent : 'Создать аккаунт';

  function setLoading(loading) {
    if (!submitBtn) return;
    submitBtn.disabled = loading;
    submitBtn.textContent = loading ? 'Создаём…' : buttonLabel;
  }

  form.addEventListener('submit', async function (event) {
    event.preventDefault();

    var name = document.getElementById('name').value.trim();
    var surname = document.getElementById('surname').value.trim();
    var email = document.getElementById('email').value.trim();
    var phone = document.getElementById('phone').value.trim();
    var password = document.getElementById('password').value;
    var password2 = document.getElementById('password2').value;
    var agree = form.querySelector('input[name="agree"]');

    if (!name || !surname || !email || !phone) {
      window.tbToast('Заполните все обязательные поля', 'error');
      return;
    }

    if (password.length < 8) {
      window.tbToast('Пароль должен быть не короче 8 символов', 'error');
      return;
    }

    if (password !== password2) {
      window.tbToast('Пароли не совпадают', 'error');
      return;
    }

    if (!agree || !agree.checked) {
      window.tbToast('Подтвердите обработку персональных данных', 'error');
      return;
    }

    setLoading(true);

    try {
      var response = await fetch('/registration/person', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: name,
          middle_name: '',
          surname: surname,
          email: email,
          phone: phone,
          password: password
        })
      });

      var data = await response.json().catch(function () { return {}; });

      if (response.ok && data.status) {
        window.tbToast('Аккаунт создан. Сейчас перенаправим на вход.');
        setTimeout(function () {
          window.location.href = '/login';
        }, 1200);
        return;
      }

      window.tbToast(window.tbErrorText(data, 'Не удалось зарегистрировать аккаунт'), 'error');
    } catch (error) {
      console.error(error);
      window.tbToast('Сервер недоступен, попробуйте позже', 'error');
    } finally {
      setLoading(false);
    }
  });

})();
