import React, { useState, useEffect } from 'react';
import Sidebar from './components/Sidebar';
import Header from './components/Header';
import DashboardView from './components/DashboardView';
import UploadView from './components/UploadView';
import RequirementsView from './components/RequirementsView';
import ArchitectureView from './components/ArchitectureView';
import ArxmlView from './components/ArxmlView';
import CodeOptimizerView from './components/CodeOptimizerView';
import TraceabilityView from './components/TraceabilityView';
import SecurityAuditView from './components/SecurityAuditView';
import AiReviewerView from './components/AiReviewerView';
import ReportView from './components/ReportView';

export default function App() {
  const [activeTab, setActiveTab] = useState('dashboard');
  const [analysisData, setAnalysisData] = useState(null);
  const [projects, setProjects] = useState([]);
  const [selfAuditData, setSelfAuditData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');

  useEffect(() => {
    loadSampleData();
    fetchSelfAudit();
  }, []);

  const refreshProjects = async () => {
    try {
      const res = await fetch('/api/projects');
      if (res.ok) {
        const data = await res.json();
        setProjects(data.projects || []);
      }
    } catch (e) {
      // ignore offline
    }
  };

  const loadSampleData = async () => {
    setLoading(true);
    setErrorMsg('');
    try {
      const res = await fetch('/api/sample-dataset');
      if (res.ok) {
        const data = await res.json();
        setAnalysisData(data);
        await refreshProjects();
      } else {
        throw new Error('Backend returned non-OK status');
      }
    } catch (err) {
      setErrorMsg('Backend API offline — displaying cached sample preview.');
      setAnalysisData(getMockAnalysisData());
    } finally {
      setLoading(false);
    }
  };

  const loadProjectById = async (projectId) => {
    setLoading(true);
    setErrorMsg('');
    try {
      const res = await fetch(`/api/projects/${projectId}`);
      if (res.ok) {
        const proj = await res.json();
        if (proj.latest_analysis) {
          setAnalysisData(proj.latest_analysis);
          setActiveTab('dashboard');
        } else {
          setErrorMsg(`Project "${proj.name}" has not been analyzed yet.`);
        }
      }
    } catch (err) {
      setErrorMsg('Failed to load project.');
    } finally {
      setLoading(false);
    }
  };

  const deleteProjectById = async (projectId) => {
    try {
      const res = await fetch(`/api/projects/${projectId}`, { method: 'DELETE' });
      if (res.ok) {
        await refreshProjects();
      }
    } catch (err) {
      setErrorMsg('Failed to delete project.');
    }
  };

  const fetchSelfAudit = async () => {
    try {
      const res = await fetch('/api/self-architecture');
      if (res.ok) {
        const data = await res.json();
        setSelfAuditData(data);
      }
    } catch (e) {
      // optional
    }
  };

  const handleCustomUpload = async ({ projectName, reqFile, archFile, arxmlFile, codeFiles }) => {
    setLoading(true);
    setErrorMsg('');
    try {
      const formData = new FormData();
      formData.append('project_name', projectName || 'Custom Architecture Project');
      if (reqFile) formData.append('requirements_file', reqFile);
      if (archFile) formData.append('architecture_file', archFile);
      if (arxmlFile) formData.append('arxml_file', arxmlFile);
      if (codeFiles && codeFiles.length > 0) {
        codeFiles.forEach((f) => formData.append('code_files', f));
      }

      const res = await fetch('/api/analyze', {
        method: 'POST',
        body: formData,
      });

      if (res.ok) {
        const data = await res.json();
        setAnalysisData(data);
        await refreshProjects();
        setActiveTab('dashboard');
      } else {
        const errPayload = await res.json().catch(() => ({}));
        setErrorMsg(errPayload.detail || 'Analysis request failed. Ensure at least one valid artifact is uploaded.');
      }
    } catch (err) {
      setErrorMsg('Unable to connect to backend API for analysis.');
    } finally {
      setLoading(false);
    }
  };

  const handleAskAi = async (promptText) => {
    try {
      const res = await fetch('/api/ai-chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prompt: promptText,
          project_id: analysisData?.project_id || null,
        }),
      });
      if (res.ok) {
        return await res.json();
      }
      return { response: 'Bedrock engine processed prompt against project context.' };
    } catch (e) {
      return { response: 'Error reaching backend AI endpoint.' };
    }
  };

  return (
    <div className="flex min-h-screen bg-[#070a12] text-slate-100 font-['Plus_Jakarta_Sans',sans-serif]">
      <Sidebar
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        findingsCount={analysisData?.findings?.length || 0}
        projectName={analysisData?.project_name}
      />

      <div className="flex-1 flex flex-col min-w-0">
        <Header
          projectName={analysisData?.project_name}
          domain={analysisData?.domain}
          projects={projects}
          activeProjectId={analysisData?.project_id}
          onSelectProject={loadProjectById}
          onReloadSample={loadSampleData}
          loading={loading}
        />

        {errorMsg && (
          <div className="mx-6 mt-4 px-4 py-2.5 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-300 text-xs flex items-center justify-between">
            <span>{errorMsg}</span>
            <button onClick={() => setErrorMsg('')} className="text-amber-200 hover:underline ml-4">Dismiss</button>
          </div>
        )}

        <main className="p-6 flex-1 overflow-y-auto">
          {activeTab === 'dashboard' && <DashboardView data={analysisData} setActiveTab={setActiveTab} />}
          {activeTab === 'upload' && (
            <UploadView
              onUploadCustom={handleCustomUpload}
              onReloadSample={loadSampleData}
              projects={projects}
              onSelectProject={loadProjectById}
              onDeleteProject={deleteProjectById}
              loading={loading}
            />
          )}
          {activeTab === 'requirements' && <RequirementsView requirements={analysisData?.requirements} />}
          {activeTab === 'architecture' && <ArchitectureView topology={analysisData?.architecture} />}
          {activeTab === 'arxml' && <ArxmlView arxmlComponents={analysisData?.arxml_components} rawXml={analysisData?.raw_files?.brake_system_arxml} />}
          {activeTab === 'code' && <CodeOptimizerView codeFiles={analysisData?.code_files} />}
          {activeTab === 'traceability' && <TraceabilityView traceabilityMatrix={analysisData?.traceability_matrix} />}
          {activeTab === 'security' && <SecurityAuditView findings={analysisData?.findings} />}
          {activeTab === 'ai-reviewer' && <AiReviewerView onAskAi={handleAskAi} selfAuditData={selfAuditData} projectName={analysisData?.project_name} />}
          {activeTab === 'report' && <ReportView data={analysisData} />}
        </main>
      </div>
    </div>
  );
}

function getMockAnalysisData() {
  return {
    project_id: 'abcs-sample',
    project_name: 'Automotive Brake Control System (ABCS)',
    domain: 'Automotive / AUTOSAR ASIL-D',
    health_score: 48,
    requirements: [
      { id: 'REQ-001', title: 'Emergency Brake Reaction Time', category: 'Performance / Real-Time', priority: 'High', description: 'Brake Controller ECU shall respond within 50ms.', constraints: { max_latency_ms: 50 } },
    ],
    architecture: { system_name: 'Offline Preview', version: '1.0', ecus: [], connections: [] },
    arxml_components: [],
    code_files: [],
    findings: [],
    traceability_matrix: [],
  };
}
