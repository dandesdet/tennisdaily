// Форма «Предложить корт»: одна на главную и /courts/. Разметка — в index.html, в каталог ее копирует scripts/build_courts_json.py.
(() => {
  const dialog = document.getElementById('court-suggestion-dialog');
  const form = dialog.querySelector('.coach-form');
  const name = document.getElementById('suggested-court-name');
  const location = document.getElementById('suggested-court-location');
  const details = document.getElementById('suggested-court-details');
  const labels = {
    ru: ['Предложение для карты Tennis Daily', 'Корт', 'Адрес или ссылка', 'Подробности', 'Введите название корта.'],
    uz: ['Tennis Daily xaritasi uchun taklif', 'Kort', 'Manzil yoki havola', 'Tafsilotlar', 'Kort nomini kiriting.'],
    en: ['Tennis Daily court suggestion', 'Court', 'Address or link', 'Details', 'Enter the court name.'],
  };
  document.getElementById('court-suggestion-open').addEventListener('click', () => dialog.showModal());
  dialog.addEventListener('click', e => { if (e.target === dialog) dialog.close(); });
  name.addEventListener('input', () => name.setCustomValidity(''));
  form.addEventListener('submit', event => {
    const [heading, courtLabel, locationLabel, detailsLabel, missingName] = labels[document.documentElement.lang] || labels.uz;
    const courtName = name.value.trim();
    if (!courtName) {
      event.preventDefault();
      name.setCustomValidity(missingName);
      name.reportValidity();
      return;
    }
    const lines = [heading, `${courtLabel}: ${courtName}`];
    if (location.value.trim()) lines.push(`${locationLabel}: ${location.value.trim()}`);
    if (details.value.trim()) lines.push(`${detailsLabel}: ${details.value.trim()}`);
    form.elements.namedItem('text').value = lines.join('\n');
  });
})();
