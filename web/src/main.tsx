import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Layers,
  LayoutDashboard,
  Activity,
  History,
  ShieldAlert,
  Files,
  Network,
  SlidersHorizontal,
  FileText,
  Settings,
  Terminal,
  ChevronRight,
  ChevronLeft,
  Search,
  ArrowDownToLine,
  Radio,
  Lock,
  Folder,
  Play,
  Pause,
  Menu,
} from "lucide-react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import { filter, duration, type Data } from "./model";
import "./style.css";
const pages = [
  "Overview",
  "Live Activity",
  "Agent Sessions",
  "Security Findings",
  "File Changes",
  "Process Explorer",
  "Policies",
  "Reports",
  "Settings",
];
const icons = [
  LayoutDashboard,
  Activity,
  History,
  ShieldAlert,
  Files,
  Network,
  SlidersHorizontal,
  FileText,
  Settings,
];
const colors = ["#4a91ff", "#40d9cd", "#ffbd60", "#ff785d", "#ff486f"];
const time = (t: number) => new Date(t * 1000).toTimeString().slice(0, 8);
const token = location.hash.slice(1) || sessionStorage.getItem("access") || "";
sessionStorage.setItem("access", token);
history.replaceState(null, "", "/");
const get = async (path: string) => {
  const r = await fetch("/api/" + path, {
    headers: { Authorization: "Bearer " + token },
  });
  if (!r.ok) throw Error();
  return r;
};
function App() {
  const [page, setPage] = useState(0),
    [sid, setSid] = useState(""),
    [data, setData] = useState<Data>(),
    [error, setError] = useState(false),
    [online, setOnline] = useState(false),
    [q, search] = useState(""),
    [risk, setRisk] = useState(""),
    [selected, select] = useState(0),
    [playing, play] = useState(false),
    [menu, toggle] = useState(false);
  useEffect(() => {
    let alive = true,
      serial = 0;
    async function load() {
      const n = ++serial;
      try {
        const d = await (
          await get("data?sid=" + encodeURIComponent(sid))
        ).json();
        if (alive && n === serial) {
          setData(d);
          setError(false);
        }
      } catch {
        if (alive) setError(true);
      }
    }
    load();
    let ws: WebSocket | undefined;
    function connect() {
      if (!token.match(/^[a-f0-9]{64}$/)) return;
      ws = new WebSocket("ws://" + location.host + "/live", "runloom." + token);
      ws.onmessage = () => {
        setOnline(true);
        load();
      };
      ws.onclose = () => {
        if (alive) setOnline(false);
      };
    }
    connect();
    const interval = setInterval(() => {
      load();
      if (ws?.readyState === 3) connect();
    }, 5000);
    return () => {
      alive = false;
      clearInterval(interval);
      ws?.close();
    };
  }, [sid]);
  const events = data?.events || [],
    sessions = data?.sessions || [],
    s = sessions.find((x) => x.id === sid) || sessions[0],
    levels = data?.levels || [];
  const files = events.filter((x) => x.source === "Snapshot"),
    findings = events.filter((x) => x.alerts.length),
    processes = events.filter((x) => x.kind === "Process");
  const base =
    page === 3
      ? findings
      : page === 4
        ? files
        : page === 5
          ? events.filter((x) => x.pid)
          : events;
  const rows = filter(base, q, risk);
  if (page !== 1) rows.reverse();
  const current =
      rows.find((x) => x.n === selected) ||
      (page === 0 ? rows.find((x) => x.alerts.length) : undefined) ||
      rows[0],
    index = rows.indexOf(current);
  useEffect(() => {
    if (!playing) return;
    const t = setTimeout(() => {
      if (rows[index + 1]) select(rows[index + 1].n);
      else play(false);
    }, 1000);
    return () => clearTimeout(t);
  }, [playing, index, rows.length]);
  function go(i: number) {
    setPage(i);
    search("");
    setRisk("");
    select(0);
    play(false);
    toggle(false);
  }
  function choose(id: string) {
    setSid(id);
    go(0);
  }
  const color = (r: string) => colors[levels.indexOf(r)];
  const elapsed = s ? (s.end || Date.now() / 1000) - s.start : 0;
  const distribution = levels
    .map((name, i) => ({
      name,
      value: events.filter((x) => x.risk === name).length,
      fill: colors[i],
    }))
    .reverse();
  const bins = Array.from({ length: 16 }, (_, i) => ({
    stamp: time((s?.start || 0) + (elapsed * i) / 16),
    Events: 0,
    Flagged: 0,
  }));
  for (const e of events) {
    const b =
      bins[
        Math.max(
          0,
          Math.min(15, Math.floor(((e.time - s.start) * 16) / (elapsed || 1))),
        )
      ];
    b.Events++;
    if (e.alerts.length) b.Flagged++;
  }
  async function download(fmt: string) {
    try {
      const a = document.createElement("a");
      a.href = URL.createObjectURL(
        await (await get("report/" + s.id + "/" + fmt)).blob(),
      );
      a.download = "runloom-" + s.id + "." + fmt;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 30000);
    } catch {
      setError(true);
    }
  }
  return (
    <div className="layout">
      <aside className={menu ? "open" : ""}>
        <strong>
          <Layers size={27} color="#46e2de" />
          Runloom<span>AUDIT</span>
        </strong>
        {pages.map((name, i) => {
          const Icon = icons[i];
          return (
            <div key={name}>
              {[0, 3, 6].includes(i) && (
                <small>
                  {i === 0 ? "Monitor" : i === 3 ? "Investigate" : "Manage"}
                </small>
              )}
              <button
                className={page === i ? "active" : ""}
                onClick={() => go(i)}
              >
                <Icon size={17} />
                {name}
              </button>
            </div>
          );
        })}
        <footer>
          <Lock size={15} />
          Local only <br />
          <span>v0.1.0</span>
        </footer>
      </aside>
      <main>
        <header>
          <button
            className="mobile"
            aria-label="Toggle menu"
            onClick={() => toggle(!menu)}
          >
            <Menu />
          </button>
          <Folder size={17} />
          Workspace <ChevronRight size={14} />
          <b>{pages[page]}</b>
          <label className="ml-auto">
            <i style={{ background: online ? "#46e2bd" : "orange" }} />
            {online ? "Connected" : "Offline"}
          </label>
        </header>
        <article>
          <div className="flex items-center justify-between flex-wrap gap-3">
            <h1>{pages[page]}</h1>
            {s && (
              <select
                aria-label="Session"
                value={s.id}
                onChange={(e) => choose(e.target.value)}
              >
                {sessions.map((x) => (
                  <option key={x.id} value={x.id}>
                    {x.agent}　/　{x.id}
                  </option>
                ))}
              </select>
            )}
          </div>
          {error ? (
            <section>
              Connection failed. Open the private URL printed by runloom
              dashboard and check that the server is running.
            </section>
          ) : !data ? (
            "Connecting…"
          ) : (
            <>
              <p>
                {sessions.filter((x) => !x.end).length} open sessions　 ·　 API{" "}
                {data.memory} MB RSS　 ·　 {data.cpu}% CPU
              </p>
              {page === 6 || page === 8 ? (
                <section>
                  <h2>{page === 6 ? "Warning policy" : "Local settings"}</h2>
                  <p>
                    Run runloom init and edit policy.yaml in the state
                    directory. Restart the dashboard and launch a new run to
                    apply changes.
                  </p>
                  {Object.entries(data.policy)
                    .filter(([k]) =>
                      page === 8
                        ? k === "retention_days"
                        : k !== "retention_days",
                    )
                    .map(([key, v]) => (
                      <div className="item" key={key}>
                        {key}{" "}
                        <code>
                          {Array.isArray(v) ? v.join("  ") || "None" : v}
                        </code>
                      </div>
                    ))}
                  {page === 8 && (
                    <p>
                      Loopback only · No telemetry · Local time · Read-only
                      dashboard
                    </p>
                  )}
                </section>
              ) : !s ? (
                <section>
                  <h2>Record your first session</h2>
                  <p>Run from a trusted workspace, then return here.</p>
                  <code>runloom monitor -- codex</code>
                  <p>
                    For a synthetic walkthrough run <code>runloom demo</code>.
                  </p>
                </section>
              ) : (
                <>
                  <div className="meta">
                    <Radio size={15} />
                    {s.end ? "Finished · exit " + s.exit : "Open"}　
                    {new Date(s.start * 1000).toLocaleDateString()}　
                    {time(s.start)} – {s.end ? time(s.end) : "now"}　
                    {elapsed >= 0 && duration(elapsed)}
                  </div>
                  {data.truncated && (
                    <p>
                      Latest 2,000 events shown. Download a report for the full
                      session.
                    </p>
                  )}
                  {page === 0 && (
                    <>
                      <div className="metrics">
                        {[
                          events.length,
                          events.filter((x) => x.kind === "Command").length,
                          files.length,
                          findings.length,
                        ].map((v, i) => {
                          const Icon = [Activity, Terminal, Files, ShieldAlert][
                            i
                          ];
                          return (
                            <button
                              key={i}
                              onClick={() => {
                                go([1, 1, 4, 3][i]);
                                if (i === 1) search("Command");
                              }}
                            >
                              <Icon
                                color={
                                  [colors[1], colors[0], "#ab93ff", colors[2]][
                                    i
                                  ]
                                }
                                size={20}
                              />
                              {
                                [
                                  "Events",
                                  "Commands",
                                  s.agent === "Inventory"
                                    ? "Inventory"
                                    : "File changes",
                                  "Flagged events",
                                ][i]
                              }
                              <strong>{v}</strong>
                            </button>
                          );
                        })}
                      </div>
                      <div className="charts">
                        <section>
                          <h2>
                            Session activity{" "}
                            <span>
                              ● Events　 <em>● Flagged</em>
                            </span>
                          </h2>
                          <ResponsiveContainer width="100%" height={175}>
                            <AreaChart
                              data={bins}
                              margin={{ right: 16, top: 13 }}
                            >
                              <defs>
                                <linearGradient
                                  id="fill"
                                  x1="0"
                                  y1="0"
                                  x2="0"
                                  y2="1"
                                >
                                  <stop stopColor="#2dd4df" stopOpacity=".42" />
                                  <stop
                                    offset="1"
                                    stopColor="#2dd4df"
                                    stopOpacity=".01"
                                  />
                                </linearGradient>
                              </defs>
                              <CartesianGrid
                                vertical={false}
                                stroke="#253448"
                                strokeDasharray="3 5"
                              />
                              <XAxis
                                dataKey="stamp"
                                tickLine={false}
                                axisLine={false}
                                minTickGap={24}
                                fontSize={10}
                                stroke="#94a9bf"
                              />
                              <YAxis
                                width={24}
                                allowDecimals={false}
                                axisLine={false}
                                tickLine={false}
                                stroke="#94a9bf"
                                fontSize={11}
                              />
                              <Tooltip
                                contentStyle={{
                                  background: "#111e30",
                                  border: "1px solid #304054",
                                }}
                              />
                              <Area
                                isAnimationActive={false}
                                type="monotone"
                                dataKey="Events"
                                stroke="#47dbe2"
                                strokeWidth={2}
                                fill="url(#fill)"
                              />
                              <Area
                                isAnimationActive={false}
                                type="monotone"
                                dataKey="Flagged"
                                stroke="#ffae52"
                                strokeWidth={2}
                                fill="transparent"
                              />
                            </AreaChart>
                          </ResponsiveContainer>
                        </section>
                        <section>
                          <h2>Risk distribution</h2>
                          <div className="donut">
                            <div>
                              <PieChart width={142} height={154}>
                                <Pie
                                  data={distribution}
                                  dataKey="value"
                                  innerRadius={49}
                                  outerRadius={62}
                                  paddingAngle={3}
                                  stroke="none"
                                  isAnimationActive={false}
                                >
                                  {distribution.map((x) => (
                                    <Cell key={x.name} fill={x.fill} />
                                  ))}
                                </Pie>
                              </PieChart>
                              <b>
                                {events.length}
                                <small>events</small>
                              </b>
                            </div>
                            <div>
                              {distribution.map((x) => (
                                <button
                                  key={x.name}
                                  onClick={() => {
                                    go(1);
                                    setRisk(x.name);
                                  }}
                                >
                                  <i style={{ background: x.fill }} />
                                  {x.name}
                                  <b>{x.value}</b>
                                </button>
                              ))}
                            </div>
                          </div>
                        </section>
                      </div>
                    </>
                  )}
                  {page === 2 ? (
                    <section>
                      <h2>Recorded sessions</h2>
                      {sessions.map((x) => (
                        <button
                          className="item"
                          key={x.id}
                          onClick={() => choose(x.id)}
                        >
                          {x.agent} · {x.id}　
                          {new Date(x.start * 1000).toLocaleString()}　
                          {x.end ? duration(x.end - x.start) : "Open"}
                          <ChevronRight />
                        </button>
                      ))}
                    </section>
                  ) : page === 7 ? (
                    <section>
                      <h2>Export session</h2>
                      <p>
                        Includes all recorded events and findings. Review paths
                        and IP addresses before sharing.
                      </p>
                      {["json", "md", "html"].map((f) => (
                        <button
                          key={f}
                          className="item"
                          onClick={() => download(f)}
                        >
                          {f.toUpperCase()}
                          <ArrowDownToLine size={18} />
                        </button>
                      ))}
                    </section>
                  ) : (
                    <>
                      {page === 5 && (
                        <section>
                          <h2>Process relationships</h2>
                          {processes.map((e) => (
                            <button
                              className="item"
                              key={e.n}
                              onClick={() => select(e.n)}
                            >
                              {e.parent
                                ? (processes.find((x) => x.pid === e.parent)
                                    ?.value || "Parent") +
                                  " #" +
                                  e.parent +
                                  " → "
                                : "Root · "}
                              {e.value} #{e.pid}
                            </button>
                          ))}
                        </section>
                      )}
                      {page === 4 && (
                        <p>
                          Net snapshot changes only. Hunk ranges omit content.
                          Inventory sessions list scanned paths.
                        </p>
                      )}
                      <div className="split">
                        <section className="list">
                          <h2>
                            {
                              [
                                "Recent activity",
                                "Session replay",
                                "",
                                "Flagged events",
                                "Snapshot",
                                "Process activity",
                              ][page]
                            }
                            {page === 0 ? (
                              <button onClick={() => go(1)}>
                                Replay <ChevronRight size={15} />
                              </button>
                            ) : (
                              <span>{rows.length} events</span>
                            )}
                          </h2>
                          <div className="controls">
                            <label>
                              <Search size={16} />
                              <input
                                placeholder="Search events"
                                value={q}
                                onChange={(e) => search(e.target.value)}
                              />
                            </label>
                            <select
                              aria-label="Risk"
                              value={risk}
                              onChange={(e) => setRisk(e.target.value)}
                            >
                              <option value="">All risks</option>
                              {levels.map((x) => (
                                <option key={x}>{x}</option>
                              ))}
                            </select>
                          </div>
                          {page === 1 && current && (
                            <div className="controls">
                              <button
                                aria-label="Previous"
                                disabled={!index}
                                onClick={() => select(rows[index - 1].n)}
                              >
                                <ChevronLeft />
                              </button>
                              <button
                                aria-label="Play or pause"
                                onClick={() => {
                                  if (index === rows.length - 1)
                                    select(rows[0].n);
                                  play(!playing);
                                }}
                              >
                                {playing ? <Pause /> : <Play />}
                              </button>
                              <button
                                aria-label="Next"
                                disabled={!rows[index + 1]}
                                onClick={() => select(rows[index + 1].n)}
                              >
                                <ChevronRight />
                              </button>
                              <input
                                aria-label="Replay position"
                                type="range"
                                min={0}
                                max={rows.length - 1}
                                value={index}
                                onChange={(e) =>
                                  select(rows[+e.target.value].n)
                                }
                              />
                            </div>
                          )}
                          <div className="scroll">
                            {rows.map((e) => {
                              const Icon =
                                e.kind === "Command"
                                  ? Terminal
                                  : e.pid
                                    ? Network
                                    : Files;
                              return (
                                <button
                                  ref={(el) => {
                                    if (
                                      el &&
                                      page === 1 &&
                                      current === e &&
                                      selected &&
                                      el.parentElement &&
                                      (el.offsetTop <
                                        el.parentElement.scrollTop ||
                                        el.offsetTop >
                                          el.parentElement.scrollTop +
                                            el.parentElement.clientHeight -
                                            45)
                                    )
                                      el.scrollIntoView({ block: "nearest" });
                                  }}
                                  className={
                                    "row " + (current === e ? "picked" : "")
                                  }
                                  key={e.n}
                                  onClick={() => {
                                    select(e.n);
                                    play(false);
                                  }}
                                >
                                  <time>{time(e.time)}</time>
                                  <Icon size={15} />
                                  <b>{e.kind}</b>
                                  <code>{e.value}</code>
                                  <span style={{ color: color(e.risk) }}>
                                    {e.risk === "Informational"
                                      ? "Info"
                                      : e.risk}
                                  </span>
                                </button>
                              );
                            })}
                            {!rows.length && (
                              <p>
                                No matching activity for this session and
                                filter.
                              </p>
                            )}
                          </div>
                        </section>
                        <section className="inspect">
                          <h2>
                            Event details{" "}
                            <span>{current && "#" + current.n}</span>
                          </h2>
                          {current ? (
                            <>
                              <code>{current.value}</code>
                              <p>
                                {current.kind} · {current.source} ·{" "}
                                {time(current.time)}{" "}
                                {current.pid ? " · PID " + current.pid : ""}
                              </p>
                              {current.detail}
                              <p>
                                {current.source === "Watcher" ||
                                current.source === "Snapshot"
                                  ? "Observed path · actor unknown"
                                  : "Recorded metadata"}
                                {current.warn ? " · Meets threshold" : ""}
                              </p>
                              {current.alerts.map((a) => (
                                <div className="alert" key={a.title}>
                                  <b style={{ color: color(a.risk) }}>
                                    {a.risk} · {a.title}
                                  </b>
                                  <p>{a.why}</p>
                                  <b>Recommended action</b>
                                  <p>{a.fix}</p>
                                  <b>Detection limit</b>
                                  <p>{a.limit}</p>
                                </div>
                              ))}
                              {!current.alerts.length && (
                                <p>
                                  No matching rule. This does not guarantee
                                  safety.
                                </p>
                              )}
                            </>
                          ) : (
                            <p>Select an event to inspect evidence.</p>
                          )}
                        </section>
                      </div>
                      <p>
                        Coverage　·　
                        {Array.from(new Set(events.map((e) => e.source))).join(
                          " / ",
                        )}
                        　·　{events.filter((e) => e.kind === "Gap").length}{" "}
                        reported gaps. Sampling can miss brief processes and
                        sockets.
                      </p>
                    </>
                  )}
                </>
              )}
            </>
          )}
        </article>
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
