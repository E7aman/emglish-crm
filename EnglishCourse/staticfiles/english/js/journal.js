document.addEventListener('DOMContentLoaded', () => {
  const rows = document.querySelectorAll('.ledger-row[data-status]');

  function fmt(n){
    return new Intl.NumberFormat('ru-RU', { maximumFractionDigits: 2 }).format(n);
  }

  function recalcRow(rowId){
    const lessonsInput = document.querySelector(`.input-lessons[data-row="${rowId}"]`);
    const priceInput   = document.querySelector(`.input-price[data-row="${rowId}"]`);
    const totalEl      = document.querySelector(`.total-cost[data-row="${rowId}"]`);
    if (!lessonsInput || !priceInput || !totalEl) return;
    const lessons = parseFloat(lessonsInput.value) || 0;
    const price   = parseFloat(priceInput.value) || 0;
    totalEl.textContent = fmt(lessons * price);
  }

  function recalcSummary(){
    let paid = 0, debt = 0, total = 0;
    rows.forEach(row => {
      const rowId = row.querySelector('.status-hidden').dataset.row;
      const status = row.querySelector('.status-hidden').value;
      const lessonsInput = row.querySelector('.input-lessons');
      const priceInput = row.querySelector('.input-price');
      const lessons = parseFloat(lessonsInput.value) || 0;
      const price = parseFloat(priceInput.value) || 0;
      total += lessons * price;
      if (status === 'PAID') paid++;
      if (status === 'DEBT') debt++;
    });
    const paidEl = document.getElementById('sumPaidCount');
    const debtEl = document.getElementById('sumDebtCount');
    const totalEl = document.getElementById('sumTotal');
    if (paidEl) paidEl.textContent = paid;
    if (debtEl) debtEl.textContent = debt;
    if (totalEl) totalEl.textContent = fmt(total);
  }

  document.querySelectorAll('.input-lessons, .input-price').forEach(input => {
    input.addEventListener('input', () => {
      recalcRow(input.dataset.row);
      recalcSummary();
    });
  });

  document.querySelectorAll('.stamp-select').forEach(group => {
    const rowId = group.dataset.row;
    const hiddenInput = document.querySelector(`.status-hidden[data-row="${rowId}"]`);
    const stamps = group.querySelectorAll('.stamp');

    stamps.forEach(stamp => {
      stamp.addEventListener('click', () => {
        stamps.forEach(s => s.classList.remove('is-active'));
        stamp.classList.add('is-active');
        hiddenInput.value = stamp.dataset.value;

        const row = group.closest('.ledger-row');
        row.dataset.status = stamp.dataset.value;

        stamp.classList.remove('stamp-slam');
        requestAnimationFrame(() => stamp.classList.add('stamp-slam'));

        recalcSummary();
      });
    });
  });

  recalcSummary();
});