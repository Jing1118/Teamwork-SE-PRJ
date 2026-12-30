const S = JSON.parse(document.getElementById('app-spec').textContent);
window.__featureCache = window.__featureCache || {};
window.__listReqSeq = window.__listReqSeq || {};
window.__overviewReqSeq = window.__overviewReqSeq || 0;

function _goHash(target) {
  const h = target || '#overview';
  if (location.hash === h) navigateTo(h);
  else location.hash = h;
}

function _refreshAfterMutation(feature) {
  if (document.getElementById('overview-stats-board')) {
    renderOverview();
  } else if (feature) {
    loadDataList(feature);
  }
  refreshUnreadBadge();
}

function _designProfile() {
  const dp = (S && S.design_profile && typeof S.design_profile === 'object') ? S.design_profile : {};
  const joined = [
    (S && S.project && S.project.name) || '',
    ...((S && S.features) || []).map(f => (f.key || '') + ' ' + (f.label || ''))
  ].join(' ').toLowerCase();
  let archetype = dp.archetype || '';
  if (!archetype) {
    if (/报修|工单|巡检|维修|任务|缺陷|ticket|repair|kanban/.test(joined)) archetype = 'kanban_ticket';
    else if (/会议室|预约|排班|日程|挂号|booking|schedule/.test(joined)) archetype = 'calendar_booking';
    else if (/社团|活动|报名|图书|借阅|馆藏|商城|商品|电商|点餐|课程|社区|论坛|book|activity|shop/.test(joined)) archetype = 'card_feed';
    else archetype = 'saas_admin';
  }
  const layoutMode = dp.layout_mode || (archetype === 'card_feed' ? 'top_bar' : 'pro_sidebar');
  return {
    archetype,
    layoutMode,
    benchmark: dp.benchmark || '',
    heroTagline: dp.hero_tagline || '',
  };
}

function applyProductLayout() {
  const prof = _designProfile();
  if (document.body) {
    document.body.dataset.archetype = prof.archetype;
    document.body.dataset.layout = prof.layoutMode;
  }
}

function _findSpecActionPath(pattern) {
  for (const f of (S.features || [])) {
    for (const a of (f.actions || [])) {
      const p = String(a.path || '');
      if (pattern.test(p)) return p;
    }
  }
  return '';
}

