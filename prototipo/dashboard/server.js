const express = require("express");
const fs = require("fs");
const path = require("path");
const { spawn } = require("child_process");
const { DatabaseSync } = require("node:sqlite");

const app = express();
const PORT = Number(process.env.PORT) || 4000;

const ROOT_DIR = path.resolve(__dirname, "..");
const CSV_PATH = path.join(ROOT_DIR, "resultados_30docker_100conexiones.csv");
const DB_PATH = path.join(__dirname, "vpn_metrics.db");
const ASKPASS_PATH = path.join(__dirname, "askpass.bat");
const VM_HOST = "labuser@192.168.1.110";
const REMOTE_SCRIPT = "/home/labuser/docker_vpn/docker_30_clientes.py";
const REMOTE_CSV = "/home/labuser/resultados_30docker_100conexiones.csv";

const ALLOWED_VPNS = new Set(["all", "wireguard", "openvpn", "ipsec"]);
const PROTOCOLS = ["WireGuard", "OpenVPN", "IPsec"];

app.use(express.json());
app.use(express.static(path.join(__dirname, "public")));

const sseClients = new Set();
let runState = {
  running: false,
  vpn: null,
  rounds: 0,
  duration: 0,
  startedAt: null,
  logs: [],
  child: null,
};

function sshEnv() {
  return {
    ...process.env,
    SSH_ASKPASS: ASKPASS_PATH,
    SSH_ASKPASS_REQUIRE: "force",
    DISPLAY: "1",
  };
}

function broadcast(event) {
  const payload = `data: ${JSON.stringify(event)}\n\n`;
  for (const res of sseClients) {
    res.write(payload);
  }
}

function pushLog(line) {
  const clean = line.trimEnd();
  if (!clean) return;
  runState.logs.push(clean);
  if (runState.logs.length > 200) runState.logs.shift();
  broadcast({ type: "log", line: clean });
}

function mean(nums) {
  return nums.length ? nums.reduce((a, b) => a + b, 0) / nums.length : 0;
}

const db = new DatabaseSync(DB_PATH);
db.exec(`
  CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL,
    vpn TEXT NOT NULL,
    rounds INTEGER NOT NULL,
    duration REAL NOT NULL,
    conns INTEGER NOT NULL,
    total_rows INTEGER NOT NULL
  );
  CREATE TABLE IF NOT EXISTS measurements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL,
    ronda INTEGER NOT NULL,
    cliente TEXT NOT NULL,
    conn_id INTEGER NOT NULL,
    vpn TEXT NOT NULL,
    bytes INTEGER NOT NULL,
    active_ms REAL NOT NULL,
    mbps REAL NOT NULL,
    http_code TEXT NOT NULL,
    lat_ms REAL NOT NULL,
    jit_ms REAL NOT NULL,
    loss_pct REAL NOT NULL,
    cpu_pct REAL NOT NULL,
    ram_pct REAL NOT NULL,
    agg_mbps REAL NOT NULL,
    FOREIGN KEY(run_id) REFERENCES runs(id)
  );
  CREATE INDEX IF NOT EXISTS idx_meas_run ON measurements(run_id);
`);

function readCsvRows() {
  if (!fs.existsSync(CSV_PATH)) return [];
  const raw = fs.readFileSync(CSV_PATH, "utf8").trim();
  if (!raw) return [];
  const lines = raw.split(/\r?\n/);
  const headers = lines[0].split(",");
  const idx = Object.fromEntries(headers.map((h, i) => [h.trim(), i]));
  const hasMbps = idx["Throughput (Mbps)"] !== undefined;
  const hasAggMbps = idx["Throughput Agregado enp0s8 (Mbps)"] !== undefined;
  const rows = [];
  for (let i = 1; i < lines.length; i++) {
    if (!lines[i].trim()) continue;
    const cols = lines[i].split(",");
    const rawInd = Number(cols[hasMbps ? idx["Throughput (Mbps)"] : idx["Throughput (kbps)"]]);
    const rawAgg = Number(cols[hasAggMbps ? idx["Throughput Agregado enp0s8 (Mbps)"] : idx["Throughput Agregado enp0s8 (kbps)"]]);
    const mbps = hasMbps ? rawInd : rawInd / 1000;
    const aggMbps = hasAggMbps ? rawAgg : rawAgg / 1000;
    rows.push({
      ronda: Number(cols[idx["Ronda"]]),
      cliente: cols[idx["Cliente Docker"]],
      connId: Number(cols[idx["N.° Conexión Global"]]),
      vpn: cols[idx["Protocolo VPN"]],
      bytes: Number(cols[idx["Bytes Transferidos"]]),
      activeMs: Number(cols[idx["Tiempo Activo HTTP (ms)"]]),
      kbps: mbps * 1000,
      mbps,
      httpCode: cols[idx["Código HTTP"]],
      latMs: Number(cols[idx["Latencia Túnel (ms)"]]),
      jitMs: Number(cols[idx["Jitter (ms)"]]),
      lossPct: Number(cols[idx["Pérdida de paquetes (%)"]]),
      cpuPct: Number(cols[idx["CPU Servidor (%)"]]),
      ramPct: Number(cols[idx["RAM Servidor (%)"]]),
      aggKbps: aggMbps * 1000,
      aggMbps,
    });
  }
  return rows;
}

