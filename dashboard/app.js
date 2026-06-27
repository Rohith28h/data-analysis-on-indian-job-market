const $ = (sel) => document.querySelector(sel);
const toast = (msg, ms = 3500) => {
  const el = $('#toast');
  if (!el) return;
  el.textContent = msg;
  el.classList.add('show');
  setTimeout(() => el.classList.remove('show'), ms);
};

function formatInt(n){
  try { return new Intl.NumberFormat(undefined).format(n); } catch { return String(n); }
}
function formatLpa(n){
  return (Math.round(n * 10) / 10).toFixed(1);
}

/* ── Crimson & Ash chart palette ── */
const C = {
  crimson:    '#DC2626',
  crimsonA:   'rgba(220,38,38,.80)',
  crimsonAlt: 'rgba(220,38,38,.50)',
  deepRed:    '#7F1D1D',
  deepRedA:   'rgba(127,29,29,.70)',
  blush:      '#FCA5A5',
  blushA:     'rgba(252,165,165,.65)',
  gold:       '#D97706',
  goldA:      'rgba(217,119,6,.75)',
  goldAlt:    'rgba(217,119,6,.40)',
  ash:        '#1C0A0A',
  /* axis / label text */
  axisText:   'rgba(28,10,10,.75)',
  axisMuted:  'rgba(28,10,10,.50)',
  gridLine:   'rgba(127,29,29,.10)',
};

/* ── shared Chart.js defaults ── */
const TICK  = { color: C.axisText,  font: { size: 11, weight: '600' } };
const TICKB = { color: C.axisText,  font: { size: 11, weight: '700' } };
const GRID  = { color: C.gridLine };

function salaryHeatmapColorLpa(lpa){
  const v = Number(lpa);
  if (Number.isNaN(v)) return 'rgba(127,29,29,.08)';
  if (v > 35) return '#7F1D1D';
  if (v > 28) return '#DC2626';
  if (v > 22) return '#D97706';
  return '#1D9E75';
}

function buildSalaryHeatmap(el, rows){
  const roles = Array.from(new Set(rows.map(r => r.role)));
  const tiers = Array.from(new Set(rows.map(r => r.company_tier)));
  const map   = new Map(rows.map(r => [`${r.role}||${r.company_tier}`, r]));

  const table = document.createElement('table');
  table.className = 'heatmapTable';
  table.style.cssText = 'width:100%;border-collapse:separate;border-spacing:0;font-size:12px;';

  const thead = document.createElement('thead');
  const trh   = document.createElement('tr');

  const th0 = document.createElement('th');
  th0.textContent = 'Role';
  th0.style.cssText = 'position:sticky;left:0;z-index:2;background:#FEF2F2;color:#7F1D1D;padding:10px 12px;text-align:left;';
  trh.appendChild(th0);

  tiers.forEach(tier => {
    const th = document.createElement('th');
    th.textContent = tier;
    th.style.cssText = 'padding:10px;white-space:nowrap;background:#FEF2F2;color:#7F1D1D;position:sticky;top:0;z-index:1;border-bottom:1px solid rgba(127,29,29,.12);';
    trh.appendChild(th);
  });
  thead.appendChild(trh);
  table.appendChild(thead);

  const tbody = document.createElement('tbody');
  roles.forEach(role => {
    const tr = document.createElement('tr');

    const tdRole = document.createElement('td');
    tdRole.textContent = role;
    tdRole.style.cssText = 'padding:10px 12px;font-weight:700;white-space:nowrap;border-bottom:1px solid rgba(127,29,29,.08);position:sticky;left:0;background:#FEF2F2;color:#1C0A0A;z-index:1;';
    tr.appendChild(tdRole);

    tiers.forEach(tier => {
      const r  = map.get(`${role}||${tier}`);
      const td = document.createElement('td');
      td.style.cssText = 'padding:10px;text-align:center;white-space:nowrap;border-bottom:1px solid rgba(127,29,29,.06);border-right:1px solid rgba(127,29,29,.04);';

      if (!r){
        td.textContent = '—';
        td.style.color = 'rgba(28,10,10,.25)';
        td.style.background = 'rgba(127,29,29,.03)';
        return tr.appendChild(td);
      }

      const bg = salaryHeatmapColorLpa(r.salary);
      td.style.background = bg;
      /* text contrast per bg */
      td.style.color = (bg === '#D97706' || bg === '#1D9E75') ? 'rgba(255,255,255,.95)' : 'rgba(255,255,255,.95)';
      td.style.fontWeight = '700';
      td.textContent = formatLpa(r.salary);
      td.title = `${role} • ${tier}\nAvg Salary: ${formatLpa(r.salary)} LPA\nJobs: ${formatInt(r.jobs)}`;
      tr.appendChild(td);
    });

    tbody.appendChild(tr);
  });

  table.appendChild(tbody);
  el.innerHTML = '';
  el.appendChild(table);
}

