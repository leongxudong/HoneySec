'use strict';
const byId = id => document.getElementById(id);
let events = [];
function render() {
  byId('total').textContent = events.length;
  byId('logins').textContent = events.filter(e => e.event_type === 'login_attempt').length;
  byId('services').textContent = new Set(events.map(e => e.service)).size;
  const filter = byId('filter').value;
  const selected = events.filter(e => !filter || e.service === filter);
  const rows = selected.map(e => {
    const row = document.createElement('tr');
    for (const val of [e.timestamp, e.service, e.event_type.replaceAll('_', ' '), 
      e.source_ip ? e.source_ip + (e.source_port ? ':' + e.source_port : '') : 'unknown', e.severity]) {
      const cell = document.createElement('td');
      cell.textContent = val ?? '—';
      if (val === 'high' || val === 'medium') cell.className = val;
      row.append(cell);
    }
    return row;
  });
  byId('events').replaceChildren(...rows);
  byId('empty').textContent = selected.length ? '' : 'No matching events yet. Run the supplied self-test to generate synthetic alerts.';
}
async function refresh() {
  try {
    const response = await fetch('/api/events', {cache: 'no-store'});
    if (!response.ok) throw new Error('unavailable');
    events = (await response.json()).events;
    render();
    byId('status').textContent = 'Connected';
  } catch {
    byId('status').textContent = 'Disconnected — showing last loaded events';
  }
}
byId('filter').addEventListener('change', render);
refresh();
setInterval(refresh, 5000);
