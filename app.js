/* Интерфейс портфолио. Карточки берутся из data.js, разметка не дублируется. */
(() => {
  'use strict';
  const data = window.PORTFOLIO;
  const copy = window.PORTFOLIO_COPY;
  const getSaved = (key, fallback) => { try { return localStorage.getItem(key) || fallback; } catch { return fallback; } };
  const save = (key, value) => { try { localStorage.setItem(key, value); } catch { /* Страница работает и без localStorage. */ } };
  let language = getSaved('artem-portfolio-language', 'ru') === 'en' ? 'en' : 'ru';
  let filter = 'all';
  let stage = 0;
  let flow = 0;
  let selectedProject = null;
  const history = [];
  let historyPosition = 0;
  const home = document.body.dataset.page === 'home';
  const preview = new URLSearchParams(location.search).get('preview') === '1';
  const $ = (selector) => document.querySelector(selector);
  const all = (selector) => [...document.querySelectorAll(selector)];
  const t = (key) => copy[language][key] || key;
  const text = (value) => typeof value === 'string' ? value : value[language];
  const escape = (value) => String(value).replace(/[&<>"']/g, (char) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
  const link = (url, label, cls = 'button secondary compact', download = false) =>
    `<a class="${cls}" href="${escape(url)}"${download ? ' download' : /^https?:/.test(url) ? ' target="_blank" rel="noopener"' : ''}>${escape(label)}</a>`;
  const tags = (project) => `<div class="tech-tags">${project.tech.map(item => `<span>${escape(item)}</span>`).join('')}</div>`;
  let observer;
  if ('IntersectionObserver' in window && !matchMedia('(prefers-reduced-motion: reduce)').matches && !preview) {
    document.documentElement.classList.add('motion-ready');
    observer = new IntersectionObserver(entries => entries.forEach(entry => {
      if (entry.isIntersecting) { entry.target.classList.add('in-view'); observer.unobserve(entry.target); }
    }), { threshold: 0.06 });
  }
  const observeCards = () => all('.reveal:not(.in-view)').forEach(element => observer ? observer.observe(element) : element.classList.add('in-view'));

  function demoAction(project) {
    return project.localDemo
      ? `<button class="button primary compact" type="button" data-demo="${project.id}">${escape(t('demo'))}</button>`
      : link(project.publicDemo, t('demo'), 'button primary compact');
  }

  // ИЗМЕНЕНИЕ 2: фильтр меняет список из массива, а не скрывает вручную написанные карточки.
  function renderProjects() {
    if (!home) return;
    const projects = data.projects.filter(project => filter === 'all' || project.filters.includes(filter));
    $('#project-grid').innerHTML = projects.map(project => `
      <article class="project-card reveal${project.id === 'moviematch' && filter === 'all' ? ' featured-card' : ''}" data-project-id="${project.id}">
        <button class="project-image-button" type="button" data-project="${project.id}" aria-label="${escape(t('details') + ': ' + text(project.title))}">
          <img src="${project.image}" alt="${escape(text(project.title))}" loading="lazy" width="1265" height="712">
        </button>
        <div class="project-body"><p class="project-kind">${escape(text(project.kind))}</p><h3>${escape(text(project.title))}</h3>
          <p class="project-description">${escape(text(project.description))}</p>${tags(project)}
          <div class="project-actions"><button class="button secondary compact" type="button" data-project="${project.id}">${escape(t('details'))}</button>${demoAction(project)}
          ${project.casePage ? link(project.casePage, t('case'), 'text-link') : ''}</div>
        </div>
      </article>`).join('') || `<p class="project-empty">${escape(t('empty'))}</p>`;
    $('#project-count').textContent = `${t('results')}: ${projects.length} / ${data.projects.length}`;
    all('[data-filter]').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.filter === filter)));
    observeCards();
  }

  function renderStages() {
    if (!home) return;
    $('#skill-stages').innerHTML = data.stages.map((item, index) => `<button class="stage-button" type="button" data-stage="${index}" aria-pressed="${index === stage}"><span>${escape(item.tech)}</span><strong>${escape(text(item.title))}</strong></button>`).join('');
    const item = data.stages[stage];
    $('#stage-panel').innerHTML = `<div><p class="stage-meta">${escape(t('stageProject'))} ${item.project}</p><h3>${escape(item.tech)}</h3></div><p>${escape(text(item.text))}</p>`;
  }

  function renderProjectDetail(project) {
    $('#dialog-body').innerHTML = `<img class="detail-image" src="${project.image}" alt="${escape(text(project.title))}"><div class="detail-body"><p class="project-kind">${escape(text(project.kind))}</p><h2 id="dialog-title">${escape(text(project.title))}</h2><p>${escape(text(project.description))}</p>${tags(project)}
      <section class="detail-section"><h3>${escape(t('learned'))}</h3><p>${escape(text(project.learned))}</p></section>
      <section class="detail-section"><h3>${escape(t('contribution'))}</h3><p>${escape(text(project.contribution))}</p></section>
      <div class="project-actions">${demoAction(project)}${project.bot ? link(project.bot, t('openBot')) : ''}${project.casePage ? link(project.casePage, t('case')) : ''}</div>
      <section class="detail-section" id="project-source"><h3>${escape(t('code'))}</h3><div class="code-list">${project.code.map(([name, path]) => link(path, name, '', true)).join('')}</div></section></div>`;
  }
  function openProject(id) {
    const project = data.projects.find(item => item.id === id);
    if (!project || !home) return;
    selectedProject = project;
    renderProjectDetail(project);
    const dialog = $('#project-dialog');
    if (!dialog.open) dialog.showModal();
    dialog.scrollTop = 0;
  }
  function openDemo(id) {
    const project = data.projects.find(item => item.id === id);
    if (!project?.localDemo) return;
    if ($('#project-dialog').open) $('#project-dialog').close();
    $('#demo-title').textContent = text(project.title);
    $('#demo-frame').src = project.localDemo;
    $('#demo-frame').title = text(project.title);
    $('#demo-dialog').showModal();
  }

  function terminalLine(message, echo = false) {
    const output = $('#terminal-output');
    if (!output) return;
    const line = document.createElement('div');
    line.className = echo ? 'terminal-line terminal-echo' : 'terminal-line';
    line.textContent = message;
    output.append(line);
    while (output.children.length > 100) output.firstElementChild.remove();
    output.scrollTop = output.scrollHeight;
  }
  function runCommand(raw, record = true) {
    const command = raw.trim().toLowerCase().replace(/\s+/g, ' ');
    if (!command) return;
    if (record) { history.push(raw.trim()); historyPosition = history.length; }
    if (command === 'clear') { $('#terminal-output').replaceChildren(); return; }
    terminalLine(`> ${raw.trim()}`, true);
    if (command === 'about') terminalLine(t('terminalAbout'));
    else if (command === 'help') terminalLine(t('terminalHelp').replace('1…5', `1…${data.projects.length}`));
    else if (command === 'skills') terminalLine(data.stages.map(item => item.tech).join('\n'));
    else if (command === 'projects') terminalLine(data.projects.map((project, index) => `${index + 1}. ${text(project.title)}`).join('\n'));
    else if (command === 'theme') { toggleTheme(); terminalLine(document.documentElement.dataset.theme); }
    else if (command === 'lang') { setLanguage(language === 'ru' ? 'en' : 'ru'); terminalLine(language.toUpperCase()); }
    else if (/^open \d+$/.test(command) && data.projects[Number(command.split(' ')[1]) - 1]) {
      const project = data.projects[Number(command.split(' ')[1]) - 1];
      terminalLine(`${t('terminalOpen')}: ${text(project.title)}`);
      openProject(project.id);
    } else terminalLine(t('terminalUnknown'));
  }

  function updateTheme(theme) {
    document.documentElement.dataset.theme = theme === 'dark' ? 'dark' : 'light';
    $('#theme-button')?.setAttribute('aria-pressed', String(theme === 'dark'));
    const color = $('meta[name="theme-color"]');
    if (color) color.content = theme === 'dark' ? '#0b101b' : '#f4f6fb';
  }
  function toggleTheme() {
    const theme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
    updateTheme(theme); save('artem-theme', theme);
  }

  // Фрагменты соответствуют реальным функциям movie_api.py и app.py.
  const snippets = [
    "if search_pressed or surprise_pressed:\n    try:\n        with st.spinner('Получаем фильмы из TMDB…'):\n            search(filters, surprise_pressed)\n    except MovieMatchError as error:\n        st.error(str(error))",
    "def params(self, page: int = 1):\n    params = {\n        'with_genres': '|'.join(map(str, genres)),\n        'vote_average.gte': self.min_rating,\n        'with_runtime.lte': self.max_runtime,\n        # ...\n    }\n    return params",
    "response = self.session.get(\n    self.gateway,\n    params={'api': api, 'payload': json.dumps({\n        'path': path, 'params': params\n    }, ensure_ascii=False)},\n    timeout=35\n)",
    "data = response.json()\nif not isinstance(data, dict):\n    raise MovieMatchError(\n        'Неожиданный формат ответа API.'\n    )\nreturn data",
    "# app.py → search()\ncandidates = rank_movies(\n    data.get('results', []),\n    replace(filters, count=9),\n    seed=random.randrange(2**31) if surprise else 42\n)\n# app.py → cards()\nst.info(explain(movie, filters))"
  ];
  function renderFlow() {
    if (home) return;
    all('[data-flow]').forEach(button => button.setAttribute('aria-pressed', String(Number(button.dataset.flow) === flow)));
    $('#flow-text').textContent = t(`flowText${flow}`);
    $('#flow-code').textContent = snippets[flow];
    const project = data.projects.find(item => item.id === 'moviematch');
    $('#case-sources').innerHTML = project.code.map(([name, path]) => link(path, name, '', true)).join('');
  }

  function setLanguage(next, persist = true) {
    language = next === 'en' ? 'en' : 'ru';
    document.documentElement.lang = language;
    all('[data-i18n]').forEach(element => { element.textContent = t(element.dataset.i18n); });
    all('[data-i18n-html]').forEach(element => { element.innerHTML = t(element.dataset.i18nHtml); });
    $('#theme-button')?.setAttribute('aria-label', t('theme'));
    $('#language-button').textContent = language === 'ru' ? 'EN' : 'RU';
    $('#language-button').setAttribute('aria-label', t('language'));
    all('[data-close]').forEach(button => button.setAttribute('aria-label', t('close')));
    if (home) {
      $('#terminal-input').placeholder = t('terminalPlaceholder');
      $('#terminal-input').setAttribute('aria-label', t('terminalInput'));
      $('#comparison-range')?.setAttribute('aria-label', t('compareLabel'));
      renderProjects(); renderStages();
      if (selectedProject && $('#project-dialog').open) renderProjectDetail(selectedProject);
      $('#terminal-output').replaceChildren();
      runCommand('projects', false);
      document.title = language === 'ru' ? 'Артём Бородин — Portfolio 2.0' : 'Artem Borodin — Portfolio 2.0';
    } else { renderFlow(); document.title = language === 'ru' ? 'Мой киновечер — разбор проекта' : 'My movie night — case study'; }
    if (persist) save('artem-portfolio-language', language);
  }

  $('#theme-button')?.addEventListener('click', toggleTheme);
  $('#language-button').addEventListener('click', () => setLanguage(language === 'ru' ? 'en' : 'ru'));
  const menu = $('#menu-button');
  menu?.addEventListener('click', () => {
    const open = menu.getAttribute('aria-expanded') !== 'true';
    menu.setAttribute('aria-expanded', String(open)); $('#main-nav').classList.toggle('is-open', open);
  });
  $('#main-nav')?.addEventListener('click', event => { if (event.target.closest('a')) { menu?.setAttribute('aria-expanded', 'false'); $('#main-nav').classList.remove('is-open'); } });
  document.addEventListener('keydown', event => { if (event.key === 'Escape') { menu?.setAttribute('aria-expanded', 'false'); $('#main-nav')?.classList.remove('is-open'); } });
  document.addEventListener('click', event => {
    const target = event.target.closest('button');
    if (!target) return;
    if (target.hasAttribute('data-filter')) { filter = target.dataset.filter; renderProjects(); }
    else if (target.hasAttribute('data-project')) openProject(target.dataset.project);
    else if (target.hasAttribute('data-demo')) openDemo(target.dataset.demo);
    else if (target.hasAttribute('data-stage')) { stage = Number(target.dataset.stage); renderStages(); }
    else if (target.hasAttribute('data-flow')) { flow = Number(target.dataset.flow); renderFlow(); }
    else if (target.hasAttribute('data-command')) runCommand(target.dataset.command);
    else if (target.hasAttribute('data-close')) target.closest('dialog').close();
  });
  all('dialog').forEach(dialog => dialog.addEventListener('click', event => {
    if (event.target !== dialog) return;
    const rect = dialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
  }));
  if (home) {
    $('#demo-dialog').addEventListener('close', () => $('#demo-frame').removeAttribute('src'));
    $('#terminal-form').addEventListener('submit', event => { event.preventDefault(); const input = $('#terminal-input'); runCommand(input.value); input.value = ''; });
    $('#terminal-input').addEventListener('keydown', event => {
      if (event.key === 'ArrowUp' || event.key === 'ArrowDown') {
        event.preventDefault(); historyPosition = Math.max(0, Math.min(history.length, historyPosition + (event.key === 'ArrowUp' ? -1 : 1)));
        event.target.value = history[historyPosition] || '';
      } else if (event.key === 'Tab' && event.target.value.trim()) {
        const matches = ['about','skills','projects','help','theme','lang','clear',...data.projects.map((_,index) => `open ${index+1}`)].filter(item => item.startsWith(event.target.value.toLowerCase()));
        if (matches.length === 1) { event.preventDefault(); event.target.value = matches[0]; }
      }
    });
    if (preview) { document.body.classList.add('preview-mode'); $('#before-after').remove(); }
    else {
      const frame = $('#comparison-frame');
      frame.src = 'index.html?preview=1';
      const resize = () => { frame.style.transform = `scale(${frame.parentElement.clientWidth / 1280})`; };
      if ('ResizeObserver' in window) new ResizeObserver(resize).observe(frame.parentElement);
      else window.addEventListener('resize', resize);
      resize();
      $('#comparison-range').addEventListener('input', event => $('.comparison-canvas').style.setProperty('--split', `${event.target.value}%`));
    }
  }
  window.addEventListener('storage', event => {
    if (event.key === 'artem-theme') updateTheme(event.newValue);
    if (event.key === 'artem-portfolio-language') setLanguage(event.newValue, false);
  });
  if (data.github) {
    const target = $('.links-actions');
    if (target) target.insertAdjacentHTML('beforeend', link(data.github, 'GitHub', 'text-link'));
  }
  updateTheme(document.documentElement.dataset.theme);
  setLanguage(language, false);
  observeCards();
})();
