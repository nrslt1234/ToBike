(function () {
  'use strict';

  var catalog = document.querySelector('.catalog');
  if (!catalog) return;

  catalog.classList.add('has-js');

  var radios = Array.prototype.slice.call(catalog.querySelectorAll('input[name="cat"]'));
  var labels = Array.prototype.slice.call(catalog.querySelectorAll('.chips label'));
  var cards = Array.prototype.slice.call(catalog.querySelectorAll('.product-card'));
  var search = document.getElementById('shopSearch');
  var empty = catalog.querySelector('[data-empty]');

  function currentCategory() {
    var checked = radios.filter(function (radio) { return radio.checked; })[0];
    return checked ? checked.value : 'all';
  }

  function labelFor(radio) {
    return labels.filter(function (label) { return label.htmlFor === radio.id; })[0] || null;
  }

  function apply() {
    var category = currentCategory();
    var query = search ? search.value.trim().toLowerCase() : '';
    var visible = 0;

    cards.forEach(function (card) {
      var matchesCategory = category === 'all' || card.dataset.cat === category;
      var haystack = [
        card.dataset.title || '',
        card.dataset.description || '',
        card.dataset.category || ''
      ].join(' ').toLowerCase();
      var matchesQuery = !query || haystack.indexOf(query) !== -1;
      var show = matchesCategory && matchesQuery;

      card.hidden = !show;
      if (show) visible++;
    });

    labels.forEach(function (label) {
      var input = document.getElementById(label.htmlFor);
      label.classList.toggle('is-active', Boolean(input) && input.checked);
    });

    if (empty) {
      empty.hidden = !(cards.length > 0 && visible === 0);
    }
  }

  radios.forEach(function (radio) {
    radio.addEventListener('change', apply);

    var label = labelFor(radio);
    if (label) {
      radio.addEventListener('focus', function () { label.classList.add('is-focus'); });
      radio.addEventListener('blur', function () { label.classList.remove('is-focus'); });
    }
  });

  if (search) {
    var params = new URLSearchParams(window.location.search);

    if (params.get('q') && !search.value) {
      search.value = params.get('q');
    }

    search.addEventListener('input', function () {
      apply();

      var url = new URL(window.location.href);
      var value = search.value.trim();

      if (value) url.searchParams.set('q', value);
      else url.searchParams.delete('q');

      window.history.replaceState(null, '', url);
    });
  }

  apply();

})();