async function loadAnalytics(){
  const url = new URL('../data/analytics.json', window.location.href).toString();
  try {
    const res = await fetch(url, { cache: 'no-store' });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();
  } catch (e){
    console.error('Failed to load analytics.json via fetch:', e);
    toast('Local file access blocked. Open via a local server to render charts.', 6000);
    throw e;
  }
}

function setKpis(kpis){
  for (const [key, val] of Object.entries(kpis)){
    const card = document.querySelector(`[data-kpi="${key}"] .kpiValue`);
    if (!card) continue;
    if (typeof val === 'number'){
      card.textContent = key.includes('salary') ? formatLpa(val) : formatInt(val);
    } else {
      card.textContent = String(val);
    }
  }
}

function renderTopSkills(ctx, topSkills){
  const slice = topSkills.slice(0, 12);
  return new Chart(ctx, {
    type: 'bar',
    data: {
      labels: slice.map(d => d.skill),
      datasets: [{
        label: 'Total Jobs',
        data: slice.map(d => d.total_jobs),
        backgroundColor: slice.map((_, i) => i === 0 ? C.crimson : C.crimsonA),
        borderColor: 'rgba(127,29,29,.15)',
        borderWidth: 1,
        borderRadius: 8,
        barThickness: 18
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (c) => {
              const d = slice[c.dataIndex];
              return `Jobs: ${formatInt(d.total_jobs)} • Avg Salary: ${formatLpa(d.avg_salary)} LPA`;
            }
          }
        }
      },
      scales: {
        x: { grid: { display: false }, ticks: TICKB },
        y: { grid: GRID, ticks: { ...TICK, callback: v => formatInt(v) } }
      }
    }
  });
}

function renderRoleDistribution(ctx, data){
  const colors = [
    C.crimson, C.deepRed, C.gold, C.blush,
    'rgba(220,38,38,.55)', 'rgba(127,29,29,.55)',
    'rgba(217,119,6,.65)', 'rgba(252,165,165,.75)',
    '#B91C1C', '#991B1B', '#92400E', '#FCD34D'
  ];

  return new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: data.map(d => d.role),
      datasets: [{
        data: data.map(d => d.count),
        backgroundColor: colors.slice(0, data.length),
        borderColor: '#fff',
        borderWidth: 2,
        hoverOffset: 6
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'bottom',
          labels: { color: C.ash, boxWidth: 10, boxHeight: 10, font: { weight: '600', size: 11 } },
          maxHeight: 70
        },
        tooltip: {
          callbacks: {
            label: (c) => {
              const d = data[c.dataIndex];
              return `${d.role}: ${formatInt(d.count)} jobs • Avg: ${formatLpa(d.avg_salary)} LPA`;
            }
          }
        }
      },
      cutout: '58%'
    }
  });
}

function renderCityDemand(ctx, cityDemand){
  const jobs = cityDemand.map(d => d.total_jobs);
  const avgS = cityDemand.map(d => d.avg_salary);

  return new Chart(ctx, {
    type: 'bar',
    data: {
      labels: cityDemand.map(d => d.city),
      datasets: [{
        label: 'Total Jobs',
        data: jobs,
        backgroundColor: C.crimsonA,
        borderRadius: 8,
        borderWidth: 1,
        borderColor: 'rgba(127,29,29,.20)',
        barThickness: 18
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (c) => `Jobs: ${formatInt(jobs[c.dataIndex])} • Avg Salary: ${formatLpa(avgS[c.dataIndex])} LPA`
          }
        }
      },
      scales: {
        x: { grid: { display: false }, ticks: TICKB },
        y: { grid: GRID, ticks: { ...TICK, callback: v => formatInt(v) } }
      }
    }
  });
}

function renderWorkMode(ctx, workMode){
  const bgMap = {
    'Hybrid':  C.crimson,
    'Remote':  C.gold,
    'On-site': C.deepRed
  };

  return new Chart(ctx, {
    type: 'bar',
    data: {
      labels: workMode.map(d => d.work_mode),
      datasets: [{
        label: 'Jobs',
        data: workMode.map(d => d.count),
        backgroundColor: workMode.map(d => bgMap[d.work_mode] || C.crimsonA),
        borderRadius: 10,
        borderWidth: 1,
        borderColor: 'rgba(127,29,29,.15)'
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (c) => {
              const d = workMode[c.dataIndex];
              return `Jobs: ${formatInt(d.count)} • Avg Salary: ${formatLpa(d.avg_salary)} LPA`;
            }
          }
        }
      },
      scales: {
        x: { grid: { display: false }, ticks: TICKB },
        y: { grid: GRID, ticks: { ...TICK, callback: v => formatInt(v) } }
      }
    }
  });
}

