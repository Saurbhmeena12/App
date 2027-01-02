const sidebar = document.getElementById('sidebar');
const menuButton = document.getElementById('menuButton');
const themeToggle = document.getElementById('themeToggle');
const toast = document.getElementById('toast');
const toastText = document.getElementById('toastText');
const navItems = document.querySelectorAll('.nav-item');

menuButton.addEventListener('click', () => sidebar.classList.toggle('open'));

themeToggle.addEventListener('click', () => {
  document.body.classList.toggle('dark');
  showToast(document.body.classList.contains('dark') ? 'Dark theme enabled' : 'Light theme enabled');
});

navItems.forEach(item => {
  item.addEventListener('click', () => {
    navItems.forEach(nav => nav.classList.remove('active'));
    item.classList.add('active');
    sidebar.classList.remove('open');
    const view = item.dataset.view;
    if (view !== 'dashboard') showToast(`${item.textContent.trim()} section selected`);
  });
});

document.querySelectorAll('[data-view-link]').forEach(button => {
  button.addEventListener('click', () => {
    const target = document.querySelector(`[data-view="${button.dataset.viewLink}"]`);
    if (target) target.click();
  });
});

function showToast(message) {
  toastText.textContent = message;
  toast.classList.add('show');
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => toast.classList.remove('show'), 2200);
}

document.getElementById('startTestButton').addEventListener('click', () => {
  showToast('Practice session is ready');
});

document.querySelectorAll('[data-test]').forEach(test => {
  test.addEventListener('click', () => showToast('Opening test preview'));
});

document.querySelectorAll('[data-task]').forEach(task => {
  task.addEventListener('click', () => {
    task.classList.toggle('complete');
    const check = task.querySelector('.task-check');
    check.textContent = task.classList.contains('complete') ? '✓' : '';
  });
});

const searchInput = document.getElementById('searchInput');
document.addEventListener('keydown', event => {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
    event.preventDefault();
    searchInput.focus();
  }
});

searchInput.addEventListener('keydown', event => {
  if (event.key === 'Enter' && searchInput.value.trim()) {
    showToast(`Searching for "${searchInput.value.trim()}"`);
  }
});
