import { NavLink, Outlet } from "react-router-dom";

const navItems = [
  { label: "Dashboard", to: "/" },
  { label: "Surveys", to: "/surveys" },
  { label: "Respondents", to: "/respondents" },
  { label: "Calls", to: "/calls" },
  ...(import.meta.env.DEV ? [{ label: "Voice Test", to: "/voice" }] : []),
  { label: "Review", to: "/review" },
];

export default function AppLayout() {
  return (
    <div className="flex h-dvh flex-col bg-gray-50 text-gray-900 md:flex-row">
      {/* Sidebar */}
      <aside className="shrink-0 border-b border-gray-200 bg-white md:w-56 md:border-r md:border-b-0">
        <div className="border-b border-gray-200 px-4 py-3 md:px-6 md:py-5">
          <span className="text-lg font-semibold tracking-tight">
            AI Survey
          </span>
        </div>
        <nav className="flex gap-1 overflow-x-auto px-3 py-2 md:block md:space-y-1 md:py-4">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) =>
                `block whitespace-nowrap px-3 py-2 rounded-md text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-blue-50 text-blue-700"
                    : "text-gray-600 hover:bg-gray-100"
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
      </aside>

      {/* Main area */}
      <div className="flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden">
        {/* Header */}
        <header className="bg-white border-b border-gray-200 px-6 py-4">
          <h1 className="text-base font-medium text-gray-700">
            AI Survey Platform
          </h1>
        </header>

        {/* Content */}
        <main className="flex-1 overflow-y-auto p-3 sm:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
