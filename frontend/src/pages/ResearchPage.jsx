import AnswerPanel from "../components/AnswerPanel";
import EvidenceSection from "../components/EvidenceSection";
import ProgressTracker from "../components/ProgressTracker";
import ResearchForm from "../components/ResearchForm";

export default function ResearchPage({
  health,
  activeTask,
  isSubmitting,
  submitError,
  onStartResearch,
}) {
  const isRunning =
    activeTask?.status === "pending" || activeTask?.status === "running";

  return (
    <main className="flex-1 overflow-y-auto p-5 md:p-8">
      <div className="mx-auto max-w-4xl space-y-6">
        <header>
          <h2 className="text-xl font-bold tracking-tight text-slate-900">
            {activeTask ? activeTask.question : "Start a Web Research Investigation"}
          </h2>
          {activeTask?.urls?.length > 0 && (
            <div className="mt-2 flex flex-wrap gap-1.5">
              {activeTask.urls.map((url) => (
                <span
                  key={url}
                  className="rounded-md border border-slate-200 bg-white px-2 py-0.5 text-xs text-slate-600"
                >
                  {url}
                </span>
              ))}
            </div>
          )}
          <p className="mt-1 text-sm text-slate-500">
            WebTrace AI searches the web or inspects your provided URLs with Playwright, extracts
            facts using Gemini, and verifies every quotation against the live page text.
          </p>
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

        <ProgressTracker task={activeTask} />
        <AnswerPanel task={activeTask} />
        <EvidenceSection task={activeTask} />
      </div>
    </main>
  );
}
