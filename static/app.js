// Single-page React app (no build step). Talks to the same-origin API; the
// httpOnly auth cookie is attached by the browser automatically.
import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import htm from "htm";

const html = htm.bind(React.createElement);

/* ---------- helpers ---------- */
const CURRENCY = "₹";
const money = (n) => `${CURRENCY}${Number(n).toFixed(2)}`;
const fmtDate = (iso) =>
  new Date(iso).toLocaleString([], { dateStyle: "medium", timeStyle: "short" });
const toIso = (local) => new Date(local).toISOString();
const toLocalInput = (iso) => {
  const d = new Date(iso);
  d.setMinutes(d.getMinutes() - d.getTimezoneOffset());
  return d.toISOString().slice(0, 16);
};

async function api(path, { method = "GET", body } = {}) {
  const res = await fetch(path, {
    method,
    credentials: "same-origin",
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  let data = null;
  try { data = await res.json(); } catch { /* empty body */ }
  if (!res.ok) {
    const d = data && data.detail;
    const message = Array.isArray(d)
      ? d.map((e) => `${(e.loc || []).slice(1).join(".")}: ${e.msg}`).join("; ")
      : d || "Something went wrong";
    const err = new Error(message);
    err.status = res.status;
    throw err;
  }
  return data;
}

/* ---------- shared styles ---------- */
const input =
  "w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200";
const btn = "rounded-lg px-4 py-2 text-sm font-medium transition disabled:cursor-not-allowed disabled:opacity-50";
const primary = `${btn} bg-indigo-600 text-white hover:bg-indigo-700`;
const ghost = `${btn} border border-slate-300 bg-white text-slate-700 hover:bg-slate-100`;
const danger = `${btn} bg-rose-600 text-white hover:bg-rose-700`;
const chipColors = {
  green: "bg-emerald-100 text-emerald-700",
  red: "bg-rose-100 text-rose-700",
  gray: "bg-slate-200 text-slate-600",
  indigo: "bg-indigo-100 text-indigo-700",
};
const Chip = ({ color = "gray", children }) =>
  html`<span className=${`rounded-full px-2.5 py-0.5 text-xs font-medium ${chipColors[color]}`}>${children}</span>`;

const Field = ({ label, children }) => html`
  <label className="block text-sm">
    <span className="mb-1 block font-medium text-slate-600">${label}</span>
    ${children}
  </label>`;

const Empty = ({ children }) =>
  html`<div className="rounded-xl border border-dashed border-slate-300 p-10 text-center text-slate-500">${children}</div>`;

/* ---------- login / register ---------- */
function AuthPage({ onAuth, notify }) {
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      if (mode === "register") await api("/api/auth/register", { method: "POST", body: form });
      const d = await api("/api/auth/login", {
        method: "POST",
        body: { email: form.email, password: form.password },
      });
      onAuth(d.user);
    } catch (err) {
      notify(err.message, "err");
    }
    setBusy(false);
  };

  return html`
    <div className="mx-auto grid min-h-screen max-w-5xl items-center gap-10 px-4 md:grid-cols-2">
      <div>
        <div className="text-3xl font-extrabold text-indigo-600">🎟 EventHub</div>
        <h1 className="mt-4 text-4xl font-bold leading-tight">Find an event. Book in seconds.</h1>
        <p className="mt-3 text-slate-600">Concerts, conferences, sports and theatre, all in one place.</p>
      </div>
      <form onSubmit=${submit} className="space-y-4 rounded-2xl bg-white p-6 shadow-lg ring-1 ring-slate-200">
        <h2 className="text-xl font-semibold">${mode === "login" ? "Welcome back" : "Create your account"}</h2>
        ${mode === "register" && html`
          <${Field} label="Name"><input required maxLength="80" className=${input} value=${form.name} onChange=${set("name")} /><//>`}
        <${Field} label="Email"><input required type="email" autoComplete="email" className=${input} value=${form.email} onChange=${set("email")} /><//>
        <${Field} label=${mode === "register" ? "Password (min 8 characters)" : "Password"}>
          <input required type="password" minLength=${mode === "register" ? 8 : 1} maxLength="128"
            autoComplete=${mode === "login" ? "current-password" : "new-password"}
            className=${input} value=${form.password} onChange=${set("password")} />
        <//>
        <button disabled=${busy} className=${`${primary} w-full`}>${busy ? "Please wait…" : mode === "login" ? "Log in" : "Sign up"}</button>
        <p className="text-center text-sm text-slate-500">
          ${mode === "login" ? "New here?" : "Already registered?"}
          <button type="button" className="ml-1 font-medium text-indigo-600 hover:underline"
            onClick=${() => setMode(mode === "login" ? "register" : "login")}>
            ${mode === "login" ? "Create an account" : "Log in"}
          </button>
        </p>
      </form>
    </div>`;
}

/* ---------- events dashboard ---------- */
function EventCard({ event, onBooked, notify }) {
  const [qty, setQty] = useState(1);
  const [busy, setBusy] = useState(false);
  const blocked = event.sold_out || event.has_started;
  const label = event.has_started ? "Started" : event.sold_out ? "Sold out" : "Book";

  const book = async () => {
    setBusy(true);
    try {
      await api(`/api/events/${event.id}/book`, { method: "POST", body: { tickets: Number(qty) } });
      notify(`Booked ${qty} ticket${qty > 1 ? "s" : ""} for ${event.name}`);
      setQty(1);
      onBooked();
    } catch (err) {
      notify(err.message, "err");
    }
    setBusy(false);
  };

  return html`
    <article className="flex flex-col rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200 transition hover:shadow-md">
      <div className="flex items-start justify-between gap-2">
        <Chip color="indigo">${event.category}</Chip>
        ${event.has_started
          ? html`<${Chip}>Started<//>`
          : event.sold_out
          ? html`<${Chip} color="red">Sold out<//>`
          : html`<${Chip} color="green">${event.seats_available} left<//>`}
      </div>
      <h3 className="mt-3 text-lg font-semibold leading-snug">${event.name}</h3>
      <p className="text-sm text-slate-500">📍 ${event.venue}</p>
      <p className="text-sm text-slate-500">🗓 ${fmtDate(event.date_time)}</p>
      <p className="mt-1 text-xs text-slate-400">Code ${event.code}</p>
      <div className="mt-auto pt-4">
        <div className="mb-3 flex items-end justify-between">
          <span className="text-2xl font-bold">${money(event.price)}</span>
          ${!blocked && html`<span className="text-sm text-slate-500">Total ${money(event.price * qty)}</span>`}
        </div>
        <div className="flex gap-2">
          <input type="number" min="1" max=${event.seats_available} step="1" value=${qty}
            disabled=${blocked} aria-label="Number of tickets"
            onChange=${(e) => setQty(e.target.value)} className=${`${input} w-20`} />
          <button disabled=${blocked || busy || !(Number(qty) >= 1)} onClick=${book} className=${`${primary} flex-1`}>
            ${busy ? "Booking…" : label}
          </button>
        </div>
      </div>
    </article>`;
}

function EventsPage({ notify }) {
  const empty = { name: "", venue: "", category: "", date_from: "", date_to: "", min_price: "", max_price: "" };
  const [filters, setFilters] = useState(empty);
  const [events, setEvents] = useState(null);
  const set = (k) => (e) => setFilters({ ...filters, [k]: e.target.value });

  const load = async (f = filters) => {
    const params = new URLSearchParams();
    Object.entries(f).forEach(([k, v]) => {
      if (v !== "") params.set(k, k.startsWith("date_") ? toIso(v) : v);
    });
    try {
      const d = await api(params.toString() ? `/api/events/search?${params}` : "/api/events");
      setEvents(d.events);
    } catch (err) {
      notify(err.message, "err");
      setEvents([]);
    }
  };
  useEffect(() => { load(empty); }, []);

  const reset = () => { setFilters(empty); load(empty); };

  return html`
    <div>
      <h1 className="text-2xl font-bold">Upcoming events</h1>
      <form onSubmit=${(e) => { e.preventDefault(); load(); }}
        className="mt-4 grid gap-3 rounded-2xl bg-white p-4 ring-1 ring-slate-200 sm:grid-cols-2 lg:grid-cols-4">
        <${Field} label="Name"><input className=${input} value=${filters.name} onChange=${set("name")} placeholder="Search by name" /><//>
        <${Field} label="Venue"><input className=${input} value=${filters.venue} onChange=${set("venue")} placeholder="Any venue" /><//>
        <${Field} label="Category">
          <input list="categories" className=${input} value=${filters.category} onChange=${set("category")} placeholder="Any category" />
          <datalist id="categories"><option value="concert" /><option value="conference" /><option value="sports" /><option value="theatre" /></datalist>
        <//>
        <div className="grid grid-cols-2 gap-3">
          <${Field} label="Min price"><input type="number" min="0" className=${input} value=${filters.min_price} onChange=${set("min_price")} /><//>
          <${Field} label="Max price"><input type="number" min="0" className=${input} value=${filters.max_price} onChange=${set("max_price")} /><//>
        </div>
        <${Field} label="From"><input type="datetime-local" className=${input} value=${filters.date_from} onChange=${set("date_from")} /><//>
        <${Field} label="To"><input type="datetime-local" className=${input} value=${filters.date_to} onChange=${set("date_to")} /><//>
        <div className="flex items-end gap-2 sm:col-span-2">
          <button className=${primary}>Search</button>
          <button type="button" onClick=${reset} className=${ghost}>Reset</button>
        </div>
      </form>
      <div className="mt-6">
        ${events === null
          ? html`<p className="text-slate-500">Loading events…</p>`
          : events.length === 0
          ? html`<${Empty}>No events found. Try changing your filters.<//>`
          : html`<div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              ${events.map((ev) => html`<${EventCard} key=${ev.id} event=${ev} notify=${notify} onBooked=${() => load()} />`)}
            </div>`}
      </div>
    </div>`;
}

/* ---------- my bookings ---------- */
function BookingsPage({ notify }) {
  const [items, setItems] = useState(null);
  const load = () =>
    api("/api/bookings/me").then((d) => setItems(d.bookings)).catch((e) => { notify(e.message, "err"); setItems([]); });
  useEffect(() => { load(); }, []);

  const cancel = async (b) => {
    if (!confirm(`Cancel ${b.tickets} ticket(s) for ${b.event_name}?`)) return;
    try {
      await api(`/api/bookings/${b.id}/cancel`, { method: "POST" });
      notify("Booking cancelled");
      load();
    } catch (err) {
      notify(err.message, "err");
    }
  };

  return html`
    <div>
      <h1 className="text-2xl font-bold">My bookings</h1>
      <div className="mt-4 space-y-3">
        ${items === null
          ? html`<p className="text-slate-500">Loading…</p>`
          : items.length === 0
          ? html`<${Empty}>You have no bookings yet.<//>`
          : items.map((b) => html`
            <div key=${b.id} className="flex flex-col gap-3 rounded-2xl bg-white p-5 ring-1 ring-slate-200 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <h3 className="font-semibold">${b.event_name}</h3>
                  <${Chip} color=${b.status === "confirmed" ? "green" : "gray"}>${b.status}<//>
                </div>
                <p className="text-sm text-slate-500">📍 ${b.event_venue} · 🗓 ${fmtDate(b.event_date_time)}</p>
                <p className="text-sm text-slate-500">
                  ${b.tickets} ticket${b.tickets > 1 ? "s" : ""} × ${money(b.price_per_ticket)} =
                  <strong className="text-slate-800"> ${money(b.total_price)}</strong>
                  · booked ${fmtDate(b.booked_at)}
                </p>
              </div>
              ${b.can_cancel && html`<button onClick=${() => cancel(b)} className=${danger}>Cancel</button>`}
            </div>`)}
      </div>
    </div>`;
}

/* ---------- admin: manage events ---------- */
function ManagePage({ notify }) {
  const blank = { code: "", name: "", venue: "", category: "", date_time: "", price: "", seats_available: "" };
  const [form, setForm] = useState(blank);
  const [editing, setEditing] = useState(null);
  const [events, setEvents] = useState(null);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const load = () =>
    api("/api/events/search").then((d) => setEvents(d.events)).catch((e) => { notify(e.message, "err"); setEvents([]); });
  useEffect(() => { load(); }, []);

  const submit = async (e) => {
    e.preventDefault();
    const body = {
      ...form,
      date_time: toIso(form.date_time),
      price: Number(form.price),
      seats_available: Number(form.seats_available),
    };
    try {
      await api(editing ? `/api/events/${editing}` : "/api/events", { method: editing ? "PUT" : "POST", body });
      notify(editing ? "Event updated" : "Event created");
      setForm(blank);
      setEditing(null);
      load();
    } catch (err) {
      notify(err.message, "err");
    }
  };

  const edit = (ev) => {
    setEditing(ev.id);
    setForm({ ...ev, date_time: toLocalInput(ev.date_time), price: String(ev.price), seats_available: String(ev.seats_available) });
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const remove = async (ev) => {
    if (!confirm(`Delete "${ev.name}"? This cannot be undone.`)) return;
    try { await api(`/api/events/${ev.id}`, { method: "DELETE" }); notify("Event deleted"); load(); }
    catch (err) { notify(err.message, "err"); }
  };

  const addSeats = async (ev) => {
    const seats = Number(prompt(`Seats to add to "${ev.name}":`, "10"));
    if (!seats) return;
    try { await api(`/api/events/${ev.id}/add-seats`, { method: "POST", body: { seats } }); notify(`Added ${seats} seats`); load(); }
    catch (err) { notify(err.message, "err"); }
  };

  return html`
    <div className="space-y-8">
      <form onSubmit=${submit} className="grid gap-3 rounded-2xl bg-white p-5 ring-1 ring-slate-200 sm:grid-cols-2 lg:grid-cols-3">
        <h1 className="text-2xl font-bold sm:col-span-2 lg:col-span-3">${editing ? "Edit event" : "Add a new event"}</h1>
        <${Field} label="Event code"><input required maxLength="30" className=${input} value=${form.code} onChange=${set("code")} /><//>
        <${Field} label="Name"><input required maxLength="120" className=${input} value=${form.name} onChange=${set("name")} /><//>
        <${Field} label="Venue"><input required maxLength="120" className=${input} value=${form.venue} onChange=${set("venue")} /><//>
        <${Field} label="Category">
          <input required list="categories" maxLength="40" className=${input} value=${form.category} onChange=${set("category")} />
          <datalist id="categories"><option value="concert" /><option value="conference" /><option value="sports" /><option value="theatre" /></datalist>
        <//>
        <${Field} label="Date and time"><input required type="datetime-local" className=${input} value=${form.date_time} onChange=${set("date_time")} /><//>
        <${Field} label=${`Ticket price (${CURRENCY})`}><input required type="number" min="0" step="0.01" className=${input} value=${form.price} onChange=${set("price")} /><//>
        <${Field} label="Seats available"><input required type="number" min="0" step="1" className=${input} value=${form.seats_available} onChange=${set("seats_available")} /><//>
        <div className="flex items-end gap-2">
          <button className=${primary}>${editing ? "Save changes" : "Create event"}</button>
          ${editing && html`<button type="button" className=${ghost} onClick=${() => { setEditing(null); setForm(blank); }}>Cancel</button>`}
        </div>
      </form>

      <div>
        <h2 className="mb-3 text-xl font-semibold">All events</h2>
        ${events === null
          ? html`<p className="text-slate-500">Loading…</p>`
          : events.length === 0
          ? html`<${Empty}>No events yet. Create the first one above.<//>`
          : html`<div className="overflow-x-auto rounded-2xl bg-white ring-1 ring-slate-200">
              <table className="w-full min-w-[640px] text-left text-sm">
                <thead className="border-b bg-slate-50 text-slate-500">
                  <tr><th className="p-3">Event</th><th className="p-3">When</th><th className="p-3">Price</th><th className="p-3">Seats</th><th className="p-3"></th></tr>
                </thead>
                <tbody>
                  ${events.map((ev) => html`
                    <tr key=${ev.id} className="border-b last:border-0">
                      <td className="p-3"><div className="font-medium">${ev.name}</div><div className="text-xs text-slate-400">${ev.code} · ${ev.venue}</div></td>
                      <td className="p-3">${fmtDate(ev.date_time)} ${ev.has_started && html`<${Chip}>past<//>`}</td>
                      <td className="p-3">${money(ev.price)}</td>
                      <td className="p-3">${ev.seats_available}</td>
                      <td className="flex justify-end gap-2 p-3">
                        <button className=${ghost} onClick=${() => addSeats(ev)}>+ Seats</button>
                        <button className=${ghost} onClick=${() => edit(ev)}>Edit</button>
                        <button className=${danger} onClick=${() => remove(ev)}>Delete</button>
                      </td>
                    </tr>`)}
                </tbody>
              </table>
            </div>`}
      </div>
    </div>`;
}

/* ---------- app shell ---------- */
function App() {
  const [user, setUser] = useState(undefined); // undefined = still checking the session
  const [page, setPage] = useState("events");
  const [toast, setToast] = useState(null);

  const notify = (text, kind = "ok") => {
    setToast({ text, kind });
    setTimeout(() => setToast(null), 4000);
  };

  useEffect(() => {
    api("/api/auth/me").then((d) => setUser(d.user)).catch(() => setUser(null));
  }, []);

  const logout = async () => {
    try { await api("/api/auth/logout", { method: "POST" }); } catch { /* ignore */ }
    setUser(null);
    setPage("events");
  };

  const toastView = toast && html`
    <div role="status" className=${`fixed bottom-4 left-1/2 z-50 max-w-[92vw] -translate-x-1/2 rounded-xl px-5 py-3 text-sm font-medium text-white shadow-lg ${toast.kind === "err" ? "bg-rose-600" : "bg-emerald-600"}`}>
      ${toast.text}
    </div>`;

  if (user === undefined) return html`<p className="p-10 text-center text-slate-500">Loading…</p>`;
  if (!user) return html`<${AuthPage} onAuth=${setUser} notify=${notify} />${toastView}`;

  const tab = (id, label) => html`
    <button onClick=${() => setPage(id)}
      className=${`rounded-lg px-3 py-1.5 text-sm font-medium ${page === id ? "bg-indigo-600 text-white" : "text-slate-600 hover:bg-slate-100"}`}>
      ${label}
    </button>`;

  return html`
    <div>
      <header className="sticky top-0 z-40 border-b bg-white/90 backdrop-blur">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-2 px-4 py-3">
          <div className="flex items-center gap-3">
            <span className="text-lg font-extrabold text-indigo-600">🎟 EventHub</span>
            <nav className="flex gap-1">
              ${tab("events", "Events")}
              ${tab("bookings", "My bookings")}
              ${user.role === "admin" && tab("manage", "Manage")}
            </nav>
          </div>
          <div className="flex items-center gap-3 text-sm">
            <span className="hidden text-slate-500 sm:inline">${user.name}${user.role === "admin" ? " (admin)" : ""}</span>
            <button onClick=${logout} className=${ghost}>Log out</button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-6">
        ${page === "events" && html`<${EventsPage} notify=${notify} />`}
        ${page === "bookings" && html`<${BookingsPage} notify=${notify} />`}
        ${page === "manage" && user.role === "admin" && html`<${ManagePage} notify=${notify} />`}
      </main>
      ${toastView}
    </div>`;
}

createRoot(document.getElementById("root")).render(html`<${App} />`);