function saveCsvToSqlite(existingRunId, meta) {
  const rows = readCsvRows();
  if (!rows.length) return existingRunId || null;

  let runId = existingRunId;
  db.exec("BEGIN");
  try {
    if (!runId) {
      const info = db.prepare(
        "INSERT INTO runs (started_at, vpn, rounds, duration, conns, total_rows) VALUES (?, ?, ?, ?, ?, ?)"
      ).run(
        meta.startedAt || new Date().toISOString(),
        meta.vpn || "all",
        meta.rounds || 1,
        meta.duration || 15,
        meta.conns || 100,
        rows.length
      );
      runId = Number(info.lastInsertRowid);
    } else {
      db.prepare("DELETE FROM measurements WHERE run_id = ?").run(runId);
      db.prepare("UPDATE runs SET total_rows = ? WHERE id = ?").run(rows.length, runId);
    }

    const ins = db.prepare(
      `INSERT INTO measurements
       (run_id, ronda, cliente, conn_id, vpn, bytes, active_ms, mbps, http_code, lat_ms, jit_ms, loss_pct, cpu_pct, ram_pct, agg_mbps)
       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`
    );
    for (const r of rows) {
      ins.run(
        runId, r.ronda, r.cliente, r.connId, r.vpn, r.bytes,
        r.activeMs, r.mbps, r.httpCode, r.latMs, r.jitMs, r.lossPct,
        r.cpuPct, r.ramPct, r.aggMbps
      );
    }
    db.exec("COMMIT");
    return runId;
  } catch (e) {
    db.exec("ROLLBACK");
    throw e;
  }
}

if (db.prepare("SELECT COUNT(*) AS c FROM runs").get().c === 0 && fs.existsSync(CSV_PATH)) {
  const rows0 = readCsvRows();
  if (rows0.length > 0) {
    const maxR = Math.max(...rows0.map((r) => r.ronda));
    saveCsvToSqlite(null, {
      startedAt: fs.statSync(CSV_PATH).mtime.toISOString(),
      vpn: "all",
      rounds: maxR,
      duration: 10,
      conns: 100,
    });
  }
}

function getAnalyticsFromDb(requestedRunId) {
  const run = requestedRunId
    ? db.prepare("SELECT * FROM runs WHERE id = ?").get(Number(requestedRunId))
    : db.prepare("SELECT * FROM runs ORDER BY id DESC LIMIT 1").get();

  if (!run) {
    return { exists: false, totalRows: 0, summary: {}, clients: {}, rounds: {}, winner: null };
  }

  const dbRows = db.prepare("SELECT * FROM measurements WHERE run_id = ? ORDER BY id ASC").all(run.id);
  const rows = dbRows.map((r) => ({
    ronda: r.ronda,
    cliente: r.cliente,
    connId: r.conn_id,
    vpn: r.vpn,
    bytes: r.bytes,
    activeMs: r.active_ms,
    kbps: r.mbps * 1000,
    httpCode: r.http_code,
    latMs: r.lat_ms,
    jitMs: r.jit_ms,
    lossPct: r.loss_pct,
    cpuPct: r.cpu_pct,
    ramPct: r.ram_pct,
    aggKbps: r.agg_mbps * 1000,
  }));

  const res = buildAnalytics(rows, run.started_at);
  res.runId = run.id;
  return res;
}