function escapeHtml(val) {
  return String(val === undefined || val === null ? '' : val)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function _statusTone(val) {
  const s = String(val || '');
  if (/取消|驳回|失败|报废|紧急|故障|停用|关闭/.test(s)) return 'cancel';
  if (/待|中|处理|维修|审核|借出|使用/.test(s)) return 'warn';
  if (/可|正常|通过|完成|已读|已签|报名中|开放|在馆|已归还|已报名/.test(s)) return 'ok';
  return '';
}

function showToast(msg, type) {
  const toast = document.getElementById('toast');
  if (!toast) return;
  toast.textContent = msg || '';
  toast.className = type || 'success';
  clearTimeout(window.__toastTimer);
  window.__toastTimer = setTimeout(() => {
    toast.textContent = '';
    toast.className = '';
  }, 3000);
}

function updateAuthState(username) {
  const userStatus = document.getElementById('user-status');
  const logoutBtn = document.getElementById('logout-btn');
  if (username) {
    userStatus.textContent = '已登录：' + username;
    logoutBtn.hidden = false;
    logoutBtn.style.display = 'block';
    sessionStorage.setItem('currentUser', username);
  } else {
    userStatus.textContent = '未登录';
    logoutBtn.hidden = true;
    logoutBtn.style.display = 'none';
    sessionStorage.removeItem('currentUser');
  }
}

function _syncAuthFromAction(action, data, payload) {
  if (!data || data.ok === false) return;
  const sig = String((action && action.path) || '') + ' ' + String((action && action.label) || '') + ' ' + String((action && action.key) || '');
  if (/logout|signout|退出|登出/i.test(sig) || data.logged_in === false) {
    updateAuthState('');
    return;
  }
  const isLogin = data.logged_in === true || (/login|signin|登录/i.test(sig) && !/register|注册/i.test(sig));
  if (isLogin) {
    const p = payload || {};
    const firstAcctKey = Object.keys(p).find(k => !/password|pwd|role|status|department|captcha/i.test(k) && p[k]);
    const uname = data.username || data.student_id || data.employee_id || data.account || data.user_id
      || (data.user && (data.user.username || data.user.student_id || data.user.employee_id || data.user.account))
      || p.username || p.student_id || p.employee_id || p.account || p.user_id || (firstAcctKey ? p[firstAcctKey] : '') || '';
    if (uname) updateAuthState(String(uname));
  }
}

function refreshUnreadBadge() {
  const unreadPath = _findSpecActionPath(/unread/i);
  if (!unreadPath) return;
  fetch(unreadPath)
    .then(r => r.ok ? r.json() : null)
    .then(d => {
      if (!d || !d.ok) return;
      const el = document.getElementById('nav-unread-pill');
      if (el) {
        const n = Number(d.unread || 0);
        el.textContent = String(n);
        el.style.display = n > 0 ? 'inline-block' : 'none';
      }
      const banner = document.getElementById('unread-banner-count');
      if (banner) banner.textContent = String(d.unread || 0);
    })
    .catch(() => {});
}

function renderNav() {
  const sidebar = document.getElementById('sidebar');
  const prof = _designProfile();
  if (sidebar && !sidebar.querySelector('.brand-box')) {
    const brand = document.createElement('div');
    brand.className = 'brand-box';
    brand.innerHTML = `<div class="brand-title">${escapeHtml((S.project && S.project.name) || '业务工作台')}</div>`;
    sidebar.insertBefore(brand, sidebar.firstChild);
  }
  const nav = document.getElementById('nav');
  nav.innerHTML = `
    <li><a href="#overview" class="nav-link">首页概览</a></li>
    ${(S.features || []).map(feature => {
      return `<li><a href="#${feature.key}" class="nav-link"><span>${escapeHtml(feature.label)}</span></a></li>`;
    }).join('')}
    <li><a href="#visualizations" class="nav-link">数据统计</a></li>
  `;
  document.querySelectorAll('.nav-link').forEach(link => {
    link.addEventListener('click', (e) => {
      e.preventDefault();
      const target = link.getAttribute('href');
      _goHash(target);
    });
  });
  refreshUnreadBadge();
}

function renderOverview() {
  const main = document.getElementById('main');
  const prof = _designProfile();
  main.innerHTML = '';

  const hero = document.createElement('div');
  hero.className = 'hero';
  const left = document.createElement('div');
  left.innerHTML = `<div class="hero-title">${escapeHtml((S.project && S.project.name) || '业务工作台')}</div>`
    + `<p class="hero-sub">${escapeHtml((S.project && S.project.goal) || prof.heroTagline || '一站式业务管理与协作平台')}</p>`;
  hero.appendChild(left);


  const ovSeq = ++window.__overviewReqSeq;
  const kpiCards = document.createElement('div');
  kpiCards.className = 'kpi-cards';
  const board = document.createElement('div');
  board.id = 'overview-stats-board';
  main.appendChild(hero);
  main.appendChild(kpiCards);
  main.appendChild(board);

  const renderKpiNodes = (pairs) => {
    kpiCards.innerHTML = '';
    pairs.forEach(({ feature, items }) => {
      const kpiCard = document.createElement('div');
      kpiCard.className = 'kpi-card';
      kpiCard.addEventListener('click', () => _goHash('#' + feature.key));
      const kpiName = document.createElement('div');
      kpiName.className = 'kpi-name';
      kpiName.textContent = feature.label;
      const kpiValue = document.createElement('div');
      kpiValue.className = 'kpi-value';
      kpiValue.textContent = String(items.length);
      kpiCard.appendChild(kpiName);
      kpiCard.appendChild(kpiValue);
      kpiCards.appendChild(kpiCard);
    });
  };
  // 立即用缓存同步渲染 KPI 骨架（零白屏/零抖动），再异步刷新实时数字
  renderKpiNodes((S.features || []).map(f => ({ feature: f, items: window.__featureCache[f.key] || [] })));

  Promise.all((S.features || []).map(f =>
    fetch(`/api/data/${f.key}`).then(r => r.json()).then(d => ({ feature: f, items: d.items || [] })).catch(() => ({ feature: f, items: [] }))
  )).then(data => {
    if (ovSeq !== window.__overviewReqSeq) return;
    const curBoard = document.getElementById('overview-stats-board');
    if (!curBoard) return;
    data.forEach(({ feature, items }) => { window.__featureCache[feature.key] = items.slice(); });
    renderKpiNodes(data);

    const board = curBoard;
    board.innerHTML = '';
    const dashPath = _findSpecActionPath(/activity_statistics\/dashboard|statistics\/dashboard|registration_statistics\/get/i);
    if (dashPath) {
      renderLiveStatsBoard(board, '全部');
    } else {
      const primaryBucket = data.find(d => !/login|user|auth|登录|注册/i.test(d.feature.key + ' ' + d.feature.label)) || data[0];
      if (primaryBucket) {
        const head = document.createElement('div');
        head.className = 'section-label';
        head.innerHTML = `<span>最新「${escapeHtml(primaryBucket.feature.label)}」动态</span>`;
        const goBtn = document.createElement('button');
        goBtn.className = 'btn-sm';
        goBtn.textContent = '进入全部 →';
        goBtn.addEventListener('click', () => _goHash('#' + primaryBucket.feature.key));
        head.appendChild(goBtn);
        board.appendChild(head);
        const preview = document.createElement('div');
        board.appendChild(preview);
        renderArchetypePrimaryView(preview, primaryBucket.feature, primaryBucket.items.slice(0, 6));
      }
    }
  });
  refreshUnreadBadge();
}

function renderLiveStatsBoard(container, statusFilter) {
  if (!container) return;
  const dashPath = _findSpecActionPath(/activity_statistics\/dashboard|statistics\/dashboard|registration_statistics\/get/i);
  if (!dashPath) return;
  let reqPath = dashPath.replace(/<[^>]+>/g, 'all');
  const qs = statusFilter && statusFilter !== '全部' ? '?status=' + encodeURIComponent(statusFilter) : '';
  fetch(reqPath + qs)
    .then(r => r.ok ? r.json() : null)
    .then(d => {
      if (!d || !d.ok) return;
      const items = d.items || [];
      const statuses = ['全部', '报名中', '进行中', '已取消', '已结束'];
      const maxVal = Math.max(1, ...items.map(x => Math.max(Number(x.registration_count || 0), Number(x.checkin_count || 0), 1)));
      const chartW = Math.max(460, items.length * 130 + 80);
      const svgBars = items.length ? items.map((x, idx) => {
        const gx = 52 + idx * 130;
        const regH = Math.round((Number(x.registration_count || 0) / maxVal) * 140);
        const chkH = Math.round((Number(x.checkin_count || 0) / maxVal) * 140);
        const title = escapeHtml(String(x.title || '').slice(0, 8));
        return `
          <rect x="${gx}" y="${170 - regH}" width="32" height="${regH}" rx="4" fill="#2563eb" />
          <text x="${gx + 16}" y="${164 - regH}" text-anchor="middle" font-size="11" fill="#1e3a8a">${x.registration_count}</text>
          <rect x="${gx + 38}" y="${170 - chkH}" width="32" height="${chkH}" rx="4" fill="#10b981" />
          <text x="${gx + 54}" y="${164 - chkH}" text-anchor="middle" font-size="11" fill="#065f46">${x.checkin_count}</text>
          <text x="${gx + 35}" y="192" text-anchor="middle" font-size="11" fill="#334155">${title}</text>
          <text x="${gx + 35}" y="208" text-anchor="middle" font-size="10" fill="#64748b">满员率 ${x.full_rate}%</text>
        `;
      }).join('') : '<text x="200" y="110" text-anchor="middle" font-size="13" fill="#64748b">当前筛选条件下暂无统计</text>';

      container.className = 'stats-board-panel';
      container.innerHTML = `
        <div class="page-head">
          <div>
            <h2 style="margin:0;font-size:16px">实时统计看板</h2>
            <div class="page-desc">活动总数 ${d.summary ? d.summary.total_activities : items.length} · 总报名 ${d.summary ? d.summary.total_registrations : 0} · 总签到 ${d.summary ? d.summary.total_checkins : 0} · 平均满员率 ${d.summary ? d.summary.avg_full_rate : 0}%</div>
          </div>
          <div class="filter-bar">
            ${statuses.map(st => `<button type="button" class="filter-btn ${st === (statusFilter || '全部') ? 'active' : ''}" data-st="${st}">${st}</button>`).join('')}
          </div>
        </div>
        <div class="table-wrap" style="margin-bottom:14px">
          <table class="table">
            <thead><tr><th>ID</th><th>标题</th><th>状态</th><th>容量</th><th>报名人数</th><th>签到人数</th><th>满员率</th></tr></thead>
            <tbody>
              ${items.length ? items.map(x => `
                <tr>
                  <td>${x.activity_id}</td>
                  <td><strong>${escapeHtml(x.title)}</strong></td>
                  <td><span class="badge ${x.status === '报名中' ? 'badge-ok' : (x.status === '已取消' ? 'badge-cancel' : 'badge-warn')}">${escapeHtml(x.status)}</span></td>
                  <td>${x.capacity}</td>
                  <td>${x.registration_count}</td>
                  <td>${x.checkin_count}</td>
                  <td><strong>${x.full_rate}%</strong></td>
                </tr>`).join('') : '<tr><td colspan="7" style="text-align:center;color:#64748b">暂无匹配记录</td></tr>'}
            </tbody>
          </table>
        </div>
        <svg viewBox="0 0 ${chartW} 225" style="width:100%;height:auto">
          <line x1="40" y1="170" x2="${chartW - 20}" y2="170" stroke="#cbd5e1" stroke-width="1"/>
          <rect x="44" y="8" width="12" height="12" rx="2" fill="#2563eb"/><text x="62" y="18" font-size="11" fill="#334155">报名人数</text>
          <rect x="128" y="8" width="12" height="12" rx="2" fill="#10b981"/><text x="146" y="18" font-size="11" fill="#334155">签到人数</text>
          ${svgBars}
        </svg>
      `;
      container.querySelectorAll('.filter-btn').forEach(btn => {
        btn.addEventListener('click', () => renderLiveStatsBoard(container, btn.dataset.st));
      });
    })
    .catch(() => {});
}

function _isRowAction(action) {
  if (!action) return false;
  const m = String(action.method || 'GET').toUpperCase();
  const p = String(action.path || '').toLowerCase();
  const l = String(action.label || '');
  if (m === 'PUT' || m === 'DELETE') return true;
  if (m === 'GET') {
    if (/\/activities$|\/list$|浏览|按状态筛选|按状态查询/i.test(p + ' ' + l)) return false;
    return true;
  }
  if (/<[^>]+>/.test(p)) return true;
  if (/login|register|登录|注册/i.test(p + ' ' + l)) return false;
  if (/取消|驳回|关闭|归还|通过|批准|完工|验收|完成|已读|标记|售出|签约|成交|整改|签到|\/return|\/read|\/cancel|\/finish|\/complete|\/approve|\/close|\/mark_sold|\/win|\/rectify|\/checkin/i.test(p + ' ' + l)) return true;
  return false;
}

function _buildItemCardActions(feature, item) {
  const foot = document.createElement('div');
  foot.className = 'domain-card-foot';
  (feature.actions || []).filter(_isRowAction).slice(0, 2).forEach(action => {
    const btn = document.createElement('button');
    btn.className = 'btn-sm btn-primary';
    btn.textContent = action.label || '执行';
    btn.addEventListener('click', () => runAction(feature, action, item));
    foot.appendChild(btn);
  });
  const editBtn = document.createElement('button');
  editBtn.className = 'btn-sm';
  editBtn.textContent = '编辑';
  editBtn.addEventListener('click', () => showForm(feature, item));
  const delBtn = document.createElement('button');
  delBtn.className = 'btn-sm btn-danger';
  delBtn.textContent = '删除';
  delBtn.addEventListener('click', () => deleteItem(feature, item.id));
  foot.appendChild(editBtn);
  foot.appendChild(delBtn);
  return foot;
}

function _pickStatusField(fields) {
  const list = fields || [];
  return list.find(f => /status|state|状态|结论/i.test(String(f.name || '') + ' ' + String(f.label || '')))
    || list.find(f => f.type === 'select' && Array.isArray(f.options) && f.options.length)
    || null;
}

function renderArchetypePrimaryView(container, feature, items) {
  if (!container) return;
  const prof = _designProfile();
  const fields = (feature.fields || []).filter(f => f.type !== 'password');
  const statusField = _pickStatusField(fields);
  const titleField = fields.find(f => f !== statusField) || fields[0];
  container.innerHTML = '';

  if (prof.archetype === 'saas_admin') {
    return;
  }
  if (!items || !items.length) {
    return;
  }

  if (prof.archetype === 'kanban_ticket' && statusField && Array.isArray(statusField.options) && statusField.options.length) {
    const board = document.createElement('div');
    board.className = 'kanban-board';
    const laneNames = [...statusField.options];
    items.forEach(it => {
      const sv = String(it[statusField.name] || laneNames[0]);
      if (!laneNames.includes(sv)) laneNames.push(sv);
    });
    laneNames.forEach(laneName => {
      const lane = document.createElement('div');
      lane.className = 'kanban-lane';
      const laneItems = items.filter(it => String(it[statusField.name] || laneNames[0]) === laneName);
      const head = document.createElement('div');
      head.className = 'kanban-lane-head';
      head.innerHTML = `<span>${escapeHtml(laneName)}</span><span class="kanban-count">${laneItems.length}</span>`;
      lane.appendChild(head);
      laneItems.forEach(it => {
        const card = document.createElement('div');
        card.className = 'kanban-card';
        const t = titleField ? (it[titleField.name] || ('#' + it.id)) : ('#' + it.id);
        const top = document.createElement('div');
        top.className = 'domain-card-top';
        top.innerHTML = `<div class="domain-card-title">${escapeHtml(t)}</div><span class="badge badge-${_statusTone(laneName) || 'ok'}">#${it.id}</span>`;
        card.appendChild(top);
        const meta = document.createElement('div');
        meta.className = 'domain-card-meta';
        fields.filter(f => f !== titleField && f !== statusField).slice(0, 4).forEach(f => {
          const kv = document.createElement('div');
          kv.className = 'meta-kv';
          kv.innerHTML = `<span class="meta-k">${escapeHtml(f.label || f.name)}</span><span class="meta-v">${escapeHtml(it[f.name] ?? '-')}</span>`;
          meta.appendChild(kv);
        });
        card.appendChild(meta);
        card.appendChild(_buildItemCardActions(feature, it));
        lane.appendChild(card);
      });
      board.appendChild(lane);
    });
    container.appendChild(board);
    return;
  }

  const grid = document.createElement('div');
  grid.className = prof.archetype === 'calendar_booking' ? 'booking-grid' : 'domain-card-grid';
  items.forEach(it => {
    const card = document.createElement('div');
    card.className = prof.archetype === 'calendar_booking' ? 'booking-card' : 'domain-card';
    let t = titleField ? (it[titleField.name] ?? ('记录 #' + it.id)) : ('记录 #' + it.id);
    if (titleField && /_id$/i.test(String(titleField.name || '')) && t !== '' && !String(t).includes('#')) {
      t = (titleField.label || titleField.name) + ' #' + t;
    }
    const stVal = statusField ? String(it[statusField.name] || '') : '';
    const tone = _statusTone(stVal);
    const top = document.createElement('div');
    top.className = 'domain-card-top';
    const dot = prof.archetype === 'calendar_booking' ? `<span class="status-dot ${tone}"></span>` : '';
    const badgeHtml = stVal ? `<span class="badge ${tone ? 'badge-' + tone : ''}">${escapeHtml(stVal)}</span>` : '';
    top.innerHTML = `<div class="domain-card-title">${dot}${escapeHtml(t)}</div>${badgeHtml}`;
    card.appendChild(top);

    const meta = document.createElement('div');
    meta.className = 'domain-card-meta';
    fields.filter(f => f !== titleField && f !== statusField).slice(0, 4).forEach(f => {
      const kv = document.createElement('div');
      kv.className = 'meta-kv';
      kv.innerHTML = `<span class="meta-k">${escapeHtml(f.label || f.name)}</span><span class="meta-v">${escapeHtml(it[f.name] ?? '-')}</span>`;
      meta.appendChild(kv);
    });
    card.appendChild(meta);
    card.appendChild(_buildItemCardActions(feature, it));
    grid.appendChild(card);
  });
  container.appendChild(grid);
}

function loadDataList(feature, query) {
  let url = `/api/data/${feature.key}`;
  const reqId = (window.__listReqSeq[feature.key] || 0) + 1;
  window.__listReqSeq[feature.key] = reqId;
  fetch(url)
    .then(response => response.json())
    .then(data => {
      if (reqId !== window.__listReqSeq[feature.key]) return;
      if (data.ok) {
        let items = data.items || [];
        window.__featureCache[feature.key] = items.slice();
        const kw = query && query.query ? String(query.query).trim().toLowerCase() : '';
        const stFilter = query && query.status ? String(query.status) : '';
        if (kw) {
          items = items.filter(it => JSON.stringify(it).toLowerCase().includes(kw));
        }
        if (stFilter && stFilter !== '全部') {
          const sf = _pickStatusField(feature.fields || []);
          if (sf) items = items.filter(it => String(it[sf.name] || '') === stFilter);
        }
        renderArchetypePrimaryView(document.getElementById('primary-view'), feature, items);
        renderDataList(feature, items);
      } else {
        showToast(data.error, 'error');
      }
    })
    .catch(() => showToast('加载数据失败', 'error'));
}

const _EXTRA_COL_LABELS = {
  title: '标题', description: '简介', status: '状态', student_id: '学号', activity_id: '活动ID',
  registration_id: '报名ID', registered_at: '报名时间', checkin_time: '签到时间',
  checkin_status: '签到状态', read: '已读', is_read: '已读', capacity: '容量',
  registration_count: '报名人数', registered_count: '已报名人数', remaining: '剩余名额',
  checkin_count: '签到人数', full_rate: '满员率(%)', checkin_rate: '签到率(%)',
  location: '地点', start_time: '开始时间', recipient: '接收人', type: '类型', message: '内容'
};

function renderDataList(feature, items) {
  const dataList = document.getElementById('data-list');
  if (!dataList) return;
  const baseFields = (feature.fields || []).slice();
  const known = new Set(baseFields.map(f => f.name));
  const extraNames = [];
  (items || []).forEach(it => {
    if (!it || typeof it !== 'object') return;
    Object.keys(it).forEach(k => {
      if (known.has(k) || k === 'id' || k === 'created_at' || k === 'updated_at' || k === 'password' || k.startsWith('_')) return;
      if (it[k] === undefined || it[k] === null || it[k] === '') return;
      known.add(k);
      extraNames.push(k);
    });
  });
  const fields = baseFields.concat(extraNames.slice(0, 6).map(k => ({
    name: k,
    label: _EXTRA_COL_LABELS[k] || k,
    type: /status|state|状态/i.test(k) ? 'select' : 'text'
  })));
  const table = document.createElement('table');
  table.className = 'table';
  const thead = document.createElement('thead');
  const hrow = document.createElement('tr');
  const idTh = document.createElement('th');
  idTh.textContent = 'ID';
  hrow.appendChild(idTh);
  fields.forEach(field => {
    const th = document.createElement('th');
    th.textContent = field.label || field.name;
    hrow.appendChild(th);
  });
  const opTh = document.createElement('th');
  opTh.textContent = '操作';
  hrow.appendChild(opTh);
  thead.appendChild(hrow);
  table.appendChild(thead);

  const tbody = document.createElement('tbody');
  if (!items || items.length === 0) {
    const erow = document.createElement('tr');
    const etd = document.createElement('td');
    etd.colSpan = fields.length + 2;
    etd.style.textAlign = 'center';
    etd.style.color = '#64748b';
    etd.textContent = '暂无数据';
    erow.appendChild(etd);
    tbody.appendChild(erow);
  } else {
    items.forEach(item => {
      const row = document.createElement('tr');
      const idTd = document.createElement('td');
      idTd.textContent = item.id !== undefined ? String(item.id) : '';
      row.appendChild(idTd);
      fields.forEach(field => {
        const td = document.createElement('td');
        let v = item[field.name];
        if (field.name === 'password' && v) v = '••••••••';
        if (field.type === 'select' && v) {
          const sp = document.createElement('span');
          const tone = _statusTone(v);
          sp.className = 'badge' + (tone ? ' badge-' + tone : '');
          sp.textContent = String(v);
          td.appendChild(sp);
        } else {
          td.textContent = v === undefined || v === null ? '' : String(v);
        }
        row.appendChild(td);
      });
      const opTd = document.createElement('td');
      (feature.actions || []).filter(_isRowAction).forEach(action => {
        const actionButton = document.createElement('button');
        actionButton.className = 'btn-sm';
        actionButton.textContent = action.label;
        actionButton.addEventListener('click', () => runAction(feature, action, item));
        opTd.appendChild(actionButton);
      });
      const editButton = document.createElement('button');
      editButton.className = 'btn-sm';
      editButton.textContent = '编辑';
      editButton.addEventListener('click', () => showForm(feature, item));
      const deleteButton = document.createElement('button');
      deleteButton.className = 'btn-sm btn-danger';
      deleteButton.textContent = '删除';
      deleteButton.addEventListener('click', () => deleteItem(feature, item.id));
      opTd.appendChild(editButton);
      opTd.appendChild(deleteButton);
      row.appendChild(opTd);
      tbody.appendChild(row);
    });
  }
  table.appendChild(tbody);

  const wrap = document.createElement('div');
  wrap.className = 'table-wrap';
  wrap.appendChild(table);
  dataList.innerHTML = '';
  dataList.appendChild(wrap);
}

function specPathParams(action) {
  return (String(action.path || '').match(/<([^>]+)>/g) || []).map(s => s.slice(1, -1));
}

function renderActionPanel(feature) {
  const panel = document.getElementById('action-panel');
  if (!panel) return;
  const actions = feature.actions || [];
  if (!actions.length) { panel.innerHTML = ''; return; }
  panel.innerHTML = '<h2>快捷业务操作</h2><div class="action-grid"></div><div id="action-result" class="action-result"></div>';
  const grid = panel.querySelector('.action-grid');
  actions.forEach(action => {
    const card = document.createElement('div');
    card.className = 'action-card';
    const title = document.createElement('div');
    title.className = 'action-title';
    title.textContent = action.label || action.key || '执行';
    const meta = document.createElement('div');
    meta.className = 'action-meta';
    meta.textContent = action.desc || (action.method + ' ' + action.path);
    card.appendChild(title);
    card.appendChild(meta);
    const placeholders = specPathParams(action);
    placeholders.forEach(name => {
      const input = document.createElement('input');
      input.className = 'action-param';
      input.dataset.param = name;
      input.placeholder = '输入目标 ' + name + '（如 1）';
      card.appendChild(input);
    });
    const declaredInputs = Array.isArray(action.inputs) ? action.inputs : null;
    const fieldsToRender = (feature.fields || []).filter(f => {
      if (placeholders.indexOf(f.name) >= 0) return false;
      if (declaredInputs !== null) return declaredInputs.indexOf(f.name) >= 0;
      return true;
    });
    fieldsToRender.forEach(field => {
      if (field.type === 'select' && Array.isArray(field.options) && field.options.length) {
        const sel = document.createElement('select');
        sel.className = action.method === 'GET' ? 'action-query' : 'action-body';
        sel.dataset.field = field.name;
        const opt0 = document.createElement('option');
        opt0.value = '';
        opt0.textContent = '选择' + (field.label || field.name) + '（可选）';
        sel.appendChild(opt0);
        field.options.forEach(o => {
          const opt = document.createElement('option');
          opt.value = o;
          opt.textContent = o;
          sel.appendChild(opt);
        });
        card.appendChild(sel);
      } else {
        const input = document.createElement('input');
        input.className = action.method === 'GET' ? 'action-query' : 'action-body';
        input.dataset.field = field.name;
        input.type = field.type === 'password' ? 'password' : 'text';
        input.placeholder = (field.label || field.name) + (action.method !== 'GET' && field.required ? ' *' : '');
        card.appendChild(input);
      }
    });
    const btn = document.createElement('button');
    btn.textContent = action.method === 'GET' ? '立即查询' : ('执行' + (action.label || ''));
    btn.addEventListener('click', () => runSpecAction(feature, action, card));
    card.appendChild(btn);
    grid.appendChild(card);
  });
}

function runSpecAction(feature, action, card) {
  let path = String(action.path || '');
  const paramInputs = Array.from(card.querySelectorAll('.action-param'));
  for (const inp of paramInputs) {
    const val = String(inp.value || '').trim();
    if (!val) {
      showToast('请先输入目标 ' + inp.dataset.param + '（可参考下方列表 ID）', 'error');
      inp.focus();
      return;
    }
    path = path.replace('<' + inp.dataset.param + '>', encodeURIComponent(val));
  }
  if (action.method === 'GET') {
    const qs = [];
    card.querySelectorAll('.action-query').forEach(inp => {
      if (inp.value !== '') qs.push(encodeURIComponent(inp.dataset.field) + '=' + encodeURIComponent(inp.value));
    });
    if (qs.length) path += (path.includes('?') ? '&' : '?') + qs.join('&');
  }
  const body = {};
  card.querySelectorAll('.action-body').forEach(inp => {
    if (inp.value !== '') body[inp.dataset.field] = inp.value;
  });
  const opts = { method: action.method, headers: {'Content-Type': 'application/json'} };
  if (action.method !== 'GET' && Object.keys(body).length) opts.body = JSON.stringify(body);
  fetch(path, opts)
    .then(r => r.json())
    .then(data => {
      const ok = data && data.ok !== false;
      _syncAuthFromAction(action, data, body);
      showToast(ok ? (data.message || '操作成功') : (data.error || '操作失败'), ok ? 'success' : 'error');
      renderActionResult(data, feature);
      _refreshAfterMutation(feature);
    })
    .catch(e => showToast(e.message || '操作失败', 'error'));
}

function renderActionResult(data, feature) {
  const box = document.getElementById('action-result');
  if (!box) return;
  if (!data || typeof data !== 'object') {
    box.textContent = String(data || '');
    return;
  }
  const labelMap = Object.assign({ id: 'ID', created_at: '创建时间', updated_at: '更新时间' }, _EXTRA_COL_LABELS || {});
  if (feature && Array.isArray(feature.fields)) {
    feature.fields.forEach(f => { if (f && f.name) labelMap[f.name] = f.label || f.name; });
  }
  const rows = Array.isArray(data.items)
    ? data.items
    : (data.item && typeof data.item === 'object' ? [data.item] : null);
  let html = '';
  if (data.error && data.ok === false) {
    html += '<div style="color:var(--danger);font-weight:600;margin-bottom:6px">' + escapeHtml(data.error) + '</div>';
  } else if (data.message) {
    const bg = data.summary ? 'background:var(--primary-soft);border:1px solid #bfdbfe;color:var(--primary);padding:8px 12px;border-radius:8px;' : 'color:var(--text);';
    html += '<div style="font-weight:600;margin-bottom:8px;' + bg + '">' + escapeHtml(data.message) + '</div>';
  }
  if (rows && rows.length) {
    const cols = Object.keys(rows[0]).filter(c => c !== 'password' && c !== 'updated_at');
    html += '<table class="table"><thead><tr>' + cols.map(c => '<th>' + escapeHtml(labelMap[c] || c) + '</th>').join('') +
      '</tr></thead><tbody>' + rows.map(it => '<tr>' + cols.map(c =>
        '<td>' + escapeHtml(it[c] === null || it[c] === undefined ? '' : it[c]) + '</td>').join('') +
      '</tr>').join('') + '</tbody></table>';
    box.innerHTML = html;
  } else if (Array.isArray(data.items) && data.items.length === 0) {
    box.innerHTML = html || '<div style="color:var(--muted)">未查到匹配记录</div>';
  } else if (html) {
    box.innerHTML = html;
  } else {
    box.textContent = JSON.stringify(data, null, 2);
  }
}

function renderFeaturePage(feature) {
  const main = document.getElementById('main');
  const prof = _designProfile();
  const isNotif = /notif|通知/i.test(feature.key + ' ' + feature.label);
  const isStats = /stat|看板/i.test(feature.key + ' ' + feature.label);
  const statusField = _pickStatusField(feature.fields || []);
  const filterBtns = (statusField && Array.isArray(statusField.options) && statusField.options.length)
    ? ['全部', ...statusField.options].map((o, idx) => `<button type="button" class="filter-btn ${idx === 0 ? 'active' : ''}" data-st="${escapeHtml(o)}">${escapeHtml(o)}</button>`).join('')
    : '';

  main.innerHTML = `
    <div class="page-head">
      <div>
        <h1>${escapeHtml(feature.label)}</h1>
        <div class="page-desc">${escapeHtml(feature.desc || '')}</div>
      </div>
      ${isNotif ? '<div class="badge badge-warn">未读通知：<strong id="unread-banner-count">0</strong> 条</div>' : ''}
    </div>
    ${isStats ? '<div id="feature-stats-board"></div>' : ''}
    <div class="toolbar">
      <div class="toolbar-left">
        <input type="text" id="search-input" placeholder="搜索${escapeHtml(feature.label)}...">
        <button id="search-btn">搜索</button>
      </div>
      <div class="toolbar-right">
        <button id="add-btn">+ 新增${escapeHtml(feature.label)}</button>
      </div>
    </div>
    ${filterBtns ? `<div class="filter-bar" id="status-filter-bar">${filterBtns}</div>` : ''}
    <div id="primary-view"></div>
    <div id="action-panel"></div>
    ${prof.archetype !== 'saas_admin' ? '<div class="section-label"><span>全部明细列表</span></div>' : ''}
    <div id="data-list"></div>
  `;

  let activeStatus = '全部';
  if (isStats) renderLiveStatsBoard(document.getElementById('feature-stats-board'), '全部');
  renderActionPanel(feature);
  renderDataList(feature, window.__featureCache[feature.key] || []);
  document.getElementById('add-btn').addEventListener('click', () => showForm(feature, null));
  const doSearch = () => loadDataList(feature, {
    query: (document.getElementById('search-input') || {}).value || '',
    status: activeStatus
  });
  document.getElementById('search-btn').addEventListener('click', doSearch);
  const sInput = document.getElementById('search-input');
  if (sInput) sInput.addEventListener('input', doSearch);
  const fbar = document.getElementById('status-filter-bar');
  if (fbar) {
    fbar.querySelectorAll('.filter-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        activeStatus = btn.dataset.st || '全部';
        fbar.querySelectorAll('.filter-btn').forEach(b => b.classList.toggle('active', b === btn));
        doSearch();
      });
    });
  }
  loadDataList(feature);
  refreshUnreadBadge();
}

