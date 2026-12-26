const FLOW = ["PLACED", "ACCEPTED", "READY", "PICKED_UP", "DELIVERED"];
const $ = (id) => document.getElementById(id);

let es = null;

function setConn(state, msg) {
  const pill = $("conn-pill");
  pill.className = `conn-pill ${state}`;
  pill.textContent = state === "live" ? "Live" : state === "error" ? "Error" : "Idle";
  $("conn-msg").textContent = msg;
}

function formatEta(seconds) {
  if (seconds == null) return "—";
  if (seconds < 60) return `${seconds}s`;
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return s ? `${m}m ${s}s` : `${m}m`;
}

function renderOrder(d) {
  $("summary").hidden = false;
  $("order-title").textContent = `#${d.id}`;

  const paid = $("paid-badge");
  paid.textContent = d.paid ? "Paid" : "Unpaid";
  paid.className = `pill ${d.paid ? "ok" : "muted"}`;

  const status = $("status-badge");
  status.textContent = d.status;
  status.className = `pill ${d.status === "DELIVERED" ? "ok" : "accent"}`;

  const idx = FLOW.indexOf(d.status);
  document.querySelectorAll("#stepper .step").forEach((el, i) => {
    el.classList.remove("done", "active");
    if (d.status === "CANCELLED") return;
    if (i < idx || d.status === "DELIVERED") el.classList.add("done");
    else if (i === idx) el.classList.add("active");
  });

  $("m-eta").textContent = formatEta(d.eta_seconds);
  $("m-total").textContent = d.total != null ? `₹${d.total}` : "—";
  $("m-rider").textContent = d.rider_id ? `Rider #${d.rider_id}` : "Unassigned";
  $("m-coords").textContent = d.rider_location
    ? `${d.rider_location.lat.toFixed(4)}, ${d.rider_location.lng.toFixed(4)}`
    : "—";

  $("out").textContent = JSON.stringify(d, null, 2);
}

function disconnect() {
  if (es) {
    es.close();
    es = null;
  }
  $("stop").hidden = true;
  setConn("idle", "Disconnected.");
}

function connect(oid, token) {
  if (es) es.close();
  setConn("idle", `Connecting to order #${oid}…`);
  $("stop").hidden = false;

  es = new EventSource(`/api/orders/${encodeURIComponent(oid)}/track?token=${encodeURIComponent(token)}`);
  es.onopen = () => setConn("live", `Streaming live updates for order #${oid}.`);
  es.onmessage = (e) => {
    try {
      renderOrder(JSON.parse(e.data));
      setConn("live", `Streaming live updates for order #${oid}.`);
    } catch {
      $("out").textContent = e.data;
    }
  };
  es.onerror = () => {
    setConn("error", "Connection failed or closed. Verify order ID and customer token.");
  };
}

$("track-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const oid = $("id").value.trim();
  const token = $("tk").value.trim();
  if (!oid || !token) {
    setConn("error", "Both Order ID and Customer Token are required.");
    return;
  }
  connect(oid, token);
});

$("stop").addEventListener("click", disconnect);