function buildAnalytics(rows, updatedAt) {

  const summary = {};
  const clients = {};
  const rounds = {};

  for (const proto of PROTOCOLS) {
    const prows = rows.filter((r) => r.vpn === proto);
    const okRows = prows.filter((r) => r.httpCode === "200");

    const byRound = new Map();
    const byClient = new Map();
    for (const r of prows) {
      if (!byRound.has(r.ronda)) byRound.set(r.ronda, []);
      byRound.get(r.ronda).push(r);

      if (!byClient.has(r.cliente)) byClient.set(r.cliente, []);
      byClient.get(r.cliente).push(r);
    }

    const roundList = [...byRound.entries()]
      .sort((a, b) => a[0] - b[0])
      .map(([ronda, rrows]) => {
        const rok = rrows.filter((x) => x.httpCode === "200");
        return {
          ronda,
          okCount: rok.length,
          totalCount: rrows.length,
          meanKbps: Number(mean(rok.map((x) => x.kbps)).toFixed(2)),
          meanMbps: Number((mean(rok.map((x) => x.kbps)) / 1000).toFixed(2)),
          aggKbps: rrows[0].aggKbps,
          aggMbps: Number((rrows[0].aggKbps / 1000).toFixed(2)),
          latMs: rrows[0].latMs,
          jitMs: rrows[0].jitMs,
          lossPct: rrows[0].lossPct,
          cpuPct: rrows[0].cpuPct,
          ramPct: rrows[0].ramPct,
        };
      });

    const clientList = [];
    for (let i = 1; i <= 30; i++) {
      const name = `vpn-c${String(i).padStart(2, "0")}`;
      const crows = byClient.get(name) || [];
      const cok = crows.filter((x) => x.httpCode === "200");
      const errors = [...new Set(crows.filter((x) => x.httpCode !== "200").map((x) => x.httpCode))];
      clientList.push({
        cliente: name,
        okCount: cok.length,
        totalCount: crows.length,
        successPct: crows.length ? Number(((cok.length / crows.length) * 100).toFixed(1)) : 0,
        meanKbps: Number(mean(cok.map((x) => x.kbps)).toFixed(2)),
        meanMbps: Number((mean(cok.map((x) => x.kbps)) / 1000).toFixed(2)),
        totalMiB: Number((crows.reduce((s, x) => s + x.bytes, 0) / (1024 * 1024)).toFixed(2)),
        errors,
      });
    }

    summary[proto] = {
      totalConns: prows.length,
      okConns: okRows.length,
      successPct: prows.length ? Number(((okRows.length / prows.length) * 100).toFixed(1)) : 0,
      totalMiB: Number((prows.reduce((s, x) => s + x.bytes, 0) / (1024 * 1024)).toFixed(2)),
      meanIndKbps: Number(mean(okRows.map((x) => x.kbps)).toFixed(2)),
      meanIndMbps: Number((mean(okRows.map((x) => x.kbps)) / 1000).toFixed(2)),
      meanAggKbps: Number(mean(roundList.map((x) => x.aggKbps)).toFixed(2)),
      meanAggMbps: Number((mean(roundList.map((x) => x.aggKbps)) / 1000).toFixed(2)),
      meanLatMs: Number(mean(roundList.map((x) => x.latMs)).toFixed(3)),
      meanJitMs: Number(mean(roundList.map((x) => x.jitMs)).toFixed(3)),
      meanLossPct: Number(mean(roundList.map((x) => x.lossPct)).toFixed(2)),
      meanCpuPct: Number(mean(roundList.map((x) => x.cpuPct)).toFixed(2)),
      meanRamPct: Number(mean(roundList.map((x) => x.ramPct)).toFixed(2)),
    };
    clients[proto] = clientList;
    rounds[proto] = roundList;
  }

  const activeProtos = PROTOCOLS.filter((p) => summary[p].totalConns > 0);
  let winner = null;
  if (activeProtos.length > 0) {
    const maxMbps = Math.max(...activeProtos.map((p) => summary[p].meanIndMbps), 0.01);
    const minLat = Math.min(...activeProtos.map((p) => summary[p].meanLatMs || 999999));
    const scored = activeProtos.map((p) => {
      const s = summary[p];
      const latScore = s.meanLatMs > 0 ? minLat / s.meanLatMs : 1;
      const cpuScore = 1 - Math.min(s.meanCpuPct, 100) / 100;
      const score =
        (s.successPct / 100) * 40 +
        (s.meanIndMbps / maxMbps) * 35 +
        latScore * 15 +
        cpuScore * 10;
      return { proto: p, score: Number(score.toFixed(1)) };
    }).sort((a, b) => b.score - a.score);

    const bestThroughput = [...activeProtos].sort((a, b) => summary[b].meanIndMbps - summary[a].meanIndMbps)[0];
    const bestLatency = [...activeProtos].sort((a, b) => summary[a].meanLatMs - summary[b].meanLatMs)[0];
    const bestSuccess = [...activeProtos].sort((a, b) => summary[b].successPct - summary[a].successPct)[0];
    const bestCpu = [...activeProtos].sort((a, b) => summary[a].meanCpuPct - summary[b].meanCpuPct)[0];

    winner = {
      overall: scored[0].proto,
      ranking: scored,
      bestThroughput,
      bestLatency,
      bestSuccess,
      bestCpu,
    };
  }

  return {
    exists: true,
    totalRows: rows.length,
    updatedAt: updatedAt || new Date().toISOString(),
    summary,
    clients,
    rounds,
    winner,
  };
}

