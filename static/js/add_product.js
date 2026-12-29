(function () {
  'use strict';

  var form = document.getElementById('productForm');
  if (!form) return;

  var errorBox = document.getElementById('formError');
  var submitBtn = document.getElementById('submitBtn');
  var fileInput = document.getElementById('photo');
  var fileName = document.getElementById('photoName');
  var preview = document.getElementById('photoPreview');
  var previewImg = document.getElementById('photoPreviewImg');
  var buttonLabel = submitBtn ? submitBtn.textContent : 'Сохранить запчасть';

  var MAX_SIZE = 5 * 1024 * 1024;
  var ALLOWED = ['image/jpeg', 'image/png', 'image/webp'];
  var previewUrl = null;

  function showError(message) {
    if (!errorBox) return;
    errorBox.textContent = message;
    errorBox.hidden = false;
    if (typeof errorBox.scrollIntoView === 'function') {
      errorBox.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  }

  function clearError() {
    if (!errorBox) return;
    errorBox.hidden = true;
    errorBox.textContent = '';
  }

  function setLoading(loading) {
    if (!submitBtn) return;
    submitBtn.disabled = loading;
    submitBtn.textContent = loading ? 'Сохраняем…' : buttonLabel;
  }

  function fail(message) {
    setLoading(false);
    showError(message);
  }

  function resetPreview() {
    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
      previewUrl = null;
    }
    if (preview) preview.hidden = true;
    if (previewImg) previewImg.removeAttribute('src');
    if (fileName) fileName.textContent = 'Файл не выбран';
  }

  if (fileInput) {
    fileInput.addEventListener('change', function () {
      clearError();

      if (!fileInput.files || !fileInput.files.length) {
        resetPreview();
        return;
      }

      var file = fileInput.files[0];

      if (ALLOWED.indexOf(file.type) === -1) {
        fileInput.value = '';
        resetPreview();
        showError('Разрешены только JPEG, PNG и WebP');
        return;
      }

      if (file.size > MAX_SIZE) {
        fileInput.value = '';
        resetPreview();
        showError('Файл больше 5 МБ');
        return;
      }

      if (previewUrl) URL.revokeObjectURL(previewUrl);
      previewUrl = URL.createObjectURL(file);

      if (fileName) fileName.textContent = file.name;
      if (previewImg) previewImg.src = previewUrl;
      if (preview) preview.hidden = false;
    });
  }

  form.addEventListener('submit', async function (event) {
    event.preventDefault();
    clearError();

    var title = document.getElementById('title').value.trim();
    var price = Number(document.getElementById('price').value);
    var stockQty = Number(document.getElementById('stock_qty').value || 0);
    var description = document.getElementById('description').value.trim();
    var categoryId = Number(document.getElementById('category_id').value);

    if (title.length < 2) return fail('Название слишком короткое');
    if (!Number.isFinite(price) || price < 0) return fail('Укажите корректную цену');
    if (!Number.isFinite(stockQty) || stockQty < 0) return fail('Укажите корректное количество');
    if (!categoryId) return fail('Выберите категорию');

    setLoading(true);

    try {
      var photoKey = null;

      if (fileInput && fileInput.files.length) {
        var file = fileInput.files[0];

        if (ALLOWED.indexOf(file.type) === -1) return fail('Разрешены только JPEG, PNG и WebP');
        if (file.size > MAX_SIZE) return fail('Файл больше 5 МБ');

        var formData = new FormData();
        formData.append('file', file);

        var upload = await fetch('/admin/parts/photo', {
          method: 'POST',
          body: formData
        });

        var uploadData = await upload.json().catch(function () { return {}; });

        if (!upload.ok) {
          return fail(window.tbErrorText(uploadData, 'Не удалось загрузить фото'));
        }

        photoKey = uploadData.photo_key;
      }

      var response = await fetch('/admin/parts', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: title,
          price: price,
          stock_qty: stockQty,
          description: description,
          photo_key: photoKey,
          category_id: categoryId
        })
      });

      var data = await response.json().catch(function () { return {}; });

      if (!response.ok) {
        return fail(window.tbErrorText(data, 'Не удалось сохранить запчасть'));
      }

      window.tbToast('Запчасть добавлена в магазин.');
      setTimeout(function () {
        window.location.href = '/shop';
      }, 700);
    } catch (error) {
      console.error(error);
      fail('Сервер недоступен, попробуйте позже');
    }
  });

})();