function closeForm() {
  const ov = document.getElementById('data-form-overlay');
  if (ov && ov.parentNode) ov.parentNode.removeChild(ov);
  const old = document.getElementById('data-form');
  if (old && old.parentNode) old.parentNode.removeChild(old);
}

function showForm(feature, item) {
  closeForm();
  const overlay = document.createElement('div');
  overlay.id = 'data-form-overlay';
  overlay.className = 'modal-overlay';

  const form = document.createElement('form');
  form.method = 'POST';
  form.id = 'data-form';

  const header = document.createElement('div');
  header.style.cssText = 'display:flex;align-items:center;justify-content:space-between;padding-bottom:10px;border-bottom:1px solid #e2e8f0;';
  const ftitle = document.createElement('div');
  ftitle.style.cssText = 'font-weight:700;font-size:16px;color:#0f172a;';
  ftitle.textContent = (item && item.id ? '编辑' : '新增') + (feature.label || '记录');
  const closeBtn = document.createElement('button');
  closeBtn.type = 'button';
  closeBtn.className = 'btn-sm';
  closeBtn.textContent = '关闭';
  closeBtn.addEventListener('click', closeForm);
  header.appendChild(ftitle);
  header.appendChild(closeBtn);
  form.appendChild(header);

  (feature.fields || []).forEach(field => {
    const lbl = document.createElement('label');
    lbl.setAttribute('for', field.name);
    lbl.style.cssText = 'display:block;font-size:12.5px;font-weight:600;color:#334155;margin:6px 0 3px;';
    lbl.textContent = (field.label || field.name) + (field.required ? ' *' : '');
    form.appendChild(lbl);
    if (field.type === 'select' && Array.isArray(field.options) && field.options.length) {
      const sel = document.createElement('select');
      sel.name = field.name;
      sel.id = field.name;
      field.options.forEach(o => {
        const opt = document.createElement('option');
        opt.value = o;
        opt.textContent = o;
        if (item && String(item[field.name]) === String(o)) opt.selected = true;
        sel.appendChild(opt);
      });
      form.appendChild(sel);
    } else if (field.type === 'textarea') {
      const ta = document.createElement('textarea');
      ta.name = field.name;
      ta.id = field.name;
      ta.rows = 3;
      ta.placeholder = field.label || field.name;
      if (field.required) ta.required = true;
      if (item && item.id && item[field.name] !== undefined && item[field.name] !== null) {
        ta.value = item[field.name];
      }
      form.appendChild(ta);
    } else {
      const input = document.createElement('input');
      const ft = String(field.type || 'text').toLowerCase();
      input.type = ft === 'checkbox' ? 'checkbox' : (ft === 'password' ? 'password' : (ft === 'number' ? 'number' : 'text'));
      if (input.type === 'checkbox') input.value = '1';
      input.name = field.name;
      input.id = field.name;
      input.placeholder = field.label || field.name;
      if (field.required) input.required = true;
      if (item && item.id && item[field.name] !== undefined && item[field.name] !== null) {
        input.value = item[field.name];
      }
      form.appendChild(input);
    }
  });

  const btnRow = document.createElement('div');
  btnRow.style.cssText = 'display:flex;justify-content:flex-end;gap:10px;margin-top:12px;padding-top:10px;border-top:1px solid #e2e8f0;';
  const cancelButton = document.createElement('button');
  cancelButton.type = 'button';
  cancelButton.className = 'btn-secondary';
  cancelButton.textContent = '取消';
  cancelButton.addEventListener('click', closeForm);
  const submitButton = document.createElement('button');
  submitButton.type = 'submit';
  submitButton.className = 'btn-primary';
  submitButton.textContent = item ? '保存修改' : '确认提交';
  btnRow.appendChild(cancelButton);
  btnRow.appendChild(submitButton);
  form.appendChild(btnRow);

  overlay.appendChild(form);
  overlay.addEventListener('click', (e) => { if (e.target === overlay) closeForm(); });
  const main = document.getElementById('main');
  main.appendChild(overlay);

  form.addEventListener('submit', function(event) {
    event.preventDefault();
    const formData = new FormData(form);
    const data = {};
    formData.forEach((value, key) => { data[key] = value; });
    window.__listReqSeq[feature.key] = (window.__listReqSeq[feature.key] || 0) + 1;
    const url = item && item.id ? `/api/data/${feature.key}/${item.id}` : `/api/data/${feature.key}`;
    fetch(url, {
      method: item && item.id ? 'PUT' : 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data)
    })
    .then(r => r.json())
    .then(res => {
      if (res && res.ok === false) {
        showToast(res.error || '操作失败', 'error');
        return;
      }
      const cached = Array.isArray(window.__featureCache[feature.key]) ? window.__featureCache[feature.key].slice() : [];
      if (item && item.id) {
        const merged = Object.assign({}, item, data, (res && res.item) || {}, { id: item.id });
        const idx = cached.findIndex(x => String(x.id) === String(item.id));
        if (idx >= 0) cached[idx] = merged;
        else cached.unshift(merged);
      } else {
        const created = Object.assign({}, data, (res && res.item) || {}, { id: (res && res.id) || Date.now() });
        cached.unshift(created);
      }
      window.__listReqSeq[feature.key] = (window.__listReqSeq[feature.key] || 0) + 1;
      window.__featureCache[feature.key] = cached;
      renderArchetypePrimaryView(document.getElementById('primary-view'), feature, cached);
      renderDataList(feature, cached);
      showToast('操作成功', 'success');
      closeForm();
      _refreshAfterMutation(feature);
    })
    .catch(err => showToast((err && err.error) || '操作失败', 'error'));
  });
}

