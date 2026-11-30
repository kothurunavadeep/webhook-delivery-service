import { NavLink, Outlet, useNavigate } from "react-router-dom";

const NAV = [
  ["/", "Overview"],
  ["/endpoints", "Endpoints"],
  ["/events", "Events"],
  ["/deliveries", "Deliveries"],
  ["/api-keys", "API keys"],
];

export default function Layout() {
  const navigate = useNavigate();
  const logout = () => { localStorage.removeItem("relay_token"); navigate("/login"); };

  return (
    <div className="min-h-screen md:flex">
      <aside className="bg-ink px-4 py-5 text-white md:sticky md:top-0 md:h-screen md:w-56 md:shrink-0">
        <div className="mb-6 flex items-center gap-2 px-2 text-lg font-bold">
          <span className="grid h-6 w-6 place-items-center rounded bg-brand text-sm">R</span> Relay
        </div>
        <nav className="flex gap-1 overflow-x-auto md:flex-col">
          {NAV.map(([to, label]) => (
            <NavLink
              key={to} to={to} end={to === "/"}
              className={({ isActive }) =>
                `whitespace-nowrap rounded-md px-3 py-2 text-sm font-medium ${isActive ? "bg-white/15" : "text-white/70 hover:bg-white/10"}`
              }
            >
              {label}
            </NavLink>
          ))}
        </nav>
        <button onClick={logout} className="mt-4 px-3 py-2 text-sm text-white/60 hover:text-white md:absolute md:bottom-5">
          Sign out
        </button>
      </aside>
      <main className="min-w-0 flex-1 px-4 py-6 md:px-8 md:py-8">
        <div className="mx-auto max-w-6xl"><Outlet /></div>
      </main>
    </div>
  );
}
