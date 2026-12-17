import { BrowserRouter, Route, Routes } from "react-router-dom";
import Navbar from "@/components/Navbar";
import BoqReportPage from "@/pages/BoqReportPage";
import DrawingViewerPage from "@/pages/DrawingViewerPage";
import HomePage from "@/pages/HomePage";
import ProjectWorkspacePage from "@/pages/ProjectWorkspacePage";
import ProjectsPage from "@/pages/ProjectsPage";
import RatesPage from "@/pages/RatesPage";
import RoadmapPage from "@/pages/RoadmapPage";
import RulesPage from "@/pages/RulesPage";

export default function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-[#0b1120] text-slate-100">
        <Navbar />
        <main className="mx-auto max-w-7xl px-4 py-6">
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/projects" element={<ProjectsPage />} />
            <Route path="/projects/:id" element={<ProjectWorkspacePage />} />
            <Route path="/viewer/:drawingId" element={<DrawingViewerPage />} />
            <Route path="/rates" element={<RatesPage />} />
            <Route path="/rules" element={<RulesPage />} />
            <Route path="/boq/:reportId" element={<BoqReportPage />} />
            <Route path="/roadmap" element={<RoadmapPage />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}
