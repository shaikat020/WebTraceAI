import {
  ArrowRight,
  Coins,
  FileCheck2,
  Globe,
  ScanSearch,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { HomeNavbar } from "../components/Navbars";
import BackendStatusCard from "../components/BackendStatusCard";
import Footer from "../components/Footer";

const FEATURES = [
  {
    icon: Globe,
    title: "Real Browser Navigation",
    description:
      "Launches headless Playwright Chromium to load JavaScript-rendered pages, follow pricing links, and respect site limits.",
  },
  {
    icon: ShieldCheck,
    title: "Verbatim Quote Verification",
    description:
      "Every extracted fact is verified word-for-word against the fetched webpage text to prevent hallucinated citations.",
  },
  {
    icon: ScanSearch,
    title: "In-Page Quote Trace",
    description:
      "Click Trace in Page on any evidence card to inspect the highlighted quotation inside its original webpage paragraph.",
  },
  {
    icon: Coins,
    title: "166-Currency Price Overlay",
    description:
      "Convert discovered USD, EUR, or GBP prices into BDT, INR, or 160+ local currencies with live exchange rates.",
  },
];

const WORKFLOW_STEPS = [
  { step: "1", title: "Plan", text: "AI breaks your question into target facts and queries." },
  { step: "2", title: "Discover & Browse", text: "Searches the web or opens your URLs in Playwright." },
  { step: "3", title: "Extract & Verify", text: "Extracts facts with quotes and verifies verbatim." },
  { step: "4", title: "Grounded Answer", text: "Produces a cited answer, trust score, and .md export." },
];

export default function HomePage({
  theme,
  onToggleTheme,
  isAuthenticated,
  user,
  health,
  healthError,
  checkingHealth,
  onRetryHealth,
  onNavigate,
  onLogout,
}) {
  return (
    <div className="flex min-h-screen flex-col bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      <HomeNavbar
        theme={theme}
        onToggleTheme={onToggleTheme}
        isAuthenticated={isAuthenticated}
        user={user}
        onNavigate={onNavigate}
        onLogout={onLogout}
      />

      <main className="flex-1">
        <section className="mx-auto max-w-6xl px-4 py-16 sm:px-6 md:py-24">
          <div className="mx-auto max-w-3xl text-center">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-indigo-200 bg-indigo-50 px-3 py-1 text-xs font-semibold text-indigo-700 dark:border-indigo-800 dark:bg-indigo-950/60 dark:text-indigo-300">
              <Sparkles className="h-3.5 w-3.5" />
              Evidence-Grounded Web Research
            </span>

            <h1 className="mt-5 text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white sm:text-5xl">
              Research the Live Web with{" "}
              <span className="text-indigo-600 dark:text-indigo-400">Verified Evidence</span>
            </h1>

            <p className="mt-5 text-base leading-relaxed text-slate-600 dark:text-slate-300 sm:text-lg">
              WebTrace AI searches the web or navigates your provided URLs with Playwright, extracts
              key facts using AI, and verifies every supporting quotation against the actual webpage
              content.
            </p>

            <div className="mt-8 flex flex-wrap items-center justify-center gap-3.5">
              {isAuthenticated ? (
                <button
                  type="button"
                  onClick={() => onNavigate("dashboard")}
                  className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-6 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700"
                >
                  Open Research Dashboard
                  <ArrowRight className="h-4 w-4" />
                </button>
              ) : (
                <>
                  <button
                    type="button"
                    onClick={() => onNavigate("login")}
                    className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-6 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700"
                  >
                    Sign In to Start
                    <ArrowRight className="h-4 w-4" />
                  </button>
                  <button
                    type="button"
                    onClick={() => onNavigate("register")}
                    className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-6 py-3 text-sm font-semibold text-slate-800 transition hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100 dark:hover:bg-slate-800"
                  >
                    Create Free Account
                  </button>
                </>
              )}
            </div>

            <BackendStatusCard
              variant="home"
              health={health}
              healthError={healthError}
              checkingHealth={checkingHealth}
              onRetry={onRetryHealth}
            />
          </div>
        </section>

        <section
          id="features"
          className="border-y border-slate-200 bg-white py-14 dark:border-slate-800 dark:bg-slate-900/50"
        >
          <div className="mx-auto max-w-6xl px-4 sm:px-6">
            <div className="mb-10 text-center">
              <h2 className="text-2xl font-bold text-slate-900 dark:text-white">
                Built for Accuracy & Traceability
              </h2>
              <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
                Every user gets an isolated research workspace and private history.
              </p>
            </div>

            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
              {FEATURES.map((feat) => {
                const Icon = feat.icon;
                return (
                  <div
                    key={feat.title}
                    className="rounded-2xl border border-slate-200 bg-slate-50/70 p-5 dark:border-slate-800 dark:bg-slate-900"
                  >
                    <div className="mb-3 inline-flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-600/10 text-indigo-600 dark:bg-indigo-500/20 dark:text-indigo-400">
                      <Icon className="h-5 w-5" />
                    </div>
                    <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
                      {feat.title}
                    </h3>
                    <p className="mt-1.5 text-xs leading-relaxed text-slate-600 dark:text-slate-400">
                      {feat.description}
                    </p>
                  </div>
                );
              })}
            </div>
          </div>
        </section>

        <section id="workflow" className="mx-auto max-w-6xl px-4 py-14 sm:px-6">
          <div className="mb-8 flex items-center justify-center gap-2 text-center">
            <FileCheck2 className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
            <h2 className="text-2xl font-bold text-slate-900 dark:text-white">
              End-to-End Verification Pipeline
            </h2>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {WORKFLOW_STEPS.map((item) => (
              <div
                key={item.step}
                className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900"
              >
                <span className="inline-flex h-7 w-7 items-center justify-center rounded-full bg-indigo-600 text-xs font-bold text-white">
                  {item.step}
                </span>
                <h3 className="mt-3 text-sm font-semibold text-slate-900 dark:text-white">
                  {item.title}
                </h3>
                <p className="mt-1 text-xs leading-relaxed text-slate-600 dark:text-slate-400">
                  {item.text}
                </p>
              </div>
            ))}
          </div>
        </section>
      </main>
      <Footer />
    </div>
  );
}