function syncCsvFromVm() {
  return new Promise((resolve) => {
    const scp = spawn(
      "scp",
      ["-o", "StrictHostKeyChecking=no", `${VM_HOST}:${REMOTE_CSV}`, CSV_PATH],
      { env: sshEnv() }
    );
    scp.on("close", (code) => resolve(code === 0));
    scp.on("error", () => resolve(false));
  });
}

let netStream = { child: null, active: false, prev: null, prevClients: {} };

function startNetTelemetry() {
  if (netStream.child) return;
  const cmd =
    "while true; do " +
    "cat /sys/class/net/enp0s8/statistics/rx_bytes " +
    "/sys/class/net/enp0s8/statistics/tx_bytes " +
    "/sys/class/net/enp0s8/statistics/rx_packets " +
    "/sys/class/net/enp0s8/statistics/tx_packets; " +
    "echo '===CLIENTS==='; " +
    "for line in $(docker inspect -f '{{.Name}}:{{.State.Pid}}' $(docker ps -q --filter 'name=^vpn-c') 2>/dev/null); do " +
    "n=${line%%:*}; n=${n#/}; p=${line#*:}; " +
    "[ -n \"$p\" ] && [ \"$p\" -gt 0 ] 2>/dev/null && awk -v n=\"$n\" '/eth0:/{print n, $2, $10}' \"/proc/$p/net/dev\" 2>/dev/null; " +
    "done; echo '---'; sleep 1.5; done";
  const child = spawn(
    "ssh",
    ["-o", "StrictHostKeyChecking=no", "-o", "ConnectTimeout=6", "-o", "ServerAliveInterval=10", VM_HOST, cmd],
    { env: sshEnv() }
  );
  netStream = { child, active: true, prev: null, prevClients: {} };
  broadcast({ type: "telemetry_status", active: true });

  let buf = "";
  child.stdout.on("data", (chunk) => {
    buf += chunk.toString();
    const blocks = buf.split(/---\r?\n/);
    buf = blocks.pop();
    for (const blk of blocks) {
      const [headPart, clientsPart = ""] = blk.split("===CLIENTS===");
      const nums = headPart.trim().split(/\s+/).map(Number);
      if (nums.length < 4 || nums.some(Number.isNaN)) continue;
      const now = Date.now();
      const [rxB, txB, rxP, txP] = nums;
      if (netStream.prev) {
        const dt = (now - netStream.prev.now) / 1000;
        if (dt > 0.1) {
          const rxMbps = Number((((rxB - netStream.prev.rxB) * 8) / (dt * 1e6)).toFixed(2));
          const txMbps = Number((((txB - netStream.prev.txB) * 8) / (dt * 1e6)).toFixed(2));
          const rxPps = Math.max(0, Math.round((rxP - netStream.prev.rxP) / dt));
          const txPps = Math.max(0, Math.round((txP - netStream.prev.txP) / dt));
          const timeLabel = new Date(now).toLocaleTimeString("es-PE", { hour12: false });
          broadcast({
            type: "net",
            timeLabel,
            rxMbps: Math.max(0, rxMbps),
            txMbps: Math.max(0, txMbps),
            rxPps,
            txPps,
          });
        }
      }
      netStream.prev = { now, rxB, txB, rxP, txP };

      const nextClients = {};
      const liveList = [];
      for (const clLine of clientsPart.trim().split(/\r?\n/)) {
        const parts = clLine.trim().split(/\s+/);
        if (parts.length !== 3) continue;
        const cname = parts[0];
        const crx = Number(parts[1]);
        const ctx = Number(parts[2]);
        if (Number.isNaN(crx) || Number.isNaN(ctx)) continue;
        nextClients[cname] = { now, crx, ctx };
        const prevC = netStream.prevClients[cname];
        if (prevC) {
          const cdt = (now - prevC.now) / 1000;
          if (cdt > 0.1) {
            liveList.push({
              name: cname,
              rxMbps: Math.max(0, Number((((crx - prevC.crx) * 8) / (cdt * 1e6)).toFixed(2))),
              txMbps: Math.max(0, Number((((ctx - prevC.ctx) * 8) / (cdt * 1e6)).toFixed(2))),
            });
          }
        }
      }
      netStream.prevClients = nextClients;
      liveList.sort((a, b) => a.name.localeCompare(b.name));
      broadcast({ type: "clients_net", clients: liveList });
    }
  });

  child.on("close", () => {
    netStream = { child: null, active: false, prev: null, prevClients: {} };
    broadcast({ type: "telemetry_status", active: false });
  });
}

