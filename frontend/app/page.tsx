"use client";

import {
  Banknote,
  BarChart3,
  ClipboardList,
  Coins,
  HeartHandshake,
  LayoutDashboard,
  Plus,
  Printer,
  Search,
  Users,
} from "lucide-react";
import { FormEvent, useEffect, useMemo, useState } from "react";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000/api";

type ApiList<T> = { results?: T[] } | T[];

type Summary = {
  active_members: number;
  total_members: number;
  total_contributions: string;
  month_contributions: string;
  pending_requests: number;
  confidential_members: number;
  unverified_contributions: number;
  follow_ups_due: number;
  assistance_disbursed: string;
  recent_contributions: Contribution[];
  urgent_requests: AssistanceRequest[];
};

type Member = {
  id: number;
  member_code: string;
  first_name: string;
  last_name: string;
  full_name: string;
  phone: string;
  email: string;
  group: number | null;
  group_name: string;
  status: string;
  household_size?: number;
  emergency_contact_name?: string;
  emergency_contact_phone?: string;
  is_confidential?: boolean;
  total_contributed?: string;
  total_assistance?: string;
};

type Contribution = {
  id: number;
  member: number;
  member_name: string;
  receipt_number: string;
  amount: string;
  contribution_date: string;
  method: string;
  reference: string;
  received_by: string;
  verified_by: string;
  verified_at: string | null;
};

type AssistanceRequest = {
  id: number;
  member: number;
  member_name: string;
  category: string;
  requested_amount: string;
  approved_amount: string;
  request_date: string;
  status: string;
  follow_up_date?: string | null;
  reason: string;
};

type AuditLog = {
  id: number;
  actor: string;
  action: string;
  model_name: string;
  object_id: string;
  summary: string;
  created_at: string;
};

type ReportRow = {
  total?: string;
  requested?: string;
  approved?: string;
  count?: number;
  method?: string;
  status?: string;
  category?: string;
};

type MonthlyReport = {
  month: string;
  total: string;
};

type Reports = {
  year: string | null;
  monthly_contributions: MonthlyReport[];
  contributions_by_method: ReportRow[];
  assistance_by_status: ReportRow[];
  assistance_by_category: ReportRow[];
};

const emptySummary: Summary = {
  active_members: 0,
  total_members: 0,
  total_contributions: "0.00",
  month_contributions: "0.00",
  pending_requests: 0,
  confidential_members: 0,
  unverified_contributions: 0,
  follow_ups_due: 0,
  assistance_disbursed: "0.00",
  recent_contributions: [],
  urgent_requests: [],
};

const emptyReports: Reports = {
  year: null,
  monthly_contributions: [],
  contributions_by_method: [],
  assistance_by_status: [],
  assistance_by_category: [],
};

function unwrapList<T>(payload: ApiList<T>): T[] {
  return Array.isArray(payload) ? payload : payload.results ?? [];
}

function money(value: string | number | undefined) {
  return new Intl.NumberFormat("en", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 2,
  }).format(Number(value ?? 0));
}

async function fetchJson<T>(path: string): Promise<T> {
  const response = await fetch(`${API_URL}${path}`);
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
  return response.json();
}

