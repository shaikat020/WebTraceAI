import { useCallback, useEffect, useState } from "react";
import { DashboardNavbar } from "./components/Navbars";
import Sidebar from "./components/Sidebar";
import { useAuth } from "./hooks/useAuth";
import { useCurrency } from "./hooks/useCurrency";
import { useResearch } from "./hooks/useResearch";
import { useTheme } from "./hooks/useTheme";
import HomePage from "./pages/HomePage";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import ResearchPage from "./pages/ResearchPage";

const VALID_PAGES = new Set(["home", "login", "register", "dashboard"]);

function getPageFromHash() {
  const raw = (window.location.hash || "").replace(/^#\/?/, "").toLowerCase();
  return VALID_PAGES.has(raw) ? raw : "home";
}

export default function App() {
  const { theme, toggleTheme } = useTheme();
  const auth = useAuth();
  const currency = useCurrency();
  const [page, setPage] = useState(getPageFromHash);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [loginPrefillEmail, setLoginPrefillEmail] = useState("");
  const [loginNotice, setLoginNotice] = useState("");

  const {
    health,
    healthError,
    checkingHealth,
    history,
    collections,
    selectedCollectionFilter,
    setSelectedCollectionFilter,
    activeTask,
    isSubmitting,
    submitError,
    launchResearch,
    selectTask,
    startNewResearch,
    removeTask,
    addCollection,
    removeCollection,
    moveTaskToCollection,
    askFollowUp,
    refreshHealthAndHistory,
  } = useResearch(auth.user?.user_id || "");

  const navigate = useCallback((nextPage) => {
    const target = VALID_PAGES.has(nextPage) ? nextPage : "home";
    setPage(target);
    window.location.hash = target === "home" ? "#/" : `#/${target}`;
  }, []);

  useEffect(() => {
    const onHashChange = () => setPage(getPageFromHash());
    window.addEventListener("hashchange", onHashChange);
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  // Protect Dashboard route: redirect to Login if unauthenticated
  useEffect(() => {
    if (!auth.checkingSession && page === "dashboard" && !auth.isAuthenticated) {
      navigate("login");
    }
  }, [auth.checkingSession, auth.isAuthenticated, page, navigate]);

  const handleLogout = useCallback(() => {
    auth.logout();
    setMobileMenuOpen(false);
    setLoginNotice("");
    navigate("home");
  }, [auth, navigate]);

  if (page === "home") {
    return (
      <HomePage
        theme={theme}
        onToggleTheme={toggleTheme}
        isAuthenticated={auth.isAuthenticated}
        user={auth.user}
        health={health}
        healthError={healthError}
        checkingHealth={checkingHealth}
        onRetryHealth={() => refreshHealthAndHistory(0)}
        onNavigate={navigate}
        onLogout={handleLogout}
      />
    );
  }

  if (page === "register") {
    return (
      <RegisterPage
        theme={theme}
        onToggleTheme={toggleTheme}
        onRegister={auth.register}
        onRegisteredSuccess={(email) => {
          setLoginPrefillEmail(email);
          setLoginNotice("Account created! Please sign in to open your dashboard.");
          navigate("login");
        }}
        onNavigate={navigate}
        health={health}
        healthError={healthError}
        checkingHealth={checkingHealth}
        onRetryHealth={() => refreshHealthAndHistory(0)}
      />
    );
  }

  if (page === "login" || !auth.isAuthenticated) {
    return (
      <LoginPage
        theme={theme}
        onToggleTheme={toggleTheme}
        onLogin={async (creds) => {
          setLoginNotice("");
          return auth.login(creds);
        }}
        onNavigate={navigate}
        initialEmail={loginPrefillEmail}
        successBanner={loginNotice}
        health={health}
        healthError={healthError}
        checkingHealth={checkingHealth}
        onRetryHealth={() => refreshHealthAndHistory(0)}
      />
    );
  }

  return (
    <div className="flex min-h-screen flex-col bg-slate-50 text-slate-900 transition-colors duration-150 dark:bg-slate-950 dark:text-slate-100 md:h-screen">
      <DashboardNavbar
        theme={theme}
        onToggleTheme={toggleTheme}
        user={auth.user}
        onOpenMobileMenu={() => setMobileMenuOpen(true)}
        onNewResearch={startNewResearch}
        onGoHome={() => navigate("home")}
        onLogout={handleLogout}
      />

      <div className="flex min-h-0 flex-1 flex-row">
        {/* Desktop Sidebar */}
        <div className="hidden md:flex md:h-full">
          <Sidebar
            user={auth.user}
            health={health}
            healthError={healthError}
            checkingHealth={checkingHealth}
            onRetryHealth={() => refreshHealthAndHistory(0)}
            history={history}
            collections={collections}
            selectedCollectionFilter={selectedCollectionFilter}
            onSelectCollectionFilter={setSelectedCollectionFilter}
            onCreateCollection={addCollection}
            onDeleteCollection={removeCollection}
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
                user={auth.user}
                health={health}
                healthError={healthError}
                checkingHealth={checkingHealth}
                onRetryHealth={() => refreshHealthAndHistory(0)}
                history={history}
                collections={collections}
                selectedCollectionFilter={selectedCollectionFilter}
                onSelectCollectionFilter={setSelectedCollectionFilter}
                onCreateCollection={addCollection}
                onDeleteCollection={removeCollection}
                activeTaskId={activeTask?.task_id}
                onNewResearch={startNewResearch}
                onSelectTask={selectTask}
                onDeleteTask={removeTask}
                onGoHome={() => navigate("home")}
                onCloseMobile={() => setMobileMenuOpen(false)}
              />
            </div>
          </div>
        )}

        <ResearchPage
          health={health}
          healthError={healthError}
          checkingHealth={checkingHealth}
          onRetryHealth={() => refreshHealthAndHistory(0)}
          collections={collections}
          selectedCollectionFilter={selectedCollectionFilter}
          activeTask={activeTask}
          isSubmitting={isSubmitting}
          submitError={submitError}
          onStartResearch={launchResearch}
          onNewResearch={startNewResearch}
          onAssignCollection={moveTaskToCollection}
          onAskFollowUp={askFollowUp}
          currency={currency}
        />
      </div>
    </div>
  );
}