function deleteItem(feature, id) {
  fetch(`/api/data/${feature.key}/${id}`, { method: 'DELETE' })
    .then(r => r.json())
    .then(() => {
      const cached = Array.isArray(window.__featureCache[feature.key])
        ? window.__featureCache[feature.key].filter(x => String(x.id) !== String(id))
        : [];
      window.__listReqSeq[feature.key] = (window.__listReqSeq[feature.key] || 0) + 1;
      window.__featureCache[feature.key] = cached;
      renderArchetypePrimaryView(document.getElementById('primary-view'), feature, cached);
      renderDataList(feature, cached);
      _refreshAfterMutation(feature);
      showToast('删除成功', 'success');
    })
    .catch(err => showToast((err && err.error) || '删除失败', 'error'));
}

function runAction(feature, action, item) {
  let url = String(action.path || '');
  const phs = specPathParams(action);
  phs.forEach(name => {
    const v = item ? (item[name] !== undefined ? item[name] : (item.id !== undefined ? item.id : '')) : '';
    url = url.replace('<' + name + '>', encodeURIComponent(String(v)));
  });
  if (action.method === 'GET' && item && !phs.length) {
    const sig = url + ' ' + String(action.label || '');
    if (!/summary|汇总|统计/i.test(sig)) {
      if (/mine|我的/i.test(sig)) {
        const ownerKey = ['buyer', 'customer_name', 'applicant', 'borrower', 'owner'].find(k => item[k]);
        if (ownerKey) url += (url.includes('?') ? '&' : '?') + encodeURIComponent(ownerKey) + '=' + encodeURIComponent(String(item[ownerKey]));
        else if (item.id !== undefined) url += (url.includes('?') ? '&' : '?') + 'id=' + encodeURIComponent(String(item.id));
      } else if (item.id !== undefined) {
        url += (url.includes('?') ? '&' : '?') + 'id=' + encodeURIComponent(String(item.id));
      }
    }
  }
  const opts = { method: action.method, headers: {'Content-Type': 'application/json'} };
  if (action.method !== 'GET' && item) opts.body = JSON.stringify(item);
  fetch(url, opts)
    .then(r => r.json())
    .then(data => {
      const ok = data && data.ok !== false;
      _syncAuthFromAction(action, data, item);
      showToast(ok ? (data.message || '操作成功') : (data.error || '操作失败'), ok ? 'success' : 'error');
      renderActionResult(data, feature);
      const box = document.getElementById('action-result');
      if (box && box.innerHTML && action.method === 'GET') {
        box.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      }
      _refreshAfterMutation(feature);
    })
    .catch(err => showToast((err && err.message) || '操作失败', 'error'));
}