function renderPostingTrend(ctx, postingTrend){
  const jobs = postingTrend.map(d => d.jobs_posted);
  const avgS = postingTrend.map(d => d.avg_salary);

  return new Chart(ctx, {
    type: 'line',
    data: {
      labels: postingTrend.map(d => d.month),
      datasets: [
        {
          label: 'Jobs posted',
          data: jobs,
          borderColor: C.crimson,
          backgroundColor: 'rgba(220,38,38,.10)',
          tension: .35,
          fill: true,
          pointRadius: 3,
          pointBackgroundColor: C.crimson
        },
        {
          label: 'Avg Salary (LPA)',
          data: avgS,
          borderColor: C.gold,
          backgroundColor: 'rgba(217,119,6,.08)',
          tension: .35,
          fill: false,
          pointRadius: 3,
          pointBackgroundColor: C.gold,
          yAxisID: 'y2'
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'bottom',
          labels: { color: C.ash, boxWidth: 10, font: { weight: '600', size: 11 } }
        },
        tooltip: {
          callbacks: {
            label: (c) => {
              const idx = c.dataIndex;
              return c.dataset.label.includes('Jobs')
                ? `Jobs: ${formatInt(jobs[idx])}`
                : `Avg Salary: ${formatLpa(avgS[idx])} LPA`;
            }
          }
        }
      },
      scales: {
        x:  { grid: { display: false }, ticks: TICKB },
        y:  { grid: GRID, ticks: { ...TICK, callback: v => formatInt(v) } },
        y2: { position: 'right', grid: { drawOnChartArea: false }, ticks: { ...TICK } }
      }
    }
  });
}

function renderSalaryDistribution(ctx, salaryDistribution){
  return new Chart(ctx, {
    type: 'bar',
    data: {
      labels: salaryDistribution.map(d => d.range),
      datasets: [{
        label: 'Count',
        data: salaryDistribution.map(d => d.count),
        backgroundColor: C.blushA,
        borderRadius: 8,
        borderWidth: 1,
        borderColor: 'rgba(220,38,38,.20)'
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: { callbacks: { label: (c) => `Count: ${formatInt(c.raw)}` } }
      },
      scales: {
        x: { grid: { display: false }, ticks: TICKB },
        y: { grid: GRID, ticks: { ...TICK, callback: v => formatInt(v) } }
      }
    }
  });
}

function renderExpSalary(ctx, expSalary){
  return new Chart(ctx, {
    type: 'line',
    data: {
      labels: expSalary.map(d => d.experience_label),
      datasets: [{
        label: 'Avg Salary (LPA)',
        data: expSalary.map(d => d.avg_salary),
        borderColor: C.crimson,
        backgroundColor: 'rgba(220,38,38,.10)',
        tension: .35,
        fill: true,
        pointRadius: 4,
        pointBackgroundColor: C.crimson
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: 'bottom', labels: { color: C.ash, font: { weight: '600', size: 11 } } },
        tooltip: { callbacks: { label: (c) => `Avg Salary: ${formatLpa(c.raw)} LPA` } }
      },
      scales: {
        x: { grid: { display: false }, ticks: TICKB },
        y: { grid: GRID, ticks: TICK }
      }
    }
  });
}

function renderTierSalary(ctx, tierSalary){
  const avg = tierSalary.map(d => d.avg_salary);
  const min = tierSalary.map(d => d.min_salary);
  const max = tierSalary.map(d => d.max_salary);

  return new Chart(ctx, {
    type: 'bar',
    data: {
      labels: tierSalary.map(d => d.company_tier),
      datasets: [
        {
          label: 'Avg Salary',
          data: avg,
          backgroundColor: C.crimsonA,
          borderRadius: 8,
          borderWidth: 1,
          borderColor: 'rgba(127,29,29,.20)'
        },
        {
          label: 'Min Salary',
          data: min,
          backgroundColor: C.blushA,
          borderRadius: 8,
          borderWidth: 1,
          borderColor: 'rgba(252,165,165,.35)'
        },
        {
          label: 'Max Salary',
          data: max,
          backgroundColor: C.goldAlt,
          borderRadius: 8,
          borderWidth: 1,
          borderColor: 'rgba(217,119,6,.35)'
        }
      ]
    },
    options: {
      indexAxis: 'y',
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: 'bottom', labels: { color: C.ash, font: { weight: '600', size: 11 } } },
        tooltip: { callbacks: { label: (c) => `${c.dataset.label}: ${formatLpa(c.raw)} LPA` } }
      },
      scales: {
        x: { grid: GRID, ticks: TICK },
        y: { grid: { display: false }, ticks: TICKB }
      }
    }
  });
}

