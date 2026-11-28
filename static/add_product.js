(function () {
    'use strict';

    const form = document.getElementById('productForm');
    const errorBox = document.getElementById('formError');
    const submitBtn = document.getElementById('submitBtn');
    const fileInput = document.getElementById('photo');

    const MAX_SIZE = 5 * 1024 * 1024;
    const ALLOWED = ['image/jpeg', 'image/png', 'image/webp'];

    function showError(message) {
        errorBox.textContent = message;
        errorBox.hidden = false;
    }

    function clearError() {
        errorBox.hidden = true;
        errorBox.textContent = '';
    }

    function setLoading(isLoading) {
        submitBtn.disabled = isLoading;
        submitBtn.textContent = isLoading ? 'Сохраняем…' : 'Сохранить запчасть';
    }

    function fail(message) {
        setLoading(false);
        showError(message);
    }

    form.addEventListener('submit', async function (event) {
        event.preventDefault();
        clearError();

        const title = document.getElementById('title').value.trim();
        const price = Number(document.getElementById('price').value);
        const stockQty = Number(document.getElementById('stock_qty').value || 0);
        const description = document.getElementById('description').value.trim();
        const categoryId = Number(document.getElementById('category_id').value);

        if (title.length < 2) { return fail('Название слишком короткое'); }
        if (!Number.isFinite(price) || price < 0) { return fail('Укажите корректную цену'); }
        if (!categoryId) { return fail('Выберите категорию'); }

        setLoading(true);

        try {
            let photoKey = null;

            if (fileInput.files.length) {
                const file = fileInput.files[0];

                if (!ALLOWED.includes(file.type)) {
                    return fail('Разрешены только JPEG, PNG и WebP');
                }
                if (file.size > MAX_SIZE) {
                    return fail('Файл больше 5 МБ');
                }

                const formData = new FormData();
                formData.append('file', file);

                const upload = await fetch('/admin/parts/photo', {
                    method: 'POST',
                    body: formData
                });
                const uploadData = await upload.json().catch(() => ({}));

                if (!upload.ok) {
                    return fail(uploadData.detail || 'Не удалось загрузить фото');
                }
                photoKey = uploadData.photo_key;
            }

            const response = await fetch('/admin/parts', {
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

            const data = await response.json().catch(() => ({}));

            if (!response.ok) {
                return fail(data.detail || 'Не удалось сохранить запчасть');
            }

            window.location.href = '/shop';
        } catch (error) {
            console.error(error);
            fail('Сервер недоступен, попробуйте позже');
        }
    });
})();