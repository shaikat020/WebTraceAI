import {
  ArrowLeft,
  Home,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Plus,
  Sun,
  User,
} from "lucide-react";

function ThemeButton({ theme, onToggleTheme }) {
  return (
    <button
      type="button"
      onClick={onToggleTheme}
      title={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
      aria-label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
      className="rounded-lg border border-slate-200 bg-slate-50 p-2 text-slate-600 transition hover:bg-slate-100 hover:text-slate-900 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700 dark:hover:text-white"
    >
      {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
    </button>
  );
}

function BrandLogo({ onClick }) {
  return (
    <a
      href="#/"
      onClick={(e) => {
        if (onClick) {
          e.preventDefault();
          onClick();
        }
      }}
      title="Go to WebTrace AI Home"
      className="flex cursor-pointer items-center gap-2.5 text-left transition hover:opacity-90"
    >
      <img
        src="/logo.png"
        alt="WebTrace AI logo"
        className="h-9 w-9 shrink-0 rounded-xl object-contain shadow-sm"
      />
      <div>
        <span className="block text-base font-bold tracking-tight text-slate-900 dark:text-white">
          WebTrace AI
        </span>
        <span className="block text-[11px] text-slate-500 dark:text-slate-400">
          Intelligent Web Retrieval
        </span>
      </div>
    </a>
  );
}

export function HomeNavbar({
  theme,
  onToggleTheme,
  isAuthenticated,
  user,
  onNavigate,
  onLogout,
}) {
  return (
    <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/90 backdrop-blur dark:border-slate-800 dark:bg-slate-950/90">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3.5 sm:px-6">
        <BrandLogo onClick={() => onNavigate("home")} />

        <nav className="hidden items-center gap-6 text-sm font-medium text-slate-600 dark:text-slate-300 md:flex">
          <a href="#features" className="hover:text-indigo-600 dark:hover:text-indigo-400">
            Features
          </a>
          <a href="#workflow" className="hover:text-indigo-600 dark:hover:text-indigo-400">
            How It Works
          </a>
        </nav>

        <div className="flex items-center gap-2.5">
          <ThemeButton theme={theme} onToggleTheme={onToggleTheme} />

          {isAuthenticated ? (
            <>
              <span className="hidden items-center gap-1.5 rounded-lg bg-slate-100 px-2.5 py-1.5 text-xs font-medium text-slate-700 dark:bg-slate-800 dark:text-slate-200 sm:inline-flex">
                <User className="h-3.5 w-3.5 text-indigo-500" />
                {user?.name}
              </span>
              <button
                type="button"
                onClick={() => onNavigate("dashboard")}
                className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-indigo-700"
              >
                <LayoutDashboard className="h-3.5 w-3.5" />
                Dashboard
              </button>
              <button
                type="button"
                onClick={onLogout}
                className="inline-flex items-center gap-1 rounded-xl border border-slate-200 px-3 py-2 text-xs font-medium text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
              >
                <LogOut className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">Logout</span>
              </button>
            </>
          ) : (
            <>
              <button
                type="button"
                onClick={() => onNavigate("login")}
                className="rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 transition hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
              >
                Login
              </button>
              <button
                type="button"
                onClick={() => onNavigate("register")}
                className="rounded-xl bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-indigo-700"
              >
                Register
              </button>
            </>
          )}
        </div>
      </div>
    </header>
  );
}

export function AuthNavbar({ theme, onToggleTheme, onNavigate }) {
  return (
    <header className="border-b border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
      <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-3.5 sm:px-6">
        <BrandLogo onClick={() => onNavigate("home")} />

        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={() => onNavigate("home")}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 px-3 py-2 text-xs font-medium text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Home
          </button>
          <ThemeButton theme={theme} onToggleTheme={onToggleTheme} />
        </div>
      </div>
    </header>
  );
}

export function DashboardNavbar({
  theme,
  onToggleTheme,
  user,
  onOpenMobileMenu,
  onNewResearch,
  onGoHome,
  onLogout,
}) {
  return (
    <header className="flex shrink-0 items-center justify-between gap-3 border-b border-slate-200 bg-white px-4 py-3 dark:border-slate-800 dark:bg-slate-900 sm:px-6">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onOpenMobileMenu}
          aria-label="Open navigation menu"
          className="rounded-lg border border-slate-200 p-1.5 text-slate-600 dark:border-slate-700 dark:text-slate-300 md:hidden"
        >
          <Menu className="h-5 w-5" />
        </button>

        <BrandLogo onClick={onGoHome} />

        <span className="hidden rounded-full bg-indigo-50 px-2.5 py-0.5 text-[11px] font-semibold text-indigo-700 dark:bg-indigo-950/70 dark:text-indigo-300 sm:inline-flex">
          Workspace
        </span>
      </div>

      <div className="flex items-center gap-2">
        <button
          type="button"
          onClick={onGoHome}
          className="hidden items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700 sm:inline-flex"
        >
          <Home className="h-3.5 w-3.5" />
          Home
        </button>

        <button
          type="button"
          onClick={onNewResearch}
          className="inline-flex items-center gap-1 rounded-xl bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white shadow-sm transition hover:bg-indigo-700"
        >
          <Plus className="h-3.5 w-3.5" />
          <span className="hidden sm:inline">New Research</span>
        </button>

        <ThemeButton theme={theme} onToggleTheme={onToggleTheme} />

        {user && (
          <div className="hidden items-center gap-2 rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-800/80 lg:flex">
            <User className="h-3.5 w-3.5 text-indigo-500" />
            <span className="font-semibold text-slate-800 dark:text-slate-100">{user.name}</span>
            <span className="text-slate-400">@{user.username}</span>
          </div>
        )}

        <button
          type="button"
          onClick={onLogout}
          title="Sign out"
          className="inline-flex items-center gap-1.5 rounded-xl border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-semibold text-rose-700 transition hover:bg-rose-100 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-300 dark:hover:bg-rose-900/50"
        >
          <LogOut className="h-3.5 w-3.5" />
          <span className="hidden sm:inline">Logout</span>
        </button>
      </div>
    </header>
  );
}