function stopNetTelemetry() {
  if (netStream.child) {
    netStream.child.kill();
    netStream = { child: null, active: false, prev: null, prevClients: {} };
    broadcast({ type: "telemetry_status", active: false });
  }
}

app.get("/api/runs", (_req, res) => {
  res.json({ runs: db.prepare("SELECT * FROM runs ORDER BY id DESC").all() });
});

app.get("/api/results", (req, res) => {
  try {
    res.json(getAnalyticsFromDb(req.query.runId));
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.get("/api/raw", (req, res) => {
  try {
    const run = req.query.runId
      ? db.prepare("SELECT id FROM runs WHERE id = ?").get(Number(req.query.runId))
      : db.prepare("SELECT id FROM runs ORDER BY id DESC LIMIT 1").get();
    if (!run) return res.json({ total: 0, rows: [] });
    const vpn = String(req.query.vpn || "all");
    const limit = Math.max(1, Math.min(500, Number(req.query.limit) || 100));
    const offset = Math.max(0, Number(req.query.offset) || 0);
    const where = vpn !== "all" ? "WHERE run_id = ? AND vpn = ?" : "WHERE run_id = ?";
    const params = vpn !== "all" ? [run.id, vpn] : [run.id];
    const total = db.prepare(`SELECT COUNT(*) AS c FROM measurements ${where}`).get(...params).c;
    const rows = db.prepare(`SELECT * FROM measurements ${where} ORDER BY id ASC LIMIT ? OFFSET ?`).all(...params, limit, offset);
    res.json({ runId: run.id, total, rows });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.get("/api/status", (_req, res) => {
  res.json({
    running: runState.running,
    vpn: runState.vpn,
    rounds: runState.rounds,
    duration: runState.duration,
    startedAt: runState.startedAt,
    logs: runState.logs,
  });
});

app.get("/api/events", (req, res) => {
  while (sseClients.size >= 2) {
    const oldest = sseClients.values().next().value;
    sseClients.delete(oldest);
    try { oldest.end(); } catch (_e) {}
  }
  res.setHeader("Content-Type", "text/event-stream");
  res.setHeader("Cache-Control", "no-cache");
  res.setHeader("Connection", "keep-alive");
  res.flushHeaders();
  sseClients.add(res);
  res.write(`data: ${JSON.stringify({ type: "telemetry_status", active: netStream.active })}\n\n`);
  if (!netStream.child) startNetTelemetry();
  req.on("close", () => {
    sseClients.delete(res);
    if (sseClients.size === 0) stopNetTelemetry();
  });
});

app.post("/api/telemetry/start", (_req, res) => {
  startNetTelemetry();
  res.json({ ok: true, active: true });
});

app.post("/api/telemetry/stop", (_req, res) => {
  stopNetTelemetry();
  res.json({ ok: true, active: false });
});

app.post("/api/run", (req, res) => {
  if (runState.running) {
    return res.status(409).json({ error: "Ya hay una prueba en ejecución." });
  }

  const vpn = String(req.body?.vpn || "all").toLowerCase();
  const rounds = Math.max(1, Math.min(20, Number(req.body?.rounds) || 10));
  const duration = Math.max(5, Math.min(60, Number(req.body?.duration) || 15));
  const conns = Math.max(1, Math.min(200, Number(req.body?.conns) || 100));

  if (!ALLOWED_VPNS.has(vpn)) {
    return res.status(400).json({ error: "VPN inválida." });
  }

  const remoteCmd = `python3 ${REMOTE_SCRIPT} --vpn ${vpn} --rondas ${rounds} --duracion ${duration} --conns ${conns}`;
  const child = spawn(
    "ssh",
    [
      "-o", "StrictHostKeyChecking=no",
      "-o", "ConnectTimeout=10",
      "-o", "ServerAliveInterval=30",
      VM_HOST,
      remoteCmd,
    ],
    { env: sshEnv() }
  );

  const startedAt = new Date().toISOString();
  runState = {
    running: true,
    vpn,
    rounds,
    duration,
    conns,
    startedAt,
    runId: null,
    logs: [],
    child,
  };

  broadcast({ type: "started", vpn, rounds, duration, startedAt: runState.startedAt });
  pushLog(`>>> Iniciando prueba: VPN=${vpn}, rondas=${rounds}, duracion=${duration}s, conns/cliente=${conns}`);

  let bufOut = "";
  let syncingRound = false;
  child.stdout.on("data", (chunk) => {
    bufOut += chunk.toString();
    const parts = bufOut.split(/\r?\n/);
    bufOut = parts.pop();
    parts.forEach(pushLog);
    if (!syncingRound && parts.some((l) => l.includes("[30 Docker |"))) {
      syncingRound = true;
      syncCsvFromVm().then((ok) => {
        syncingRound = false;
        if (ok) {
          runState.runId = saveCsvToSqlite(runState.runId, { startedAt, vpn, rounds, duration, conns });
          broadcast({ type: "round_done", runId: runState.runId });
        }
      });
    }
  });

  child.stderr.on("data", (chunk) => {
    chunk.toString().split(/\r?\n/).forEach((l) => {
      if (l.trim()) pushLog(`[stderr] ${l}`);
    });
  });

  child.on("close", async (code) => {
    if (bufOut.trim()) pushLog(bufOut);
    pushLog(code === 0 ? ">>> Prueba finalizada. Guardando en SQLite y CSV..." : `>>> Proceso terminó con código ${code}.`);
    const synced = code === 0 ? await syncCsvFromVm() : false;
    if (synced) {
      runState.runId = saveCsvToSqlite(runState.runId, { startedAt, vpn, rounds, duration, conns });
      pushLog(`>>> Guardado en SQLite (Corrida #${runState.runId}) y CSV actualizado.`);
    }
    runState.running = false;
    runState.child = null;
    broadcast({ type: "done", code, synced, runId: runState.runId });
  });

  res.json({ ok: true, vpn, rounds, duration });
});

app.post("/api/stop", (_req, res) => {
  if (!runState.running || !runState.child) {
    return res.json({ ok: true, stopped: false });
  }
  runState.child.kill();
  const cleanup = spawn(
    "ssh",
    [
      "-o", "StrictHostKeyChecking=no",
      "-o", "ConnectTimeout=8",
      VM_HOST,
      "pkill -f docker_30_clientes.py || true; docker rm -f $(docker ps -aq) 2>/dev/null || true",
    ],
    { env: sshEnv() }
  );
  cleanup.on("close", () => {
    pushLog(">>> Prueba detenida manualmente y contenedores limpiados.");
    runState.running = false;
    runState.child = null;
    broadcast({ type: "done", code: -1, synced: false });
  });
  res.json({ ok: true, stopped: true });
});

app.listen(PORT, () => {
  console.log(`Dashboard VPN listo en http://localhost:${PORT}`);
});
