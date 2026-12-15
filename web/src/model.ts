export type Session = {
  id: string;
  agent: string;
  start: number;
  end: number | null;
  exit: number | null;
};
export type Row = {
  n: number;
  time: number;
  kind: string;
  value: string;
  detail: string;
  risk: string;
  source: string;
  pid: number;
  parent: number;
  alerts: {
    title: string;
    risk: string;
    why: string;
    fix: string;
    limit: string;
  }[];
  warn: boolean;
};
export type Data = {
  sessions: Session[];
  events: Row[];
  policy: Record<string, string | string[]>;
  memory: number;
  cpu: number;
  levels: string[];
  truncated: boolean;
};
export const duration = (seconds: number) =>
  Math.floor(seconds / 60) + "m " + Math.floor(seconds % 60) + "s";
export function filter(rows: Row[], q: string, risk: string) {
  return rows.filter(
    (e) =>
      (!risk || e.risk === risk) &&
      [
        e.value,
        e.kind,
        e.source,
        e.detail,
        e.pid,
        ...e.alerts.map((a) => a.title),
      ]
        .join(" ")
        .toLowerCase()
        .includes(q.toLowerCase()),
  );
}
