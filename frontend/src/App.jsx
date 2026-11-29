import Sidebar from "./components/Sidebar";
import { useResearch } from "./hooks/useResearch";
import ResearchPage from "./pages/ResearchPage";

export default function App() {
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
    <div className="flex min-h-screen flex-col bg-slate-50 md:h-screen md:flex-row">
      <Sidebar
        health={health}
        healthError={healthError}
        history={history}
        activeTaskId={activeTask?.task_id}
        onNewResearch={startNewResearch}
        onSelectTask={selectTask}
        onDeleteTask={removeTask}
      />
      <ResearchPage
        health={health}
        activeTask={activeTask}
        isSubmitting={isSubmitting}
        submitError={submitError}
        onStartResearch={launchResearch}
      />
    </div>
  );
}
