import { useState } from "react";
import { Menu, Moon, Plus, SearchCheck, Sun } from "lucide-react";
import Sidebar from "./components/Sidebar";
import { useCurrency } from "./hooks/useCurrency";
import { useResearch } from "./hooks/useResearch";
import { useTheme } from "./hooks/useTheme";
import ResearchPage from "./pages/ResearchPage";

export default function App() {
  const { theme, toggleTheme } = useTheme();
  const currency = useCurrency();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const {
    health,
    healthError,
    history,
    activeTask,
    isSubmitting,
    submitError,
    launchResearch,
    selectTask,
    startNewResearch,
    removeTask,
  } = useResearch();

  return (
    <div className="flex min-h-screen flex-col bg-slate-50 text-slate-900 transition-colors duration-150 dark:bg-slate-950 dark:text-slate-100 md:h-screen md:flex-row">
      {/* Mobile Header */}
      <div className="flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3 dark:border-slate-800 dark:bg-slate-900 md:hidden">
        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={() => setMobileMenuOpen(true)}
            aria-label="Open navigation menu"
            className="rounded-lg border border-slate-200 p-1.5 text-slate-600 dark:border-slate-700 dark:text-slate-300"
          >
            <Menu className="h-5 w-5" />
          </button>
          <div className="flex items-center gap-2">
            <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-indigo-600 text-white">
              <SearchCheck className="h-4 w-4" />
            </div>
            <span className="text-sm font-bold text-slate-900 dark:text-white">WebTrace AI</span>
          </div>
        </div>

        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={startNewResearch}
            className="inline-flex items-center gap-1 rounded-lg bg-indigo-600 px-2.5 py-1.5 text-xs font-medium text-white"
          >
            <Plus className="h-3.5 w-3.5" /> New
          </button>
          <button
            type="button"
            onClick={toggleTheme}
            aria-label="Toggle theme"
            className="rounded-lg border border-slate-200 bg-slate-50 p-1.5 text-slate-600 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300"
          >
            {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>
        </div>
      </div>

      {/* Desktop Sidebar */}
      <div className="hidden md:flex md:h-full">
        <Sidebar
          theme={theme}
          onToggleTheme={toggleTheme}
          health={health}
          healthError={healthError}
          history={history}
          activeTaskId={activeTask?.task_id}
          onNewResearch={startNewResearch}
          onSelectTask={selectTask}
          onDeleteTask={removeTask}
        />
      </div>

      {/* Mobile Drawer Sidebar */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-50 flex md:hidden">
          <div
            className="fixed inset-0 bg-slate-950/50"
            onClick={() => setMobileMenuOpen(false)}
          />
          <div className="relative z-10 h-full">
            <Sidebar
              theme={theme}
              onToggleTheme={toggleTheme}
              health={health}
              healthError={healthError}
              history={history}
              activeTaskId={activeTask?.task_id}
              onNewResearch={startNewResearch}
              onSelectTask={selectTask}
              onDeleteTask={removeTask}
              onCloseMobile={() => setMobileMenuOpen(false)}
            />
          </div>
        </div>
      )}

      <ResearchPage
        health={health}
        activeTask={activeTask}
        isSubmitting={isSubmitting}
        submitError={submitError}
        onStartResearch={launchResearch}
        onNewResearch={startNewResearch}
        currency={currency}
      />
    </div>
  );
}
