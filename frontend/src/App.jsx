import { useProfile } from "./state.jsx";
import Landing from "./components/Landing.jsx";
import Triage from "./components/Triage.jsx";
import Upload from "./components/Upload.jsx";
import ProfileConfirm from "./components/ProfileConfirm.jsx";
import GapFilling from "./components/GapFilling.jsx";
import Dashboard from "./components/Dashboard.jsx";
import Conflicts from "./components/Conflicts.jsx";
import ProgramDetail from "./components/ProgramDetail.jsx";
import CobraVsAca from "./components/CobraVsAca.jsx";
import DeadlineSetup from "./components/DeadlineSetup.jsx";
import Submit from "./components/Submit.jsx";
import DemoBanner from "./components/DemoBanner.jsx";
import StepIndicator from "./components/StepIndicator.jsx";

export default function App() {
  const { screen } = useProfile();

  const screens = {
    landing: <Landing />,
    triage: <Triage />,
    upload: <Upload />,
    profile_confirm: <ProfileConfirm />,
    gap_filling: <GapFilling />,
    dashboard: <Dashboard />,
    conflicts: <Conflicts />,
    program_detail: <ProgramDetail />,
    cobra_vs_aca: <CobraVsAca />,
    deadline_setup: <DeadlineSetup />,
    submit: <Submit />,
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <DemoBanner />
      <div className="max-w-5xl mx-auto px-6 py-8">
        {screen !== "landing" && <StepIndicator current={screen} />}
        {screens[screen] ?? <Landing />}
      </div>
    </div>
  );
}
