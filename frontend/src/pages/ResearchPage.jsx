import { Component } from "react";
import { FolderKanban, Plus } from "lucide-react";
import AnswerPanel from "../components/AnswerPanel";
import CurrencyConverterBar from "../components/CurrencyConverterBar";
import EvidenceAnalysisSection from "../components/EvidenceAnalysisSection";
import EvidenceSection from "../components/EvidenceSection";
import FollowUpChat from "../components/FollowUpChat";
import Footer from "../components/Footer";
import KnowledgeGraphSection from "../components/KnowledgeGraphSection";
import ProgressTracker from "../components/ProgressTracker";
import ResearchForm from "../components/ResearchForm";
import SourceQualitySection from "../components/SourceQualitySection";
import TimelineSection from "../components/TimelineSection";

class ResultsErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, message: "" };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, message: error?.message || "Unexpected rendering error." };
  }

  componentDidUpdate(prevProps) {
    if (prevProps.resetKey !== this.props.resetKey && this.state.hasError) {
      this.setState({ hasError: false, message: "" });
    }
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="rounded-2xl border border-rose-200 bg-rose-50 p-5 text-sm text-rose-700 dark:border-rose-900/60 dark:bg-rose-950/40 dark:text-rose-300">
          <p className="font-semibold">Unable to render this section cleanly.</p>
          <p className="mt-1 text-xs opacity-90">{this.state.message}</p>
        </div>
      );
    }
    return this.props.children;
  }
}

export default function ResearchPage({
  health,
  healthError,
  checkingHealth,
  onRetryHealth,
  collections = [],
  selectedCollectionFilter = "ALL",
  activeTask,
  isSubmitting,
  submitError,
  onStartResearch,
  onNewResearch,
  onAssignCollection,
  onAskFollowUp,
  currency,
}) {
  const isRunning =
    activeTask?.status === "pending" || activeTask?.status === "running";

  const defaultCol =
    selectedCollectionFilter !== "ALL" && selectedCollectionFilter !== "UNASSIGNED"
      ? selectedCollectionFilter
      : "";

  return (
    <main className="flex flex-1 flex-col overflow-y-auto">
      <div className="mx-auto w-full max-w-4xl flex-1 space-y-6 px-4 py-6 sm:px-6 md:px-10 md:py-8">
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
            <div className="flex flex-wrap items-center gap-2">
              {collections.length > 0 && onAssignCollection && (
                <label className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-600 shadow-sm dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300">
                  <FolderKanban className="h-3.5 w-3.5 text-indigo-500" />
                  <select
                    aria-label="Assign task collection"
                    value={activeTask.collection_id || ""}
                    onChange={(e) =>
                      onAssignCollection(activeTask.task_id, e.target.value || null)
                    }
                    className="bg-transparent text-xs font-medium text-slate-800 focus:outline-none dark:text-slate-100"
                  >
                    <option value="">No collection</option>
                    {collections.map((c) => (
                      <option key={c.collection_id} value={c.collection_id}>
                        {c.name}
                      </option>
                    ))}
                  </select>
                </label>
              )}

              <button
                type="button"
                onClick={onNewResearch}
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 shadow-sm transition hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
              >
                <Plus className="h-3.5 w-3.5" />
                New Research
              </button>
            </div>
          )}
        </header>

        {!activeTask && (
          <ResearchForm
            health={health}
            healthError={healthError}
            checkingHealth={checkingHealth}
            onRetryHealth={onRetryHealth}
            collections={collections}
            defaultCollectionId={defaultCol}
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

        <ResultsErrorBoundary resetKey={activeTask?.task_id}>
          <ProgressTracker task={activeTask} />
          <AnswerPanel
            task={activeTask}
            targetCurrency={currency.targetCurrency}
            rates={currency.rates}
          />
          <FollowUpChat
            task={activeTask}
            health={health}
            healthError={healthError}
            checkingHealth={checkingHealth}
            onRetryHealth={onRetryHealth}
            onAskFollowUp={onAskFollowUp}
            targetCurrency={currency.targetCurrency}
            rates={currency.rates}
          />
          <EvidenceAnalysisSection
            task={activeTask}
            targetCurrency={currency.targetCurrency}
            rates={currency.rates}
          />
          <KnowledgeGraphSection task={activeTask} />
          <TimelineSection task={activeTask} />
          <SourceQualitySection task={activeTask} />
          <EvidenceSection
            task={activeTask}
            targetCurrency={currency.targetCurrency}
            rates={currency.rates}
          />
        </ResultsErrorBoundary>
      </div>

      <Footer />
    </main>
  );
}