function renderLogin() {
  const main = document.getElementById('main');
  main.innerHTML = '';
  const loginFeature = (S.features || []).find(f => (f.actions || []).some(a => a.method === 'POST' && /login|登录/i.test((a.path || '') + (a.label || ''))));
  const loginAction = loginFeature
    ? (loginFeature.actions || []).find(a => a.method === 'POST' && /login|登录/i.test((a.path || '') + (a.label || ''))) : null;
  const regAction = loginFeature
    ? (loginFeature.actions || []).find(a => a.method === 'POST' && /register|注册/i.test((a.path || '') + (a.label || ''))) : null;
  const allFields = (loginFeature && loginFeature.fields && loginFeature.fields.length)
    ? loginFeature.fields : [{name: 'username', label: '账号'}, {name: 'password', label: '密码'}];
  const authFields = allFields.filter(f => !/^(role|status|department)$/i.test(f.name));
  const fields = authFields.length >= 2 ? authFields : allFields.slice(0, 2);

  let mode = 'login';
  const loginForm = document.createElement('form');
  loginForm.id = 'login-form';
  const heading = document.createElement('h2');
  const hint = document.createElement('div');
  hint.style.cssText = 'font-size:12px;color:#64748b;margin-bottom:10px;background:#f8fafc;padding:8px 10px;border-radius:8px;border:1px solid #e2e8f0;';
  hint.textContent = '默认管理员账号：admin　密码：Admin1234';
  loginForm.appendChild(heading);
  loginForm.appendChild(hint);

  fields.forEach(fld => {
    const n = fld.name;
    const label = document.createElement('label');
    label.setAttribute('for', n);
    label.textContent = (fld.label || n) + '：';
    const input = document.createElement('input');
    input.id = n;
    input.name = n;
    input.required = true;
    input.type = /password|pwd|密码/i.test(n) ? 'password' : 'text';
    input.placeholder = '请输入' + (fld.label || n);
    loginForm.appendChild(label);
    loginForm.appendChild(input);
  });

  const submitBtn = document.createElement('button');
  submitBtn.type = 'submit';
  loginForm.appendChild(submitBtn);

  let switchBtn = null;
  if (regAction) {
    switchBtn = document.createElement('button');
    switchBtn.type = 'button';
    switchBtn.id = 'auth-mode-switch';
    switchBtn.style.cssText = 'margin-top:6px;width:100%;background:transparent;color:var(--primary-2);border:1px solid var(--border);padding:8px;border-radius:8px;cursor:pointer;';
    loginForm.appendChild(switchBtn);
  }

  function syncMode() {
    const proj = (S.project && S.project.name) || '业务系统';
    heading.textContent = proj + (mode === 'login' ? ' · 登录' : ' · 注册新账号');
    submitBtn.textContent = mode === 'login' ? '登录' : '立即注册';
    if (switchBtn) switchBtn.textContent = mode === 'login' ? '没有账号？注册新账号' : '已有账号？返回登录';
  }
  syncMode();
  if (switchBtn) {
    switchBtn.addEventListener('click', () => { mode = mode === 'login' ? 'register' : 'login'; syncMode(); });
  }
  main.appendChild(loginForm);

  loginForm.addEventListener('submit', function(event) {
    event.preventDefault();
    const payload = {};
    fields.forEach(fld => {
      const el = document.getElementById(fld.name);
      payload[fld.name] = el ? el.value.trim() : '';
    });
    if (mode === 'register') {
      allFields.forEach(fld => {
        if (!(fld.name in payload) && Array.isArray(fld.options) && fld.options.length) {
          payload[fld.name] = fld.options[0];
        }
      });
    }
    const firstAcctKey = Object.keys(payload).find(k => !/password|pwd|role|status|department|captcha/i.test(k) && payload[k]);
    const username = payload.student_id || payload.username || payload.employee_id || payload.account || payload.user_id || (firstAcctKey ? payload[firstAcctKey] : '') || 'admin';
    const act = (mode === 'register' && regAction) ? regAction : loginAction;
    if (!act) {
      updateAuthState(username || 'admin');
      _goHash('#overview');
      return;
    }
    fetch(act.path, {
      method: act.method,
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(payload)
    })
    .then(r => r.json())
    .then(data => {
      if (data && data.ok) {
        if (mode === 'register') {
          showToast('注册成功，请使用新账号登录', 'success');
          mode = 'login';
          syncMode();
        } else {
          updateAuthState(data.username || data.student_id || username || 'admin');
          showToast('登录成功', 'success');
          _goHash('#overview');
        }
      } else {
        showToast((data && data.error) || (mode === 'register' ? '注册失败' : '登录失败'), 'error');
      }
    })
    .catch(() => showToast('网络请求失败', 'error'));
  });
}

