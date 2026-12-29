(function () {
  'use strict';

  var form = document.getElementById('loginForm');
  if (!form) return;

  var submitBtn = document.getElementById('loginSubmit');
  var emailInput = document.getElementById('email');
  var passwordInput = document.getElementById('password');
  var buttonLabel = submitBtn ? submitBtn.textContent : 'Войти';

  function setLoading(loading) {
    if (!submitBtn) return;
    submitBtn.disabled = loading;
    submitBtn.textContent = loading ? 'Входим…' : buttonLabel;
  }

  form.addEventListener('submit', async function (event) {
    event.preventDefault();

    var email = emailInput.value.trim();
    var password = passwordInput.value;

    if (!email || !password) {
      window.tbToast('Заполните email и пароль', 'error');
      return;
    }

    setLoading(true);

    try {
      var response = await fetch('/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: email, password: password })
      });

      var data = await response.json().catch(function () { return {}; });

      if (response.ok && data.status) {
        window.location.href = '/personalaccount';
        return;
      }

      window.tbToast(window.tbErrorText(data, 'Неверный email или пароль'), 'error');
    } catch (error) {
      console.error(error);
      window.tbToast('Сервер недоступен, попробуйте позже', 'error');
    } finally {
      setLoading(false);
    }
  });

})();
