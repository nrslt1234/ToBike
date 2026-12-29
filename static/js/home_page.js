(function () {
  'use strict';

  /* ---------- Слайдер на первом экране ---------- */
  var slider = document.querySelector('[data-slider]');

  if (slider) {
    var track = slider.querySelector('[data-slider-track]');
    var slides = track ? Array.prototype.slice.call(track.children) : [];
    var prevBtn = slider.querySelector('[data-slider-prev]');
    var nextBtn = slider.querySelector('[data-slider-next]');
    var dotsWrap = slider.querySelector('[data-slider-dots]');
    var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    var index = 0;
    var timer = null;
    var paused = false;
    var startX = 0;
    var startY = 0;
    var pointerDown = false;

    if (slides.length > 1) {
      slider.classList.add('is-ready');

      if (dotsWrap) {
        slides.forEach(function (_, i) {
          var dot = document.createElement('button');
          dot.type = 'button';
          dot.className = 'hero__dot' + (i === 0 ? ' is-active' : '');
          dot.setAttribute('aria-label', 'Слайд ' + (i + 1));
          dot.addEventListener('click', function () { go(i, true); });
          dotsWrap.appendChild(dot);
        });
      }

      slides.forEach(function (slide, i) {
        slide.setAttribute('aria-hidden', i === 0 ? 'false' : 'true');
        if ('inert' in slide) slide.inert = i !== 0;
      });
    }

    function go(nextIndex, byUser) {
      if (!slides.length) return;

      index = (nextIndex + slides.length) % slides.length;
      track.style.transform = 'translateX(-' + (index * 100) + '%)';

      slides.forEach(function (slide, i) {
        var active = i === index;
        slide.setAttribute('aria-hidden', active ? 'false' : 'true');
        if ('inert' in slide) slide.inert = !active;
      });

      if (dotsWrap) {
        Array.prototype.forEach.call(dotsWrap.children, function (dot, i) {
          dot.classList.toggle('is-active', i === index);
          dot.setAttribute('aria-current', i === index ? 'true' : 'false');
        });
      }

      if (byUser) restart();
    }

    function nextSlide() { go(index + 1, false); }
    function prevSlide() { go(index - 1, false); }

    function stop() {
      if (timer) {
        clearInterval(timer);
        timer = null;
      }
    }

    function start() {
      if (reduceMotion || slides.length < 2 || paused) return;
      stop();
      timer = setInterval(function () { go(index + 1, false); }, 5500);
    }

    function restart() {
      stop();
      start();
    }

    if (prevBtn) prevBtn.addEventListener('click', function () { prevSlide(); restart(); });
    if (nextBtn) nextBtn.addEventListener('click', function () { nextSlide(); restart(); });

    slider.addEventListener('mouseenter', function () { paused = true; stop(); });
    slider.addEventListener('mouseleave', function () { paused = false; start(); });
    slider.addEventListener('focusin', function () { paused = true; stop(); });
    slider.addEventListener('focusout', function () { paused = false; start(); });

    slider.addEventListener('keydown', function (event) {
      if (event.key === 'ArrowLeft') {
        event.preventDefault();
        prevSlide();
        restart();
      } else if (event.key === 'ArrowRight') {
        event.preventDefault();
        nextSlide();
        restart();
      }
    });

    slider.addEventListener('pointerdown', function (event) {
      if (event.pointerType === 'mouse') return;
      pointerDown = true;
      startX = event.clientX;
      startY = event.clientY;
    });

    slider.addEventListener('pointerup', function (event) {
      if (!pointerDown) return;
      pointerDown = false;

      var dx = event.clientX - startX;
      var dy = event.clientY - startY;

      if (Math.abs(dx) > 45 && Math.abs(dx) > Math.abs(dy)) {
        if (dx < 0) nextSlide();
        else prevSlide();
        restart();
      }
    });

    slider.addEventListener('pointercancel', function () { pointerDown = false; });

    document.addEventListener('visibilitychange', function () {
      if (document.hidden) stop();
      else start();
    });

    start();
  }

  /* ---------- Запчасти на главной: подтягиваем из магазина ---------- */
  var featured = document.querySelector('[data-featured]');

  if (featured) {
    fetch('/shop', { headers: { 'X-Requested-With': 'fetch' } })
      .then(function (response) {
        if (!response.ok) throw new Error('bad response');
        return response.text();
      })
      .then(function (html) {
        var doc = new DOMParser().parseFromString(html, 'text/html');
        var cards = Array.prototype.slice.call(doc.querySelectorAll('.product-card')).slice(0, 4);

        if (!cards.length) throw new Error('no products');

        featured.innerHTML = '';
        cards.forEach(function (card) {
          card.hidden = false;
          featured.appendChild(document.importNode(card, true));
        });
      })
      .catch(function () {
        featured.innerHTML = '<p class="featured__fallback">Каталог запчастей — в <a href="/shop">магазине</a>.</p>';
      });
  }

  /* ---------- Статус мастерской (Краснодар, UTC+3) ---------- */
  var statusEl = document.getElementById('status');
  var statusText = document.getElementById('statusText');

  if (statusEl && statusText) {
    var closedDays = [3, 4];
    var now = new Date();
    var krasnodar = new Date(now.getTime() + now.getTimezoneOffset() * 60000 + 3 * 3600000);
    var day = krasnodar.getDay();
    var hours = krasnodar.getHours() + krasnodar.getMinutes() / 60;
    var closedDay = closedDays.indexOf(day) !== -1;
    var inBreak = hours >= 14 && hours < 15;
    var open = !closedDay && !inBreak && hours >= 10 && hours < 19;
    var names = ['вс', 'пн', 'вт', 'ср', 'чт', 'пт', 'сб'];

    if (open) {
      statusText.textContent = 'Сейчас открыто · до 19:00';
    } else if (!closedDay && inBreak) {
      statusEl.setAttribute('data-state', 'closed');
      statusText.textContent = 'Перерыв · откроемся в 15:00';
    } else {
      statusEl.setAttribute('data-state', 'closed');

      var label = '';
      if (!closedDay && hours < 10) {
        label = 'сегодня в 10:00';
      } else {
        for (var i = 1; i <= 7; i++) {
          var nextDay = (day + i) % 7;
          if (closedDays.indexOf(nextDay) === -1) {
            label = names[nextDay] + ' в 10:00';
            break;
          }
        }
      }

      statusText.textContent = 'Сейчас закрыто · откроемся ' + label;
    }
  }

})();