function updateActiveNavLink(hash) {
  const cur = hash || '#overview';
  document.querySelectorAll('.nav-link').forEach(a => {
    a.classList.toggle('active', a.getAttribute('href') === cur);
  });
}

function navigateTo(hash) {
  const h = hash || '';
  if (h === '#visualizations') {
    renderVisualizations();
  } else if (h === '#login') {
    renderLogin();
  } else if (h === '#overview') {
    renderOverview();
  } else if (h.startsWith('#')) {
    const featureKey = h.slice(1).split('/')[0];
    const feature = (S.features || []).find(f => f.key === featureKey);
    if (feature) renderFeaturePage(feature);
    else renderOverview();
  } else {
    const hasLogin = (S.features || []).some(f => /login|signin|regist|auth|登录|注册|账号/i.test(String(f.key || '') + ' ' + String(f.label || '')));
    if (hasLogin && !sessionStorage.getItem('currentUser')) renderLogin();
    else renderOverview();
  }
  updateActiveNavLink(h);
}

function _firstStatusField() {
  for (const f of (S.features || [])) {
    const hit = _pickStatusField(f.fields || []);
    if (hit) return { feature: f, field: hit };
  }
  return null;
}

function renderVisualizations() {
  const main = document.getElementById('main');
  const sf = _firstStatusField();
  const donutTitle = sf ? (sf.feature.label + ' · ' + (sf.field.label || '状态') + '分布') : '各模块占比分布';
  const initSvg = '<svg viewBox="0 0 420 200" style="width:100%;height:auto"><text x="210" y="100" text-anchor="middle" font-size="13" fill="#64748b">正在加载实时统计...</text></svg>';
  main.innerHTML = `
    <div class="page-head"><div><h1>数据统计分析</h1><div class="page-desc">实时汇总《${escapeHtml((S.project && S.project.name) || '系统')}》各业务模块记录与分布趋势</div></div></div>
    <div class="chart-grid">
      <div id="bar-chart" class="chart-card">
        <div class="chart-title">各业务模块数据量对比</div>
        <div class="chart-body">${initSvg}</div>
      </div>
      <div id="donut-chart" class="chart-card">
        <div class="chart-title">${escapeHtml(donutTitle)}</div>
        <div class="chart-body">${initSvg}</div>
      </div>
      <div id="trend-chart" class="chart-card">
        <div class="chart-title">业务记录增长趋势</div>
        <div class="chart-body">${initSvg}</div>
      </div>
    </div>
  `;
  renderBarChart();
  renderDonutChart();
  renderTrendChart();
}

