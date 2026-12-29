(function () {
  'use strict';

  var stepEmail = document.getElementById('stepEmail');
  var stepCode = document.getElementById('stepCode');
  var emailOut = document.getElementById('emailOut');
  var errorBox = document.getElementById('errorBox');
  var emailInput = document.getElementById('email');
  var formEmail = document.getElementById('formEmail');
  var formCode = document.getElementById('formCode');
  var codeInput = document.getElementById('code');
  var passwordInput = document.getElementById('password');
  var password2Input = document.getElementById('password2');
  var resendLink = document.getElementById('resendLink');

  if (!stepEmail || !stepCode || !formEmail || !formCode) return;

  var currentEmail = '';
  var emailSubmit = formEmail.querySelector('button[type="submit"]');
  var codeSubmit = formCode.querySelector('button[type="submit"]');
  var emailLabel = emailSubmit ? emailSubmit.textContent : 'Отправить код';
  var codeLabel = codeSubmit ? codeSubmit.textContent : 'Сменить пароль';

  function showError(message) {
    if (!errorBox) return;
    errorBox.textContent = message;
    errorBox.hidden = false;
  }

  function clearError() {
    if (!errorBox) return;
    errorBox.hidden = true;
    errorBox.textContent = '';
  }

  function setEmailLoading(loading) {
    if (!emailSubmit) return;
    emailSubmit.disabled = loading;
    emailSubmit.textContent = loading ? 'Отправляем…' : emailLabel;
  }

  function setCodeLoading(loading) {
    if (!codeSubmit) return;
    codeSubmit.disabled = loading;
    codeSubmit.textContent = loading ? 'Сохраняем…' : codeLabel;
  }

  async function sendCode(email) {
    clearError();
    setEmailLoading(true);

    try {
      var response = await fetch('/password/forgot', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: email })
      });

      var data = await response.json().catch(function () { return {}; });

      if (!response.ok) {
        showError(window.tbErrorText(data, 'Не удалось отправить код'));
        return;
      }

      currentEmail = email;
      if (emailOut) emailOut.textContent = email;

      stepEmail.hidden = true;
      stepCode.hidden = false;

      if (codeInput) codeInput.focus();
    } catch (error) {
      console.error(error);
      showError('Сервер недоступен, попробуйте позже');
    } finally {
      setEmailLoading(false);
    }
  }

  formEmail.addEventListener('submit', function (event) {
    event.preventDefault();

    var email = emailInput.value.trim();
    if (!email) {
      showError('Укажите email');
      return;
    }

    sendCode(email);
  });

  formCode.addEventListener('submit', async function (event) {
    event.preventDefault();
    clearError();

    var code = codeInput.value.trim();
    var password = passwordInput.value;
    var password2 = password2Input.value;

    if (code.length !== 6) {
      showError('Введите шестизначный код');
      return;
    }
    if (password.length < 8) {
      showError('Пароль должен быть не короче 8 символов');
      return;
    }
    if (password !== password2) {
      showError('Пароли не совпадают');
      return;
    }

    setCodeLoading(true);

    try {
      var verify = await fetch('/password/forgot/code/verify', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: currentEmail, code: code })
      });

      var verifyData = await verify.json().catch(function () { return {}; });

      if (!verify.ok) {
        showError(window.tbErrorText(verifyData, 'Неверный код'));
        return;
      }

      var change = await fetch('/password/forgot/code/new', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: currentEmail, new_password: password })
      });

      var changeData = await change.json().catch(function () { return {}; });

      if (!change.ok) {
        showError(window.tbErrorText(changeData, 'Не удалось сменить пароль'));
        return;
      }

      window.tbToast('Пароль изменён. Переходим ко входу.');
      setTimeout(function () {
        window.location.href = '/login';
      }, 900);
    } catch (error) {
      console.error(error);
      showError('Сервер недоступен, попробуйте позже');
    } finally {
      setCodeLoading(false);
    }
  });

  if (resendLink) {
    resendLink.addEventListener('click', function (event) {
      event.preventDefault();
      if (!currentEmail) return;
      sendCode(currentEmail);
    });
  }

})();
