const $ = id => document.getElementById(id);
const fields = ['name', 'skills', 'interests', 'level', 'hours', 'career'];
let target = '';

const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const chips = (list, cls) => list.map(s => `<span class="chip ${cls}">${esc(s)}</span>`).join('') || '<span>None</span>';
const profile = () => Object.fromEntries(fields.map(f => [f, $(f).value]));
const load = key => { try { return JSON.parse(localStorage.getItem(key)) || {}; } catch { return {}; } };
const save = (key, value) => { try { localStorage.setItem(key, JSON.stringify(value)); } catch {} };

async function post(url, body) {
  const options = body instanceof FormData ? {body} : {headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)};
  let response, data;
  try { response = await fetch(url, {method: 'POST', ...options}); data = await response.json(); }
  catch { throw new Error('Cannot reach the server. Is app.py still running?'); }
  if (!response.ok) throw new Error(data.error || 'Request failed.');
  return data;
}

Object.entries(load('profile')).forEach(([k, v]) => { if (fields.includes(k)) $(k).value = v; });

$('profile').onsubmit = async event => {
  event.preventDefault();
  $('planError').textContent = '';
  const button = event.submitter; button.disabled = true;
  try {
    const data = await post('/api/plan', profile());
    save('profile', profile());
    target = data.gap.title;
    $('greeting').textContent = `2. Career matches${$('name').value ? ' for ' + $('name').value : ''}`;
    $('matches').innerHTML = data.matches.map(m => `<article><h3>${esc(m.title)}</h3><strong>${m.match}% match</strong></article>`).join('') || '<p>No matches yet. Your chosen career is analysed below.</p>';
    $('gapTitle').textContent = `${target}: you have ${data.gap.readiness}% of the core skills.`;
    $('bar').value = data.gap.readiness;
    $('gap').innerHTML = `<p>You have: ${chips(data.gap.have, 'ok')}</p><p>To learn: ${chips(data.gap.missing, 'no')}</p>`;
    const done = load('done');
    $('roadmap').innerHTML = data.roadmap.map(r => {
      const key = target + '|' + r.task;
      return `<label class="step"><input type="checkbox" data-key="${esc(key)}" ${done[key] ? 'checked' : ''}><span><b>${esc(r.when)}</b> ${esc(r.task)} ${r.link ? `<a href="${esc(r.link)}" target="_blank" rel="noopener">Free resource</a>` : ''}</span></label>`;
    }).join('');
    $('results').hidden = false;
    $('results').scrollIntoView({behavior: 'smooth'});
  } catch (e) { $('planError').textContent = e.message; $('results').hidden = true; }
  finally { button.disabled = false; }
};

$('roadmap').onchange = e => { const done = load('done'); done[e.target.dataset.key] = e.target.checked; save('done', done); };

const say = (cls, html) => $('chat').insertAdjacentHTML('beforeend', `<div class="msg ${cls}">${html}</div>`);
$('chatForm').onsubmit = async event => {
  event.preventDefault();
  const question = $('question').value.trim();
  if (!question) return;
  const button = event.submitter || event.target.querySelector('button');
  if (button.disabled) return;
  button.disabled = true; button.textContent = 'Thinking…';
  say('you', esc(question));
  $('question').value = '';
  try {
    const data = await post('/api/chat', {...profile(), career: $('career').value || target, question});
    say('bot', `${esc(data.answer)}<small>${esc(data.source)}</small>`);
  } catch (e) { say('bot', esc(e.message)); }
  finally { button.disabled = false; button.textContent = 'Ask'; }
};

$('resumeForm').onsubmit = async event => {
  event.preventDefault();
  const form = new FormData(event.target);
  const button = event.target.querySelector('button'); button.disabled = true;
  form.append('career', $('career').value || target);
  try {
    const r = await post('/api/resume', form);
    $('resumeResult').innerHTML = `<h3>Score: ${r.score}/100 for ${esc(r.career)}</h3>
      <ul>${r.checks.map(c => `<li>${c.ok ? '✅' : '❌'} ${esc(c.name)}</li>`).join('')}</ul>
      <p>Skills found: ${chips(r.found, 'ok')}</p><p>Not found: ${chips(r.missing, 'no')}</p><small>Only add skills you really have.</small>`;
  } catch (e) { $('resumeResult').innerHTML = `<p class="error">${esc(e.message)}</p>`; }
  finally { button.disabled = false; }
};