function renderBarChart() {
  const barChart = document.getElementById('bar-chart').querySelector('.chart-body');
  Promise.all((S.features || []).map(f => fetch(`/api/data/${f.key}`).then(r => r.json()).then(d => ({ feature: f, items: d.items || [] })).catch(() => ({ feature: f, items: [] }))))
    .then(data => {
      const maxCount = Math.max(1, ...data.map(d => d.items.length));
      const barWidth = 52;
      const barSpacing = 26;
      const chartWidth = Math.max(420, (barWidth + barSpacing) * data.length + 70);
      barChart.innerHTML = `
        <svg viewBox="0 0 ${chartWidth} 240" style="width:100%;height:auto">
          <line x1="42" y1="180" x2="${chartWidth - 16}" y2="180" stroke="#cbd5e1"/>
          <text x="36" y="40" text-anchor="end" font-size="11" fill="#64748b">${maxCount}</text>
          <text x="36" y="180" text-anchor="end" font-size="11" fill="#64748b">0</text>
          ${data.map((d, idx) => {
            const h = Math.round((d.items.length / maxCount) * 140);
            const x = 54 + idx * (barWidth + barSpacing);
            const lbl = escapeHtml(String(d.feature.label || '').slice(0, 6));
            return `<rect x="${x}" y="${180 - h}" width="${barWidth}" height="${h}" rx="4" fill="#2563eb" />
                    <text x="${x + barWidth / 2}" y="${174 - h}" text-anchor="middle" font-size="12" fill="#1e3a8a">${d.items.length}</text>
                    <text x="${x + barWidth / 2}" y="202" text-anchor="middle" font-size="11" fill="#334155">${lbl}</text>`;
          }).join('')}
        </svg>
      `;
    })
    .catch(() => { barChart.innerHTML = '<div>暂无数据</div>'; });
}

