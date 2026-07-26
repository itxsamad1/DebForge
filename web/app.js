/*
 * DebForge front end — no build step, no framework.
 */
(function () {
  'use strict';

  var token = readToken();
  var catalog = { apps: [], categories: [], presets: [] };
  var installedByKey = {};
  var selected = new Set();
  var activeCategory = 'all';
  var searchTerm = '';
  var options = { gitName: '', gitEmail: '', vscodeExtensions: [] };
  var job = null;

  var el = {
    search: document.getElementById('search'),
    refresh: document.getElementById('refresh-installed'),
    banners: document.getElementById('banner-area'),
    categoryNav: document.getElementById('category-nav'),
    presetList: document.getElementById('preset-list'),
    appGroups: document.getElementById('app-groups'),
    clearSelection: document.getElementById('clear-selection'),
    deselectAll: document.getElementById('deselect-all'),
    selectionBar: document.getElementById('selection-bar'),
    selectionCount: document.getElementById('selection-count'),
    selectionLabel: document.getElementById('selection-label'),
    selectionNames: document.getElementById('selection-names'),
    installBtn: document.getElementById('install-btn'),
    configureBtn: document.getElementById('configure-btn'),
    optionsModal: document.getElementById('options-modal'),
    optGitName: document.getElementById('opt-git-name'),
    optGitEmail: document.getElementById('opt-git-email'),
    optVscodeExt: document.getElementById('opt-vscode-ext'),
    optionsClose: document.getElementById('options-close'),
    progressPanel: document.getElementById('progress-panel'),
    progressTitle: document.getElementById('progress-title'),
    progressSub: document.getElementById('progress-sub'),
    progressFill: document.getElementById('progress-fill'),
    progressPercent: document.getElementById('progress-percent'),
    progressPhase: document.getElementById('progress-phase'),
    progressElapsed: document.getElementById('progress-elapsed'),
    progressEta: document.getElementById('progress-eta'),
    progressSteps: document.getElementById('progress-steps'),
    progressSummary: document.getElementById('progress-summary'),
    progressClose: document.getElementById('progress-close')
  };

  var PHASE_LABELS = {
    starting: 'Starting',
    resolving: 'Resolving',
    downloading: 'Downloading',
    verifying: 'Verifying',
    installing: 'Installing',
    done: 'Done'
  };

  var PHASE_SOFT_CAP = {
    starting: 12,
    resolving: 28,
    downloading: 68,
    verifying: 76,
    installing: 94
  };

  function readToken() {
    var fromUrl = new URLSearchParams(window.location.search).get('token');
    if (fromUrl) {
      try { sessionStorage.setItem('debforge-token', fromUrl); } catch (e) { /* private */ }
      return fromUrl;
    }
    try { return sessionStorage.getItem('debforge-token') || ''; } catch (e) { return ''; }
  }

  function api(path, init) {
    init = init || {};
    init.headers = Object.assign({ 'X-DebForge-Token': token }, init.headers || {});
    if (init.body) { init.headers['Content-Type'] = 'application/json'; }
    return fetch(path, init).then(function (response) {
      return response.json().catch(function () { return {}; }).then(function (data) {
        if (!response.ok) {
          var error = new Error(data.error || ('Request failed with status ' + response.status));
          error.detail = data.detail;
          throw error;
        }
        return data;
      });
    });
  }

  function escapeHtml(value) {
    return String(value == null ? '' : value)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function formatDuration(ms) {
    var total = Math.max(0, Math.round(ms / 1000));
    if (total < 60) { return total + 's'; }
    var minutes = Math.floor(total / 60);
    var seconds = total % 60;
    if (minutes < 60) { return minutes + 'm ' + seconds + 's'; }
    var hours = Math.floor(minutes / 60);
    minutes = minutes % 60;
    return hours + 'h ' + minutes + 'm';
  }

  function stepProgressValue(step) {
    if (step.state === 'done' || step.state === 'manual' || step.state === 'failed') { return 100; }
    if (step.state === 'running') {
      var percent = typeof step.percent === 'number' ? step.percent : parseInt(step.percent, 10);
      if (isNaN(percent)) { percent = 8; }
      if (job) {
        if (!job.softProgress) { job.softProgress = {}; }
        var key = step.key || String(step.index);
        var base = percent;
        var phase = step.phase || 'starting';
        var prev = job.softProgress[key];
        if (!prev || prev.base !== base || prev.phase !== phase) {
          job.softProgress[key] = { base: base, phase: phase, since: Date.now(), shown: base };
          prev = job.softProgress[key];
        }
        var cap = PHASE_SOFT_CAP[phase];
        if (typeof cap === 'number' && base < cap) {
          var elapsed = Date.now() - prev.since;
          var crawl = base + (cap - base) * (1 - Math.exp(-elapsed / 75000));
          percent = Math.max(prev.shown || base, Math.min(cap - 1, crawl));
          prev.shown = percent;
        } else {
          prev.shown = base;
          percent = base;
        }
      }
      return Math.max(0, Math.min(99, Math.round(percent)));
    }
    return 0;
  }

  function overallProgress(steps) {
    if (!steps || !steps.length) { return 0; }
    var sum = 0;
    steps.forEach(function (step) { sum += stepProgressValue(step); });
    return Math.round(sum / steps.length);
  }

  function updateProgressMeta(status) {
    var steps = status.steps || [];
    var overall = overallProgress(steps);
    var running = steps.filter(function (step) { return step.state === 'running'; })[0];
    var elapsedMs = job && job.startedAt ? (Date.now() - job.startedAt) : 0;

    if (el.progressPercent) { el.progressPercent.textContent = overall + '%'; }
    if (el.progressFill) { el.progressFill.style.width = overall + '%'; }
    if (el.progressElapsed) { el.progressElapsed.textContent = formatDuration(elapsedMs); }

    if (el.progressPhase) {
      if (running) {
        var phase = PHASE_LABELS[running.phase] || 'Working';
        var stepPct = stepProgressValue(running);
        el.progressPhase.textContent = phase + ' · ' + running.name + ' · ' + stepPct + '%';
      } else if (status.state === 'finished' || status.state === 'failed') {
        el.progressPhase.textContent = status.state === 'failed' ? 'Finished with errors' : 'Complete';
      } else {
        el.progressPhase.textContent = 'Preparing';
      }
    }

    if (el.progressEta) {
      if (overall >= 5 && overall < 100 && elapsedMs > 2000) {
        var remaining = elapsedMs * (100 - overall) / overall;
        el.progressEta.textContent = '~' + formatDuration(remaining);
      } else if (overall >= 100) {
        el.progressEta.textContent = 'done';
      } else {
        el.progressEta.textContent = '—';
      }
    }
  }

  function showBanner(message, tone) {
    var div = document.createElement('div');
    div.className = 'banner banner-' + (tone || 'warn');
    div.innerHTML = message;
    el.banners.appendChild(div);
    return div;
  }

  function loadCatalog() {
    return api('/api/catalog').then(function (data) {
      catalog = data;
      if (data.warning) {
        showBanner(escapeHtml(data.warning), data.supported ? 'warn' : 'err');
      }
      if (data.elevated) {
        showBanner('Running as root — installs will not ask for sudo.', 'ok');
      } else if (data.supported) {
        showBanner('One sudo prompt per Install batch. Approve it in the DebForge terminal.', 'ok');
      }
      if (data.distro && data.distro.pretty) {
        showBanner('Detected: <strong>' + escapeHtml(data.distro.pretty) + '</strong>', 'ok');
      }
      renderCategories();
      renderPresets();
      renderApps();
    });
  }

  function loadInstalled(force) {
    return api('/api/installed' + (force ? '?refresh=1' : '')).then(function (data) {
      installedByKey = data.apps || {};
      renderApps();
    }).catch(function () { /* best-effort */ });
  }

  function appsInCategory(categoryId) {
    return catalog.apps.filter(function (app) { return app.category === categoryId; });
  }

  function renderCategories() {
    var html = '<button type="button" data-cat="all" class="' + (activeCategory === 'all' ? 'active' : '') + '">' +
      'All apps <span class="count">' + catalog.apps.length + '</span></button>';

    catalog.categories.forEach(function (category) {
      var count = appsInCategory(category.id).length;
      if (!count) { return; }
      html += '<button type="button" data-cat="' + escapeHtml(category.id) + '" class="' +
        (activeCategory === category.id ? 'active' : '') + '">' +
        escapeHtml(category.name) + ' <span class="count">' + count + '</span></button>';
    });

    el.categoryNav.innerHTML = html;
  }

  function renderPresets() {
    el.presetList.innerHTML = catalog.presets.map(function (preset) {
      return '<button type="button" class="preset-chip" data-preset="' + escapeHtml(preset.key) + '">' +
        escapeHtml(preset.name) +
        '<span class="chip-count">' + preset.apps.length + '</span></button>';
    }).join('');
  }

  function matchesSearch(app) {
    if (!searchTerm) { return true; }
    var haystack = (app.name + ' ' + (app.description || '') + ' ' + (app.id || '') + ' ' +
      (app.kind || '') + ' ' + app.key).toLowerCase();
    return searchTerm.split(/\s+/).every(function (word) { return haystack.indexOf(word) !== -1; });
  }

  function renderApps() {
    var visible = catalog.apps.filter(function (app) {
      if (activeCategory !== 'all' && app.category !== activeCategory) { return false; }
      return matchesSearch(app);
    });

    if (!visible.length) {
      el.appGroups.innerHTML = '<div class="empty-state">No apps match &quot;' + escapeHtml(searchTerm) + '&quot;.</div>';
      return;
    }

    var groups = [];
    if (searchTerm) {
      groups.push({ id: 'results', name: 'Results', apps: visible });
    } else {
      catalog.categories.forEach(function (category) {
        var apps = visible.filter(function (app) { return app.category === category.id; });
        if (apps.length) { groups.push({ id: category.id, name: category.name, apps: apps }); }
      });
    }

    el.appGroups.innerHTML = groups.map(function (group) {
      return '<section class="app-group" id="group-' + escapeHtml(group.id) + '">' +
        '<div class="group-head"><h2>' + escapeHtml(group.name) + '</h2>' +
        '<span class="group-count">' + group.apps.length + '</span></div>' +
        '<div class="app-grid">' + group.apps.map(renderCard).join('') + '</div></section>';
    }).join('');
  }

  function renderCard(app) {
    var state = installedByKey[app.key];
    var isInstalled = state && state.installed;
    var classes = ['app-card'];
    if (selected.has(app.key)) { classes.push('selected'); }
    if (isInstalled) { classes.push('installed'); }

    var tag = '';
    if (app.kind === 'manual') { tag = '<span class="app-tag">Manual</span>'; }
    else if (app.kind === 'script') { tag = '<span class="app-tag">Script</span>'; }
    else if (app.kind === 'flatpak') { tag = '<span class="app-tag">Flatpak</span>'; }

    var note = app.notes ? '<div class="app-note">' + escapeHtml(app.notes) + '</div>' : '';

    return '<div class="' + classes.join(' ') + '" role="checkbox" tabindex="0" aria-checked="' +
      (selected.has(app.key) ? 'true' : 'false') + '" data-key="' + escapeHtml(app.key) + '">' +
      '<div class="checkbox" aria-hidden="true"></div>' +
      '<div class="app-body">' +
      '<div class="app-name">' + escapeHtml(app.name) + '</div>' +
      '<div class="app-desc">' + escapeHtml(app.description || '') + '</div>' +
      note + tag +
      '</div></div>';
  }

  function renderSelection() {
    var count = selected.size;
    el.selectionBar.hidden = count === 0;
    el.selectionCount.textContent = count;
    el.selectionLabel.textContent = count === 1 ? 'app selected' : 'apps selected';

    var names = catalog.apps
      .filter(function (app) { return selected.has(app.key); })
      .map(function (app) { return app.name; });
    el.selectionNames.textContent = names.length ? names.join(', ') : '';
  }

  function toggleApp(key) {
    if (selected.has(key)) { selected.delete(key); } else { selected.add(key); }
    var card = el.appGroups.querySelector('[data-key="' + CSS.escape(key) + '"]');
    if (card) {
      card.classList.toggle('selected', selected.has(key));
      card.setAttribute('aria-checked', selected.has(key) ? 'true' : 'false');
    }
    renderSelection();
  }

  function readOptionsFromForm() {
    options.gitName = (el.optGitName.value || '').trim();
    options.gitEmail = (el.optGitEmail.value || '').trim();
    options.vscodeExtensions = (el.optVscodeExt.value || '')
      .split(/\r?\n/)
      .map(function (line) { return line.trim(); })
      .filter(Boolean);
  }

  function startInstall() {
    var keys = Array.from(selected);
    if (!keys.length) { return; }

    readOptionsFromForm();
    el.installBtn.disabled = true;
    el.progressSub.textContent = catalog.elevated
      ? 'Starting installer…'
      : 'Approve sudo in the DebForge terminal if prompted.';
    el.progressTitle.textContent = 'Installing';
    el.progressClose.hidden = true;
    el.progressSummary.hidden = true;
    el.progressSummary.innerHTML = '';
    el.progressSteps.innerHTML = '';
    el.progressPanel.hidden = false;

    api('/api/install', {
      method: 'POST',
      body: JSON.stringify({ apps: keys, options: options })
    }).then(function (data) {
      job = {
        id: data.jobId,
        steps: (data.steps || []).map(function (s, i) {
          return {
            index: i,
            key: s.key,
            name: s.name,
            kind: s.kind,
            state: 'pending',
            percent: 0,
            phase: 'starting',
            message: '',
            log: '',
            logOffset: 0,
            expanded: false
          };
        }),
        startedAt: Date.now(),
        softProgress: {},
        timer: null
      };
      renderJobSteps();
      pollJob();
    }).catch(function (err) {
      el.progressSub.textContent = err.message || 'Install failed to start';
      el.progressClose.hidden = false;
      el.installBtn.disabled = false;
    });
  }

  function renderJobSteps() {
    if (!job) { return; }
    el.progressSteps.innerHTML = job.steps.map(function (step, i) {
      var pct = stepProgressValue(step);
      var logHtml = step.expanded
        ? '<pre class="step-log">' + escapeHtml(step.log || '') + '</pre>'
        : '';
      var manual = '';
      if (step.state === 'manual') {
        manual = '<div class="manual-actions"><button type="button" class="ghost-btn" data-open="' +
          escapeHtml(step.key) + '">Open download page</button></div>';
      }
      return '<li class="step" data-state="' + escapeHtml(step.state || 'pending') + '" data-i="' + i + '">' +
        '<div class="step-head" data-toggle="' + i + '">' +
        '<div class="step-icon"></div>' +
        '<div class="step-main">' +
        '<div class="step-title-row"><span class="step-name">' + escapeHtml(step.name) +
        '</span><span class="step-pct">' + pct + '%</span></div>' +
        '<div class="step-track"><div class="step-track-fill" style="width:' + pct + '%"></div></div>' +
        '<div class="step-phase">' + escapeHtml(PHASE_LABELS[step.phase] || step.phase || '') + '</div>' +
        '</div>' +
        '<div class="step-msg">' + escapeHtml(step.message || '') + '</div>' +
        '</div>' + logHtml + manual + '</li>';
    }).join('');
  }

  function pollJob() {
    if (!job) { return; }
    var since = job.steps.map(function (s) { return s.logOffset || 0; }).join(',');
    api('/api/job/' + encodeURIComponent(job.id) + '?since=' + encodeURIComponent(since))
      .then(function (status) {
        (status.steps || []).forEach(function (remote, i) {
          if (!job.steps[i]) { return; }
          var local = job.steps[i];
          local.state = remote.state;
          local.percent = remote.percent;
          local.phase = remote.phase;
          local.message = remote.message || '';
          if (remote.log) { local.log = (local.log || '') + remote.log; }
          local.logOffset = remote.logOffset || local.logOffset;
        });
        updateProgressMeta(status);
        renderJobSteps();

        if (status.state === 'finished' || status.state === 'failed') {
          el.progressClose.hidden = false;
          el.installBtn.disabled = false;
          el.progressTitle.textContent = status.state === 'failed' ? 'Finished with errors' : 'Done';
          if (status.summary) {
            var s = status.summary;
            el.progressSummary.hidden = false;
            el.progressSummary.innerHTML = '<h3>Summary</h3><ul>' +
              '<li class="tone-ok">' + (s.ok || 0) + ' succeeded</li>' +
              '<li class="tone-err">' + (s.failed || 0) + ' failed</li>' +
              '<li class="tone-warn">' + (s.manual || 0) + ' manual</li>' +
              (s.hint ? '<li>' + escapeHtml(s.hint) + '</li>' : '') +
              '</ul>';
          }
          loadInstalled(true);
          return;
        }
        job.timer = setTimeout(pollJob, 700);
      })
      .catch(function () {
        job.timer = setTimeout(pollJob, 1500);
      });
  }

  // ---- events ----

  el.categoryNav.addEventListener('click', function (e) {
    var btn = e.target.closest('button[data-cat]');
    if (!btn) { return; }
    activeCategory = btn.getAttribute('data-cat');
    renderCategories();
    renderApps();
  });

  el.presetList.addEventListener('click', function (e) {
    var btn = e.target.closest('button[data-preset]');
    if (!btn) { return; }
    var key = btn.getAttribute('data-preset');
    var preset = catalog.presets.filter(function (p) { return p.key === key; })[0];
    if (!preset) { return; }
    preset.apps.forEach(function (appKey) { selected.add(appKey); });
    renderApps();
    renderSelection();
  });

  el.appGroups.addEventListener('click', function (e) {
    var card = e.target.closest('.app-card');
    if (!card) { return; }
    toggleApp(card.getAttribute('data-key'));
  });

  el.appGroups.addEventListener('keydown', function (e) {
    if (e.key !== ' ' && e.key !== 'Enter') { return; }
    var card = e.target.closest('.app-card');
    if (!card) { return; }
    e.preventDefault();
    toggleApp(card.getAttribute('data-key'));
  });

  el.search.addEventListener('input', function () {
    searchTerm = (el.search.value || '').trim().toLowerCase();
    renderApps();
  });

  document.addEventListener('keydown', function (e) {
    if (e.key === '/' && document.activeElement !== el.search) {
      e.preventDefault();
      el.search.focus();
    }
  });

  el.refresh.addEventListener('click', function () { loadInstalled(true); });
  el.clearSelection.addEventListener('click', function () {
    selected.clear();
    renderApps();
    renderSelection();
  });
  el.deselectAll.addEventListener('click', function () {
    selected.clear();
    renderApps();
    renderSelection();
  });
  el.configureBtn.addEventListener('click', function () { el.optionsModal.hidden = false; });
  el.optionsClose.addEventListener('click', function () {
    readOptionsFromForm();
    el.optionsModal.hidden = true;
  });
  el.installBtn.addEventListener('click', startInstall);
  el.progressClose.addEventListener('click', function () {
    el.progressPanel.hidden = true;
    if (job && job.timer) { clearTimeout(job.timer); }
  });

  el.progressSteps.addEventListener('click', function (e) {
    var openBtn = e.target.closest('[data-open]');
    if (openBtn) {
      api('/api/open', { method: 'POST', body: JSON.stringify({ app: openBtn.getAttribute('data-open') }) });
      return;
    }
    var toggle = e.target.closest('[data-toggle]');
    if (!toggle || !job) { return; }
    var i = parseInt(toggle.getAttribute('data-toggle'), 10);
    if (job.steps[i]) {
      job.steps[i].expanded = !job.steps[i].expanded;
      renderJobSteps();
    }
  });

  if (!token) {
    showBanner('Missing session token. Launch DebForge with <code>./DebForge.sh</code>.', 'err');
    el.installBtn.disabled = true;
    el.appGroups.innerHTML = '<div class="empty-state">Missing session token.</div>';
  } else {
    loadCatalog().then(function () { return loadInstalled(false); }).catch(function (err) {
      showBanner(escapeHtml(err.message || 'Failed to load catalog'), 'err');
      el.appGroups.innerHTML = '<div class="empty-state">Could not load catalog. Check the DebForge terminal, then refresh.</div>';
    });
  }
})();
