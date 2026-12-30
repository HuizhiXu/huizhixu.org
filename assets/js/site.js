(() => {
  const languages = document.querySelector('.language-menu');
  if (languages) {
    document.addEventListener('keydown', event => {
      if (event.key === 'Escape' && languages.open) {
        languages.open = false;
        languages.querySelector('summary').focus();
      }
    });
    document.addEventListener('click', event => {
      if (!languages.contains(event.target)) languages.open = false;
    });
  }

  const toggle = document.querySelector('.toggle-dark-mode');
  const reflectTheme = () => toggle?.setAttribute('aria-pressed', String(document.documentElement.classList.contains('dark')));
  reflectTheme();
  toggle?.addEventListener('click', () => {
    const dark = document.documentElement.classList.toggle('dark');
    try { localStorage.setItem('darkmode', dark ? 'dark' : 'light'); } catch (_) {}
    reflectTheme();
  });
})();