function renderCityTopSkills(el, cityName, cityTopSkills){
  el.innerHTML = '';
  const list = cityTopSkills?.[cityName] || [];
  const subtitle = $('#cityTopSkillsSubtitle');
  if (subtitle) subtitle.textContent = cityName || '—';

  const frag = document.createDocumentFragment();
  list.forEach(item => {
    const row = document.createElement('div');
    row.className = 'tableRow';

    const left = document.createElement('div');
    left.className = 'left';

    const skill = document.createElement('div');
    skill.className = 'skill';
    skill.textContent = item.skill;

    const count = document.createElement('div');
    count.className = 'count';
    count.textContent = `${formatInt(item.count)} postings`;

    left.appendChild(skill);
    left.appendChild(count);

    const right = document.createElement('div');
    right.className = 'salary';
    right.textContent = `${formatLpa(item.avg_salary)} LPA`;

    row.appendChild(left);
    row.appendChild(right);
    frag.appendChild(row);
  });
  el.appendChild(frag);
}

function renderCooccurrence(el, pairs){
  el.innerHTML = '';
  const frag = document.createDocumentFragment();
  pairs.slice(0, 30).forEach(p => {
    const item = document.createElement('div');
    item.className = 'coocItem';

    const top = document.createElement('div');
    top.className = 'coocTop';

    const pairsEl = document.createElement('div');
    pairsEl.className = 'coocPairs';
    pairsEl.textContent = `${p.skill1} + ${p.skill2}`;

    const countEl = document.createElement('div');
    countEl.className = 'coocCount';
    countEl.textContent = `${formatInt(p.co_count)} co-occurrences`;

    top.appendChild(pairsEl);
    top.appendChild(countEl);

    const badge = document.createElement('div');
    badge.className = 'coocBadge';
    badge.textContent = 'Frequently paired';

    item.appendChild(top);
    item.appendChild(badge);
    frag.appendChild(item);
  });
  el.appendChild(frag);
}

(async function init(){
  let analytics;
  try {
    analytics = await loadAnalytics();
  } catch (e) {
    return;
  }

  setKpis(analytics.kpis);

  const citySelect = $('#citySelect');
  const cities = (analytics.city_demand || []).map(d => d.city);
  citySelect.innerHTML = '';
  cities.forEach(c => {
    const opt = document.createElement('option');
    opt.value = c; opt.textContent = c;
    citySelect.appendChild(opt);
  });
  const initialCity = cities[0] || '';
  if (initialCity) citySelect.value = initialCity;

  renderCityTopSkills($('#cityTopSkillsTable'), citySelect.value, analytics.city_top_skills);
  citySelect.addEventListener('change', () => {
    renderCityTopSkills($('#cityTopSkillsTable'), citySelect.value, analytics.city_top_skills);
  });

  const roleDist = analytics.role_distribution.map(d => ({
    role: d.role, count: d.count, avg_salary: d.avg_salary
  }));

  const ctxRole  = $('#roleDistChart').getContext('2d');
  const roleSearch = $('#roleSearch');
  let roleChart  = null;

  const renderRoleCanvas = () => {
    const q = roleSearch?.value.trim().toLowerCase() || '';
    const filtered = q ? roleDist.filter(r => r.role.toLowerCase().includes(q)) : roleDist;
    const use = filtered.length ? filtered : roleDist.slice(0, 6);
    if (roleChart) roleChart.destroy();
    roleChart = renderRoleDistribution(ctxRole, use);
  };

  roleSearch.addEventListener('input', renderRoleCanvas);
  renderRoleCanvas();

  renderTopSkills($('#topSkillsChart').getContext('2d'), analytics.top_skills);
  renderCityDemand($('#cityDemandChart').getContext('2d'), analytics.city_demand);
  renderWorkMode($('#workModeChart').getContext('2d'), analytics.work_mode);
  renderPostingTrend($('#postingTrendChart').getContext('2d'), analytics.posting_trend);
  renderSalaryDistribution($('#salaryDistChart').getContext('2d'), analytics.salary_distribution);
  renderExpSalary($('#expSalaryChart').getContext('2d'), analytics.exp_salary);
  renderTierSalary($('#tierSalaryChart').getContext('2d'), analytics.tier_salary);
  buildSalaryHeatmap($('#salaryHeatmapTable'), analytics.salary_heatmap);
  renderCooccurrence($('#coocGrid'), analytics.skill_cooccurrence);

  toast('Dashboard loaded.', 2000);
})();