async function postJson(path: string, body: Record<string, FormDataEntryValue>) {
  const response = await fetch(`${API_URL}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!response.ok) {
    const message = await response.text();
    throw new Error(message || `Request failed: ${response.status}`);
  }
  return response.json();
}

export default function Home() {
  const [summary, setSummary] = useState<Summary>(emptySummary);
  const [members, setMembers] = useState<Member[]>([]);
  const [contributions, setContributions] = useState<Contribution[]>([]);
  const [requests, setRequests] = useState<AssistanceRequest[]>([]);
  const [reports, setReports] = useState<Reports>(emptyReports);
  const [auditLogs, setAuditLogs] = useState<AuditLog[]>([]);
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("Loading records...");
  const [activePanel, setActivePanel] = useState<"member" | "contribution" | "request">("member");

  async function loadData() {
    try {
      const [summaryData, memberData, contributionData, requestData, auditData] = await Promise.all([
        fetchJson<Summary>("/dashboard/"),
        fetchJson<ApiList<Member>>("/members/?ordering=last_name"),
        fetchJson<ApiList<Contribution>>("/contributions/?ordering=-contribution_date"),
        fetchJson<ApiList<AssistanceRequest>>("/assistance-requests/?ordering=-request_date"),
        fetchJson<ApiList<AuditLog>>("/audit-logs/?ordering=-created_at"),
      ]);
      const reportData = await fetchJson<Reports>("/reports/");
      setSummary(summaryData);
      setMembers(unwrapList(memberData));
      setContributions(unwrapList(contributionData));
      setRequests(unwrapList(requestData));
      setAuditLogs(unwrapList(auditData));
      setReports(reportData);
      setStatus("Connected to the welfare API");
    } catch (error) {
      setStatus("Start the Django API to load live church records");
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  const filteredMembers = useMemo(() => {
    const normalized = query.trim().toLowerCase();
    if (!normalized) return members;
    return members.filter((member) =>
      [member.member_code, member.full_name, member.phone, member.email, member.group_name]
        .join(" ")
        .toLowerCase()
        .includes(normalized),
    );
  }, [members, query]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>, path: string) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = Object.fromEntries(new FormData(form).entries());
    setStatus("Saving record...");
    try {
      await postJson(path, data);
      form.reset();
      await loadData();
      setStatus("Record saved");
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Could not save record");
    }
  }

  return (
    <main>
      <aside className="sidebar">
        <div className="brand">
          <HeartHandshake size={28} aria-hidden="true" />
          <div>
            <strong>Welfare Desk</strong>
            <span>Church records</span>
          </div>
        </div>
        <nav aria-label="Primary">
          <a href="#dashboard">
            <LayoutDashboard size={18} aria-hidden="true" />
            Dashboard
          </a>
          <a href="#members">
            <Users size={18} aria-hidden="true" />
            Members
          </a>
          <a href="#contributions">
            <Coins size={18} aria-hidden="true" />
            Contributions
          </a>
          <a href="#assistance">
            <ClipboardList size={18} aria-hidden="true" />
            Assistance
          </a>
          <a href="#reports">
            <BarChart3 size={18} aria-hidden="true" />
            Reports
          </a>
        </nav>
      </aside>

      <section className="workspace">
        <header className="topbar" id="dashboard">
          <div>
            <p className="eyebrow">Welfare administration</p>
            <h1>Member contributions and care records</h1>
          </div>
          <div className="top-actions">
            <a className="icon-action" href={`${API_URL}/exports/members.csv`} title="Export members">
              <Users size={18} aria-hidden="true" />
              Members
            </a>
            <a className="icon-action" href={`${API_URL}/exports/contributions.csv`} title="Export contributions">
              <Printer size={18} aria-hidden="true" />
              Contributions
            </a>
            <div className="connection">{status}</div>
          </div>
        </header>

        <section className="metrics" aria-label="Welfare summary">
          <Metric icon={<Users />} label="Active members" value={summary.active_members} />
          <Metric icon={<Coins />} label="Total contributions" value={money(summary.total_contributions)} />
          <Metric icon={<Banknote />} label="This month" value={money(summary.month_contributions)} />
          <Metric icon={<ClipboardList />} label="Pending requests" value={summary.pending_requests} />
          <Metric icon={<HeartHandshake />} label="Follow-ups due" value={summary.follow_ups_due} />
          <Metric icon={<Search />} label="Unverified gifts" value={summary.unverified_contributions} />
        </section>

        <section className="split">
          <div className="panel">
            <div className="panel-title">
              <h2>Quick entry</h2>
              <div className="segmented" role="tablist" aria-label="Record type">
                {(["member", "contribution", "request"] as const).map((panel) => (
                  <button
                    key={panel}
                    type="button"
                    className={activePanel === panel ? "active" : ""}
                    onClick={() => setActivePanel(panel)}
                  >
                    {panel}
                  </button>
                ))}
              </div>
            </div>
            {activePanel === "member" && (
              <form onSubmit={(event) => handleSubmit(event, "/members/")} className="entry-form">
                <input name="member_code" placeholder="Member code" required />
                <input name="first_name" placeholder="First name" required />
                <input name="last_name" placeholder="Last name" required />
                <input name="phone" placeholder="Phone" />
                <input name="email" placeholder="Email" type="email" />
                <input name="household_size" type="number" min="1" placeholder="Household size" defaultValue="1" />
                <input name="emergency_contact_name" placeholder="Emergency contact" />
                <input name="emergency_contact_phone" placeholder="Emergency phone" />
                <select name="status" defaultValue="active">
                  <option value="active">Active</option>
                  <option value="inactive">Inactive</option>
                  <option value="visitor">Visitor</option>
                </select>
                <label className="check-field">
                  <input name="is_confidential" type="checkbox" value="true" />
                  Confidential member
                </label>
                <button type="submit">
                  <Plus size={18} aria-hidden="true" />
                  Add member
                </button>
              </form>
            )}
            {activePanel === "contribution" && (
              <form onSubmit={(event) => handleSubmit(event, "/contributions/")} className="entry-form">
                <select name="member" required defaultValue="">
                  <option value="" disabled>
                    Select member
                  </option>
                  {members.map((member) => (
                    <option key={member.id} value={member.id}>
                      {member.full_name}
                    </option>
                  ))}
                </select>
                <input name="amount" type="number" step="0.01" min="0.01" placeholder="Amount" required />
                <input name="contribution_date" type="date" required />
                <select name="method" defaultValue="cash">
                  <option value="cash">Cash</option>
                  <option value="mobile_money">Mobile money</option>
                  <option value="bank_transfer">Bank transfer</option>
                  <option value="card">Card</option>
                  <option value="check">Check</option>
                </select>
                <input name="reference" placeholder="Reference" />
                <input name="received_by" placeholder="Received by" />
                <input name="verified_by" placeholder="Verified by" />
                <button type="submit">
                  <Plus size={18} aria-hidden="true" />
                  Record contribution
                </button>
              </form>
            )}
            {activePanel === "request" && (
              <form onSubmit={(event) => handleSubmit(event, "/assistance-requests/")} className="entry-form">
                <select name="member" required defaultValue="">
                  <option value="" disabled>
                    Select member
                  </option>
                  {members.map((member) => (
                    <option key={member.id} value={member.id}>
                      {member.full_name}
                    </option>
                  ))}
                </select>
                <input name="requested_amount" type="number" step="0.01" min="0.01" placeholder="Requested amount" required />
                <input name="request_date" type="date" required />
                <input name="follow_up_date" type="date" />
                <select name="category" defaultValue="food">
                  <option value="food">Food</option>
                  <option value="medical">Medical</option>
                  <option value="rent">Rent</option>
                  <option value="education">Education</option>
                  <option value="funeral">Funeral</option>
                  <option value="other">Other</option>
                </select>
                <textarea name="reason" placeholder="Reason for assistance" required />
                <button type="submit">
                  <Plus size={18} aria-hidden="true" />
                  Create request
                </button>
              </form>
            )}
          </div>

          <div className="panel">
            <div className="panel-title">
              <h2>Priority care</h2>
              <span>{money(summary.assistance_disbursed)} disbursed</span>
            </div>
            <div className="request-list">
              {(summary.urgent_requests.length ? summary.urgent_requests : requests.slice(0, 5)).map((request) => (
                <article key={request.id} className="request-row">
                  <div>
                    <strong>{request.member_name}</strong>
                    <span>{request.category} request</span>
                  </div>
                  <b>{money(request.requested_amount)}</b>
                </article>
              ))}
              {!requests.length && <p className="empty">No assistance requests recorded yet.</p>}
            </div>
          </div>
        </section>

        <section className="panel table-panel" id="members">
          <div className="panel-title">
            <h2>Member register</h2>
            <label className="search">
              <Search size={18} aria-hidden="true" />
              <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search members" />
            </label>
          </div>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Code</th>
                  <th>Name</th>
                  <th>Phone</th>
                  <th>Group</th>
                  <th>Household</th>
                  <th>Privacy</th>
                  <th>Contributed</th>
                  <th>Assistance</th>
                </tr>
              </thead>
              <tbody>
                {filteredMembers.map((member) => (
                  <tr key={member.id}>
                    <td>{member.member_code}</td>
                    <td>{member.full_name}</td>
                    <td>{member.phone || "-"}</td>
                    <td>{member.group_name || "-"}</td>
                    <td>{member.household_size ?? 1}</td>
                    <td>{member.is_confidential ? "Restricted" : "Standard"}</td>
                    <td>{money(member.total_contributed)}</td>
                    <td>{money(member.total_assistance)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="records-grid">
          <RecordList
            title="Recent contributions"
            items={contributions.slice(0, 6)}
            render={(item) => (
              <>
                <span>{item.member_name}</span>
                <strong>{money(item.amount)}</strong>
                <small>
                  {item.receipt_number || "Pending receipt"} · {item.contribution_date} ·{" "}
                  {item.verified_at ? "verified" : "unverified"}
                </small>
              </>
            )}
          />
          <RecordList
            title="Assistance history"
            items={requests.slice(0, 6)}
            render={(item) => (
              <>
                <span>{item.member_name}</span>
                <strong>{money(item.requested_amount)}</strong>
                <small>
                  {item.status} · {item.category}
                  {item.follow_up_date ? ` · follow up ${item.follow_up_date}` : ""}
                </small>
              </>
            )}
          />
        </section>

        <section className="panel" id="reports">
          <div className="panel-title">
            <h2>Welfare reports</h2>
            <div className="panel-actions">
              <a href={`${API_URL}/exports/contributions.csv`}>Export contributions</a>
              <a href={`${API_URL}/exports/assistance-requests.csv`}>Export assistance</a>
            </div>
          </div>
          <div className="report-grid">
            <ReportColumn
              title="Monthly contributions"
              items={reports.monthly_contributions}
              label={(item) => new Date(item.month).toLocaleDateString("en", { month: "short", year: "numeric" })}
              value={(item) => money(item.total)}
            />
            <ReportColumn
              title="Contribution methods"
              items={reports.contributions_by_method}
              label={(item) => (item.method ?? "-").replace("_", " ")}
              value={(item) => `${money(item.total)} · ${item.count ?? 0}`}
            />
            <ReportColumn
              title="Assistance status"
              items={reports.assistance_by_status}
              label={(item) => item.status ?? "-"}
              value={(item) => `${money(item.approved)} approved`}
            />
            <ReportColumn
              title="Assistance categories"
              items={reports.assistance_by_category}
              label={(item) => item.category ?? "-"}
              value={(item) => `${money(item.requested)} requested`}
            />
          </div>
        </section>

        <section className="panel">
          <div className="panel-title">
            <h2>Audit trail</h2>
            <span>{auditLogs.length} recent events</span>
          </div>
          <div className="audit-list">
            {auditLogs.slice(0, 8).map((log) => (
              <article key={log.id} className="audit-row">
                <div>
                  <strong>{log.action} {log.model_name}</strong>
                  <span>{log.summary || `Record ${log.object_id}`}</span>
                </div>
                <time>{new Date(log.created_at).toLocaleDateString()}</time>
              </article>
            ))}
            {!auditLogs.length && <p className="empty">No audit events yet.</p>}
          </div>
        </section>
      </section>
    </main>
  );
}

function ReportColumn<T extends { count?: number }>({
  title,
  items,
  label,
  value,
}: {
  title: string;
  items: T[];
  label: (item: T) => string;
  value: (item: T) => string;
}) {
  return (
    <section className="report-column">
      <h3>{title}</h3>
      <div className="report-list">
        {items.map((item, index) => (
          <article key={`${title}-${index}`} className="report-row">
            <span>{label(item)}</span>
            <strong>{value(item)}</strong>
          </article>
        ))}
        {!items.length && <p className="empty">No report data yet.</p>}
      </div>
    </section>
  );
}

function Metric({ icon, label, value }: { icon: React.ReactNode; label: string; value: string | number }) {
  return (
    <article className="metric">
      <div className="metric-icon">{icon}</div>
      <span>{label}</span>
      <strong>{value}</strong>
    </article>
  );
}

function RecordList<T extends { id: number }>({
  title,
  items,
  render,
}: {
  title: string;
  items: T[];
  render: (item: T) => React.ReactNode;
}) {
  return (
    <section className="panel">
      <div className="panel-title">
        <h2>{title}</h2>
      </div>
      <div className="record-list">
        {items.map((item) => (
          <article key={item.id} className="record-row">
            {render(item)}
          </article>
        ))}
        {!items.length && <p className="empty">No records yet.</p>}
      </div>
    </section>
  );
}