function renderDonutChart() {
  const el = document.getElementById('donut-chart').querySelector('.chart-body');
  Promise.all((S.features || []).map(f => fetch(`/api/data/${f.key}`).then(r => r.json()).then(d => ({ feature: f, items: d.items || [] })).catch(() => ({ feature: f, items: [] }))))
    .then(data => {
      const sf = _firstStatusField();
      const counts = {};
      if (sf) {
        (sf.field.options || []).forEach(o => { counts[o] = 0; });
        const bucket = data.find(d => d.feature.key === sf.feature.key) || { items: [] };
        bucket.items.forEach(it => {
          const k = String(it[sf.field.name] || '未设置');
          counts[k] = (counts[k] || 0) + 1;
        });
      } else {
        data.forEach(d => { counts[d.feature.label] = d.items.length; });
      }
      const keys = Object.keys(counts);
      const total = keys.reduce((a, k) => a + counts[k], 0);
      const colors = ['#2563eb', '#10b981', '#f59e0b', '#ef4444', '#6366f1'];
      const rowH = 38;
      const chartHeight = Math.max(180, keys.length * rowH + 36);
      el.innerHTML = `
        <svg viewBox="0 0 380 ${chartHeight}" style="width:100%;height:auto">
          ${keys.map((k, i) => {
            const w = total ? Math.round(counts[k] / total * 210) : 0;
            return `<text x="6" y="${26 + i * rowH}" font-size="12" fill="#334155">${escapeHtml(k)}</text>
                    <rect x="96" y="${12 + i * rowH}" width="210" height="18" rx="4" fill="#f1f5f9" />
                    <rect x="96" y="${12 + i * rowH}" width="${w}" height="18" rx="4" fill="${colors[i % colors.length]}" />
                    <text x="314" y="${26 + i * rowH}" font-size="12" fill="#0f172a">${counts[k]}</text>`;
          }).join('')}
          <text x="6" y="${chartHeight - 8}" font-size="12" fill="#64748b">合计：${total}</text>
        </svg>
      `;
    })
    .catch(() => { el.innerHTML = '<div>暂无数据</div>'; });
}

function renderTrendChart() {
  const trendChart = document.getElementById('trend-chart').querySelector('.chart-body');
  Promise.all((S.features || []).map(f => fetch(`/api/data/${f.key}`).then(r => r.json()).then(d => d.items || []).catch(() => [])))
    .then(lists => {
      const byDay = {};
      lists.forEach(arr => {
        arr.forEach(it => {
          const day = String(it.created_at || '2026-12-29').slice(0, 10);
          byDay[day] = (byDay[day] || 0) + 1;
        });
      });
      const days = Object.keys(byDay).sort();
      if (!days.length) {
        trendChart.innerHTML = '<svg viewBox="0 0 420 200" style="width:100%;height:auto"><text x="210" y="100" text-anchor="middle" font-size="13" fill="#64748b">暂无趋势数据</text></svg>';
        return;
      }
      const maxV = Math.max(1, ...days.map(d => byDay[d]));
      const chartW = Math.max(420, days.length * 90 + 80);
      const pts = days.map((d, i) => {
        const x = 56 + i * ((chartW - 96) / Math.max(1, days.length - 1 || 1));
        const y = 175 - Math.round((byDay[d] / maxV) * 130);
        return { x, y, d, v: byDay[d] };
      });
      const poly = pts.map(p => `${p.x},${p.y}`).join(' ');
      trendChart.innerHTML = `
        <svg viewBox="0 0 ${chartW} 225" style="width:100%;height:auto">
          <line x1="40" y1="175" x2="${chartW - 20}" y2="175" stroke="#cbd5e1"/>
          <polyline fill="none" stroke="#2563eb" stroke-width="2.5" points="${poly}" />
          ${pts.map(p => `
            <circle cx="${p.x}" cy="${p.y}" r="4.5" fill="#2563eb" />
            <text x="${p.x}" y="${p.y - 10}" text-anchor="middle" font-size="11" fill="#0f172a">${p.v}</text>
            <text x="${p.x}" y="198" text-anchor="middle" font-size="10.5" fill="#64748b">${escapeHtml(p.d.slice(5))}</text>
          `).join('')}
        </svg>
      `;
    })
    .catch(() => { trendChart.innerHTML = '<div>暂无数据</div>'; });
}

function init() {
  applyProductLayout();
  renderNav();
  const saved = sessionStorage.getItem('currentUser') || '';
  updateAuthState(saved);
  const logoutBtn = document.getElementById('logout-btn');
  if (logoutBtn) {
    logoutBtn.addEventListener('click', () => {
      updateAuthState('');
      showToast('已退出登录', 'success');
      _goHash('#login');
    });
  }
  window.addEventListener('hashchange', () => navigateTo(location.hash));
  navigateTo(location.hash);
}

init();
