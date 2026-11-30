import { Plus } from "lucide-react";
import AnswerPanel from "../components/AnswerPanel";
import CurrencyConverterBar from "../components/CurrencyConverterBar";
import EvidenceSection from "../components/EvidenceSection";
import Footer from "../components/Footer";
import ProgressTracker from "../components/ProgressTracker";
import ResearchForm from "../components/ResearchForm";

export default function ResearchPage({
  health,
  activeTask,
  isSubmitting,
  submitError,
  onStartResearch,
  onNewResearch,
  currency,
}) {
  const isRunning =
    activeTask?.status === "pending" || activeTask?.status === "running";

  return (
    <main className="flex-1 overflow-y-auto px-4 py-6 sm:px-6 md:px-10 md:py-8">
      <div className="mx-auto max-w-4xl space-y-6">
        <header className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1.5">
            {!activeTask && (
              <span className="inline-flex items-center rounded-full bg-indigo-50 px-2.5 py-0.5 text-[11px] font-semibold text-indigo-700 dark:bg-indigo-950/70 dark:text-indigo-300">
                Intelligent Web Information Retrieval
              </span>
            )}
            <h2 className="text-xl font-bold tracking-tight text-slate-900 dark:text-white sm:text-2xl">
              {activeTask ? activeTask.question : "What would you like to research?"}
            </h2>
            {activeTask?.urls?.length > 0 && (
              <div className="flex flex-wrap gap-1.5 pt-1">
                {activeTask.urls.map((url) => (
                  <span
                    key={url}
                    className="rounded-lg border border-slate-200 bg-white px-2.5 py-0.5 text-xs text-slate-600 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300"
                  >
                    {url}
                  </span>
                ))}
              </div>
            )}
            <p className="text-sm text-slate-500 dark:text-slate-400">
              {activeTask
                ? "Live browser navigation, AI extraction, and verbatim quote verification."
                : "Ask a question to search the web automatically or supply target URLs for Playwright + AI verification."}
            </p>
          </div>

          {activeTask && (
            <button
              type="button"
              onClick={onNewResearch}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 shadow-sm transition hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
            >
              <Plus className="h-3.5 w-3.5" />
              New Research
            </button>
          )}
        </header>

        {!activeTask && (
          <ResearchForm
            health={health}
            isSubmitting={isSubmitting}
            isRunning={isRunning}
            submitError={submitError}
            onSubmit={onStartResearch}
          />
        )}

        <CurrencyConverterBar
          targetCurrency={currency.targetCurrency}
          onChangeTargetCurrency={currency.setTargetCurrency}
          rates={currency.rates}
          updatedAt={currency.updatedAt}
          ratesError={currency.ratesError}
          availableCodes={currency.availableCodes}
        />

        <ProgressTracker task={activeTask} />
        <AnswerPanel
          task={activeTask}
          targetCurrency={currency.targetCurrency}
          rates={currency.rates}
        />
        <EvidenceSection
          task={activeTask}
          targetCurrency={currency.targetCurrency}
          rates={currency.rates}
        />

        <Footer compact />
      </div>
    </main>
  );
}
