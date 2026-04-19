from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession

from governance_api.core.auth import CurrentUser, get_current_user
from governance_api.database import get_db
from governance_api.schemas.monitoring import MonitoringOverviewResponse
from governance_api.services.monitoring_service import MonitoringService

router = APIRouter(prefix="/monitoring", tags=["monitoring"])


def get_service(db: AsyncSession = Depends(get_db)) -> MonitoringService:
    return MonitoringService(db)


@router.get("/overview", response_model=MonitoringOverviewResponse)
async def overview(
    window_hours: int = 24,
    svc: MonitoringService = Depends(get_service),
    user: CurrentUser = Depends(get_current_user),
) -> MonitoringOverviewResponse:
    return await svc.overview(tenant_id=user.tenant_id, window_hours=window_hours)


@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard() -> str:
    return """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Agent Governance Monitor</title>
  <style>
    body { font-family: Arial, sans-serif; margin: 0; background:#0b1220; color:#e5ecff; }
    .wrap { max-width: 1100px; margin: 0 auto; padding: 16px; }
    .card { background:#131d33; border:1px solid #243255; border-radius:10px; padding:12px; margin-bottom:12px; }
    .row { display:grid; grid-template-columns: repeat(4, 1fr); gap:10px; }
    .stat { font-size:24px; font-weight:bold; }
    table { width:100%; border-collapse: collapse; }
    th, td { padding:8px; border-bottom:1px solid #243255; text-align:left; font-size:14px; }
    input, button { border-radius:6px; border:1px solid #32466f; background:#0f1730; color:#fff; padding:8px; }
    button { cursor:pointer; }
    .small { font-size:12px; color:#9eb0d8; }
  </style>
</head>
<body>
  <div class="wrap">
    <h2>Agent Governance Monitor</h2>
    <div class="card">
      <label>Tenant ID:</label>
      <input id="tenant" value="acme" />
      <button onclick="refresh()">Refresh</button>
      <span class="small">Use with /api/v1/demo actions or your own API calls.</span>
    </div>

    <div class="card row" id="stats"></div>

    <div class="card">
      <h3>Decisions</h3>
      <pre id="decisions"></pre>
    </div>

    <div class="card">
      <h3>Tools Touched</h3>
      <pre id="tools"></pre>
    </div>

    <div class="card">
      <h3>Data Access</h3>
      <pre id="data"></pre>
    </div>

    <div class="card">
      <h3>Agent Controls (Kill/Sandbox Visibility)</h3>
      <table>
        <thead><tr><th>Agent</th><th>Status</th><th>Sandbox</th><th>Kill Blocked</th></tr></thead>
        <tbody id="controls"></tbody>
      </table>
    </div>

    <div class="card">
      <h3>Recent Events</h3>
      <table>
        <thead><tr><th>Time</th><th>Type</th><th>Agent</th><th>Tool</th><th>Decision</th></tr></thead>
        <tbody id="events"></tbody>
      </table>
    </div>
  </div>
  <script>
    async function refresh() {
      const tenant = document.getElementById('tenant').value;
      const res = await fetch(`/api/v1/monitoring/overview?tenant_id=${encodeURIComponent(tenant)}&window_hours=48`);
      const d = await res.json();

      document.getElementById('stats').innerHTML = `
        <div class="card"><div class="small">Agents</div><div class="stat">${d.total_agents}</div></div>
        <div class="card"><div class="small">Active</div><div class="stat">${d.active_agents}</div></div>
        <div class="card"><div class="small">Sandboxed</div><div class="stat">${d.sandboxed_agents}</div></div>
        <div class="card"><div class="small">Suspended</div><div class="stat">${d.suspended_agents}</div></div>
      `;

      document.getElementById('decisions').textContent = JSON.stringify(d.decisions, null, 2);
      document.getElementById('tools').textContent = JSON.stringify(d.tool_touches, null, 2);
      document.getElementById('data').textContent = JSON.stringify(d.data_access, null, 2);

      document.getElementById('controls').innerHTML = d.controls.map(c => `
        <tr><td>${c.agent_name} (${c.agent_id.slice(0,8)})</td><td>${c.status}</td><td>${c.sandbox_mode}</td><td>${c.blocked_by_kill_switch}</td></tr>
      `).join('');

      document.getElementById('events').innerHTML = d.recent_events.map(e => `
        <tr><td>${e.occurred_at}</td><td>${e.event_type}</td><td>${e.agent_id || '-'}</td><td>${e.tool_name || '-'}</td><td>${e.decision || '-'}</td></tr>
      `).join('');
    }
    refresh();
  </script>
</body>
</html>"""
