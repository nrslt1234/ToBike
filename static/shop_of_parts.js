
(function () {
    'use strict';

    // Получаем все радиокнопки выбора категории.
    const radios = document.querySelectorAll('input[name="cat"]');

    // Получаем все карточки товаров, у которых указан data-cat.
    const cards = document.querySelectorAll('.card[data-cat]');

    // Получаем подписи (label) к радиокнопкам категорий.
    const labels = document.querySelectorAll('.chips label');

    // Функция фильтрации товаров по выбранной категории.
    function apply(value) {

        // Перебираем все карточки товаров.
        cards.forEach((card) => {

            // Скрываем карточку, если выбрана не категория "Все"
            // и категория товара не совпадает с выбранной.
            card.hidden = value !== 'all' && card.dataset.cat !== value;
        });

        // Перебираем все подписи категорий.
        labels.forEach((label) => {

            // Находим радиокнопку, связанную с текущей подписью.
            const input = document.getElementById(label.htmlFor);

            // Добавляем класс is-active, если радиокнопка выбрана.
            // Если не выбрана — удаляем этот класс.
            label.classList.toggle(
                'is-active',
                Boolean(input) && input.checked
            );
        });
    }

    // Добавляем каждой радиокнопке обработчик изменения.
    radios.forEach((radio) => {
        radio.addEventListener('change', () => {

            // Запускаем фильтрацию с выбранной категорией.
            apply(radio.value);
        });
    });

    // При открытии страницы показываем все товары.
    apply('all');

})();
