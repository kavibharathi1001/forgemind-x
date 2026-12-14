import React, { useEffect, useState } from "react";
import jsPDF from "jspdf";
import html2canvas from "html2canvas";
import { motion, AnimatePresence } from "framer-motion";
import API, { API_BASE_URL, getAuthHeaders } from "../services/api";
import FormattedReportText from "../components/FormattedReportText";
import AgentTraceInspector from "../components/AgentTraceInspector";
import BlueprintSidebar from "../components/BlueprintSidebar";
import FounderCopilot from "../components/FounderCopilot";
import AuthModal from "../components/AuthModal";

const STRATEGIC_LENS_OPTIONS = [
  { label: "Auto-Diversify", value: "auto" },
  { label: "Vertical B2B", value: "Vertical B2B Workflow Automation" },
  { label: "DevTools / API", value: "Developer & API Infrastructure" },
  { label: "Mobile Micro-SaaS", value: "Mobile-First Micro-SaaS" },
  { label: "AI Marketplace", value: "AI-Native Marketplace" },
  { label: "Compliance Copilot", value: "Compliance & Risk Copilot" },
  { label: "Autonomous Ops", value: "Autonomous Operations Agent" },
];

const EXAMPLE_NICHES = [
  "AI water leak detection for smart cities",
  "Autonomous cold-chain pharma logistics",
  "Edge AI predictive maintenance for solar farms",
  "Explainable AI clinical trial matching",
];

const GENERATION_STEPS = [
  "Synthesizing venture-scale startup concept...",
  "Planning targeted market intelligence queries...",
  "Gathering live web research & evidence...",
  "Running parallel market & competitor analysis...",
  "Designing MVP product roadmap & tech stack...",
  "Crafting investor pitch & running VC verification...",
];

const CardTopAccent = () => (
  <div className="h-[1px] w-full bg-gradient-to-r from-cyan-400/70 via-blue-500/70 to-purple-500/70 mb-5 rounded-full" />
);

const VentureScoreRing = ({ rawScore }) => {
  const num = Number(rawScore) || 0;
  const normalized = num <= 10 ? Math.round(num * 10) : Math.min(100, Math.round(num));
  const radius = 38;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (normalized / 100) * circumference;

  return (
    <div className="relative flex flex-col items-center justify-center bg-slate-950/70 border border-white/10 rounded-2xl p-4 w-36 shrink-0">
      <svg className="w-24 h-24 -rotate-90" viewBox="0 0 96 96">
        <circle
          cx="48"
          cy="48"
          r={radius}
          stroke="rgba(255,255,255,0.08)"
          strokeWidth="7"
          fill="transparent"
        />
        <circle
          cx="48"
          cy="48"
          r={radius}
          stroke="url(#scoreGrad)"
          strokeWidth="7"
          strokeLinecap="round"
          fill="transparent"
          strokeDasharray={circumference}
          strokeDashoffset={strokeDashoffset}
        />
        <defs>
          <linearGradient id="scoreGrad" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#22d3ee" />
            <stop offset="100%" stopColor="#a855f7" />
          </linearGradient>
        </defs>
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center pb-3">
        <span className="text-2xl font-bold text-white tabular-nums">{normalized}</span>
        <span className="text-[10px] uppercase tracking-wider text-slate-400">/ 100</span>
      </div>
      <span className="text-[11px] font-semibold uppercase tracking-wider text-cyan-400 mt-1">
        Venture Score
      </span>
    </div>
  );
};

const Dashboard = () => {
  const [niche, setNiche] = useState("");
  const [angle, setAngle] = useState("auto");
  const [loading, setLoading] = useState(false);
  const [activeStep, setActiveStep] = useState(0);
  const [data, setData] = useState(null);
  const [meta, setMeta] = useState(null);
  const [logoDataUri, setLogoDataUri] = useState("");
  const [exportingPdf, setExportingPdf] = useState(false);
  const [error, setError] = useState("");

  // SaaS Workspace State
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [sessions, setSessions] = useState([]);
  const [sessionSearch, setSessionSearch] = useState("");
  const [starredOnly, setStarredOnly] = useState(false);
  const [activeSessionId, setActiveSessionId] = useState(null);
  const [copilotOpen, setCopilotOpen] = useState(false);
  const [copilotMessages, setCopilotMessages] = useState([]);
  const [copilotSending, setCopilotSending] = useState(false);
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [currentUser, setCurrentUser] = useState(() => {
    try {
      const raw = localStorage.getItem("forgemind_user");
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  });

  const handleLogout = () => {
    localStorage.removeItem("forgemind_token");
    localStorage.removeItem("forgemind_user");
    setCurrentUser(null);
    setActiveSessionId(null);
    setData(null);
    setMeta(null);
    setCopilotMessages([]);
    fetchSessions();
  };

  const fetchSessions = async (searchVal = sessionSearch, starredVal = starredOnly) => {
    try {
      const res = await API.get("/sessions", {
        params: { search: searchVal || undefined, starred_only: starredVal },
      });
      if (res.data?.sessions) {
        setSessions(res.data.sessions);
      }
    } catch {
      // Non-fatal if backend is offline
    }
  };

  useEffect(() => {
    fetchSessions(sessionSearch, starredOnly);
  }, [sessionSearch, starredOnly]);

  const handleSelectSession = async (sessionId) => {
    try {
      setError("");
      const res = await API.get(`/sessions/${sessionId}`);
      if (res.data?.workflow) {
        setData(res.data.workflow);
        setMeta(res.data.meta || null);
        setActiveSessionId(sessionId);
        setCopilotMessages(res.data.messages || []);
        if (res.data.session?.niche) setNiche(res.data.session.niche);
      }
    } catch {
      setError("Failed to load saved blueprint.");
    }
  };

  const handleToggleStar = async (sessionId, nextStarred) => {
    try {
      await API.patch(`/sessions/${sessionId}`, {
        is_starred: nextStarred,
      });
      fetchSessions();
    } catch {
      // ignore
    }
  };

  const handleDeleteSession = async (sessionId) => {
    try {
      await API.delete(`/sessions/${sessionId}`);
      if (activeSessionId === sessionId) {
        setActiveSessionId(null);
        setData(null);
        setMeta(null);
        setCopilotMessages([]);
      }
      fetchSessions();
    } catch {
      // ignore
    }
  };

  const handleNewBlueprint = () => {
    setActiveSessionId(null);
    setData(null);
    setMeta(null);
    setCopilotMessages([]);
    setCopilotOpen(false);
    setError("");
  };

  const handleSendCopilotMessage = async (message) => {
    if (!activeSessionId) return;
    try {
      setCopilotSending(true);
      const res = await API.post(`/sessions/${activeSessionId}/chat`, {
        message,
      });
      if (res.data?.user_message && res.data?.assistant_message) {
        setCopilotMessages((prev) => [
          ...prev,
          res.data.user_message,
          res.data.assistant_message,
        ]);
      }
    } catch (err) {
      setError(err.response?.data?.error || "Founder Copilot failed to respond.");
    } finally {
      setCopilotSending(false);
    }
  };

  // Animate 6-step stepper while loading
  useEffect(() => {
    if (!loading) {
      setActiveStep(0);
      return;
    }
    const interval = setInterval(() => {
      setActiveStep((prev) => (prev < GENERATION_STEPS.length - 1 ? prev + 1 : prev));
    }, 2400);
    return () => clearInterval(interval);
  }, [loading]);

  // Inline DiceBear SVG as data URI so html2canvas PDF export never drops it due to CORS
  useEffect(() => {
    const startupName = data?.startup_idea?.startup_name;
    if (!startupName) {
      setLogoDataUri("");
      return;
    }
    const url = `https://api.dicebear.com/9.x/shapes/svg?seed=${encodeURIComponent(startupName)}`;
    let cancelled = false;
    fetch(url)
      .then((res) => res.text())
      .then((svgText) => {
        if (!cancelled && svgText.includes("<svg")) {
          const encoded = window.btoa(unescape(encodeURIComponent(svgText)));
          setLogoDataUri(`data:image/svg+xml;base64,${encoded}`);
        }
      })
      .catch(() => {
        if (!cancelled) setLogoDataUri(url);
      });
    return () => {
      cancelled = true;
    };
  }, [data?.startup_idea?.startup_name]);

  const generateStartup = async (overrideNiche) => {
    const targetNiche = typeof overrideNiche === "string" ? overrideNiche : niche;
    if (!targetNiche.trim()) {
      setError("Please enter a startup niche to generate intelligence.");
      return;
    }
    if (typeof overrideNiche === "string") {
      setNiche(overrideNiche);
    }

    try {
      setLoading(true);
      setError("");
      setData(null);
      setMeta(null);

      const stageMap = {
        idea: 0,
        memory: 1,
        research: 2,
        analysis: 3,
        product: 4,
        pitch: 5,
        verify: 5,
      };

      // Attempt live SSE stream first; silently fall back to Axios POST /startup-workflow
      let streamedResult = null;
      try {
        const res = await fetch(`${API_BASE_URL}/startup-workflow/stream`, {
          method: "POST",
          headers: { "Content-Type": "application/json", ...getAuthHeaders() },
          body: JSON.stringify({ niche: targetNiche, angle }),
        });
        if (res.ok && res.body) {
          const reader = res.body.getReader();
          const decoder = new TextDecoder();
          let buffer = "";
          while (true) {
            const { value, done } = await reader.read();
            if (done) break;
            buffer += decoder.decode(value, { stream: true });
            const chunks = buffer.split("\n\n");
            buffer = chunks.pop() || "";
            for (const chunk of chunks) {
              const dataLine = chunk.split("\n").find((l) => l.startsWith("data: "));
              if (!dataLine) continue;
              const payload = JSON.parse(dataLine.slice(6));
              if (payload.stage && payload.stage in stageMap) {
                setActiveStep(stageMap[payload.stage]);
              }
              if (payload.result) {
                streamedResult = payload.result;
              }
            }
          }
        }
      } catch {
        streamedResult = null;
      }

      if (streamedResult?.workflow) {
        setData(streamedResult.workflow);
        setMeta(streamedResult.meta || null);
        setActiveSessionId(streamedResult.meta?.session_id || null);
        setCopilotMessages([]);
        fetchSessions();
        return;
      }

      const response = await API.post("/startup-workflow", {
        niche: targetNiche,
        angle,
      });

      const workflowData = response.data?.workflow;
      if (!workflowData) {
        setError("Invalid backend response.");
        return;
      }

      setData(workflowData);
      setMeta(response.data?.meta || null);
      setActiveSessionId(response.data?.meta?.session_id || response.data?.session_id || null);
      setCopilotMessages([]);
      fetchSessions();
    } catch (err) {
      if (err.response) {
        setError(
          err.response.data?.error ||
            err.response.data?.detail ||
            "Backend server error."
        );
      } else {
        setError("Backend connection failed. Ensure FastAPI is running on port 8000.");
      }
    } finally {
      setLoading(false);
    }
  };

  const exportPDF = async () => {
    const input = document.getElementById("report");
    if (!input) return;

    try {
      setExportingPdf(true);
      if (document.fonts?.ready) {
        await document.fonts.ready;
      }

      const canvas = await html2canvas(input, {
        scale: 2,
        useCORS: true,
        backgroundColor: "#060913",
      });

      const imgData = canvas.toDataURL("image/png");
      const pdf = new jsPDF("p", "mm", "a4");
      const pdfWidth = pdf.internal.pageSize.getWidth();
      const pageHeight = pdf.internal.pageSize.getHeight();
      const imgHeight = (canvas.height * pdfWidth) / canvas.width;

      let heightLeft = imgHeight;
      let position = 0;

      pdf.addImage(imgData, "PNG", 0, position, pdfWidth, imgHeight);
      heightLeft -= pageHeight;

      while (heightLeft > 0) {
        position = heightLeft - imgHeight;
        pdf.addPage();
        pdf.addImage(imgData, "PNG", 0, position, pdfWidth, imgHeight);
        heightLeft -= pageHeight;
      }

      pdf.save(`${data?.startup_idea?.startup_name || "startup"}_report.pdf`);
    } finally {
      setExportingPdf(false);
    }
  };

  const getHostname = (url) => {
    try {
      return new URL(url).hostname.replace(/^www\./, "");
    } catch {
      return "source";
    }
  };

  return (
    <div className="min-h-screen bg-[#060913] text-slate-100 relative overflow-x-hidden flex">
      <BlueprintSidebar
        open={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        sessions={sessions}
        activeSessionId={activeSessionId}
        search={sessionSearch}
        onSearchChange={setSessionSearch}
        starredOnly={starredOnly}
        onToggleStarredOnly={() => setStarredOnly((p) => !p)}
        onNewBlueprint={handleNewBlueprint}
        onSelectSession={handleSelectSession}
        onToggleStar={handleToggleStar}
        onDeleteSession={handleDeleteSession}
      />

      <div className="flex-1 min-w-0 relative">
      {/* Ambient Radial Mesh Glow */}
      <div className="fixed inset-0 pointer-events-none overflow-hidden">
        <div className="absolute -top-40 left-1/4 w-[520px] h-[520px] rounded-full bg-cyan-500/10 blur-[120px]" />
        <div className="absolute top-1/3 -right-32 w-[480px] h-[480px] rounded-full bg-purple-600/10 blur-[120px]" />
        <div className="absolute bottom-0 left-1/3 w-[420px] h-[420px] rounded-full bg-blue-600/10 blur-[120px]" />
      </div>

      {/* Top Workspace Bar */}
      <div
        data-html2canvas-ignore="true"
        className="relative z-20 border-b border-white/10 bg-slate-950/60 backdrop-blur-md px-4 sm:px-6 lg:px-8 py-3 flex items-center justify-between gap-3"
      >
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => setSidebarOpen((p) => !p)}
            className="text-xs px-3 py-1.5 rounded-lg bg-slate-900 border border-white/10 text-slate-300 hover:text-white hover:border-cyan-400/40 transition-colors"
          >
            {sidebarOpen ? "Hide Vault" : "Blueprint Vault"}
          </button>
          <span className="text-sm font-bold bg-gradient-to-r from-cyan-400 to-purple-400 bg-clip-text text-transparent">
            ForgeMind X
          </span>
        </div>

        <div className="flex items-center gap-2">
          {data && activeSessionId && (
            <button
              type="button"
              onClick={() => setCopilotOpen(true)}
              className="text-xs px-3.5 py-1.5 rounded-lg bg-gradient-to-r from-cyan-500/20 to-purple-500/20 border border-cyan-400/40 text-cyan-300 hover:brightness-125 font-semibold transition-all"
            >
              Ask Founder Copilot
            </button>
          )}
          {currentUser ? (
            <div className="flex items-center gap-2">
              <span className="hidden sm:inline text-xs text-slate-300 px-2.5 py-1 rounded-lg bg-slate-900 border border-white/10">
                {currentUser.email}
              </span>
              <button
                type="button"
                onClick={handleLogout}
                className="text-xs px-3 py-1.5 rounded-lg bg-slate-900 border border-white/10 text-slate-400 hover:text-white"
              >
                Sign Out
              </button>
            </div>
          ) : (
            <button
              type="button"
              onClick={() => setAuthModalOpen(true)}
              className="text-xs px-3.5 py-1.5 rounded-lg bg-slate-900 border border-white/15 hover:border-cyan-400/50 text-slate-200 font-semibold transition-colors"
            >
              Sign In
            </button>
          )}
        </div>
      </div>

      <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
        {/* Header */}
        <header className="text-center space-y-3 pt-2">
          <div className="inline-flex items-center gap-2 px-3.5 py-1 rounded-full bg-cyan-500/10 border border-cyan-400/25 text-cyan-300 text-xs font-semibold tracking-wider uppercase">
            Verified Blackboard DAG
          </div>
          <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight bg-gradient-to-r from-cyan-400 via-blue-400 to-purple-400 bg-clip-text text-transparent">
            ForgeMind X
          </h1>
          <p className="text-slate-400 text-base sm:text-lg max-w-2xl mx-auto">
            AI Startup Generator &amp; Market Intelligence Platform
          </p>
        </header>

        {/* Command Input Bar */}
        <section className="max-w-4xl mx-auto space-y-3">
          <div className="bg-slate-900/75 backdrop-blur-xl border border-white/10 rounded-2xl p-3 sm:p-4 shadow-xl">
            <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3">
              <input
                type="text"
                placeholder="Enter a startup niche (e.g., AI water leak detection)..."
                value={niche}
                onChange={(e) => setNiche(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && !loading && generateStartup()}
                className="flex-1 bg-slate-950/70 border border-white/10 rounded-xl px-4 py-3.5 text-slate-100 placeholder-slate-500 outline-none focus:border-cyan-400/60 transition-colors text-base"
              />
              <button
                onClick={() => generateStartup()}
                disabled={loading}
                className="bg-gradient-to-r from-cyan-500 via-blue-600 to-purple-600 hover:brightness-110 active:scale-[0.99] transition-all px-7 py-3.5 rounded-xl font-semibold text-white shadow-lg shadow-cyan-500/15 disabled:opacity-50 disabled:cursor-not-allowed shrink-0"
              >
                {loading ? "Generating..." : "Generate Blueprint"}
              </button>
            </div>
          </div>

          {/* Strategic Lens Selector */}
          <div className="flex flex-wrap items-center justify-center gap-1.5">
            <span className="text-xs text-slate-500 mr-1">Lens:</span>
            {STRATEGIC_LENS_OPTIONS.map((opt) => (
              <button
                key={opt.value}
                type="button"
                disabled={loading}
                onClick={() => setAngle(opt.value)}
                className={`text-xs px-2.5 py-1 rounded-lg border transition-colors ${
                  angle === opt.value
                    ? "bg-cyan-500/15 border-cyan-400/50 text-cyan-300 font-semibold"
                    : "bg-slate-900/60 border-white/10 text-slate-400 hover:text-slate-200"
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>

          {/* Example Niche Chips */}
          <div className="flex flex-wrap items-center justify-center gap-2">
            <span className="text-xs text-slate-500 mr-1">Try:</span>
            {EXAMPLE_NICHES.map((example) => (
              <button
                key={example}
                type="button"
                disabled={loading}
                onClick={() => generateStartup(example)}
                className="text-xs px-3 py-1.5 rounded-full bg-slate-900/70 border border-white/10 text-slate-300 hover:border-cyan-400/40 hover:text-cyan-300 transition-colors disabled:opacity-50"
              >
                {example}
              </button>
            ))}
          </div>

          {/* Dismissible Error Banner */}
          <AnimatePresence>
            {error && (
              <motion.div
                initial={{ opacity: 0, y: -6 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -6 }}
                className="flex items-center justify-between gap-4 bg-red-950/60 border border-red-500/40 text-red-200 rounded-xl px-4 py-3 text-sm"
              >
                <span>{error}</span>
                <button
                  type="button"
                  onClick={() => setError("")}
                  className="text-red-300 hover:text-white font-semibold text-xs uppercase tracking-wider shrink-0"
                >
                  Dismiss
                </button>
              </motion.div>
            )}
          </AnimatePresence>
        </section>

        {/* 6-Step Animated Generation Stepper */}
        {loading && (
          <motion.section
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            className="max-w-3xl mx-auto bg-slate-900/75 backdrop-blur-xl border border-white/10 rounded-2xl p-6 shadow-xl"
          >
            <CardTopAccent />
            <div className="flex items-center justify-between mb-4">
              <span className="text-xs font-semibold tracking-wider uppercase text-cyan-400">
                Multi-Agent Pipeline Active
              </span>
              <span className="text-xs text-slate-400 tabular-nums">
                Step {activeStep + 1} / {GENERATION_STEPS.length}
              </span>
            </div>
            <div className="space-y-3">
              {GENERATION_STEPS.map((label, idx) => {
                const isDone = idx < activeStep;
                const isCurrent = idx === activeStep;
                return (
                  <div
                    key={label}
                    className={`flex items-center gap-3 px-3.5 py-2.5 rounded-xl border transition-colors ${
                      isCurrent
                        ? "bg-cyan-500/10 border-cyan-400/40 text-white"
                        : isDone
                        ? "bg-emerald-500/5 border-emerald-500/25 text-slate-300"
                        : "bg-slate-950/40 border-white/5 text-slate-500"
                    }`}
                  >
                    <span
                      className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold shrink-0 ${
                        isDone
                          ? "bg-emerald-500/20 text-emerald-300"
                          : isCurrent
                          ? "bg-cyan-500/25 text-cyan-300 animate-pulse"
                          : "bg-slate-800 text-slate-500"
                      }`}
                    >
                      {isDone ? "✓" : idx + 1}
                    </span>
                    <span className="text-sm font-medium">{label}</span>
                  </div>
                );
              })}
            </div>
          </motion.section>
        )}

        {/* Executive Bento Report */}
        {data && (
          <div className="space-y-6">
            <AgentTraceInspector meta={meta} />
            <motion.div
              id="report"
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.35 }}
              className="space-y-6"
            >
            {/* Row 1: Startup Hero Banner */}
            <div className="bg-slate-900/75 backdrop-blur-xl border border-white/10 hover:border-cyan-400/35 transition-colors rounded-2xl p-6 sm:p-8 shadow-xl">
              <CardTopAccent />
              <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
                <div className="flex items-start gap-4 sm:gap-5 min-w-0">
                  {logoDataUri && (
                    <div className="w-16 h-16 rounded-2xl bg-slate-950/80 border border-cyan-400/30 p-2 shrink-0 shadow-lg shadow-cyan-500/10 flex items-center justify-center">
                      <img
                        src={logoDataUri}
                        alt={data.startup_idea?.startup_name || "Startup Logo"}
                        crossOrigin="anonymous"
                        className="w-full h-full object-contain rounded-xl"
                      />
                    </div>
                  )}
                  <div className="min-w-0 space-y-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-xs font-semibold tracking-wider uppercase text-cyan-400">
                        Venture Blueprint
                      </span>
                      {meta?.research_mode && (
                        <span
                          className={`text-[11px] px-2.5 py-0.5 rounded-full border font-medium ${
                            meta.research_mode === "live"
                              ? "bg-emerald-500/10 border-emerald-400/30 text-emerald-300"
                              : "bg-amber-500/10 border-amber-400/30 text-amber-300"
                          }`}
                        >
                          {meta.research_mode === "live"
                            ? "Live Web Research"
                            : "Preliminary AI Synthesis"}
                        </span>
                      )}
                      {meta?.verifier_status && (
                        <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-blue-500/10 border border-blue-400/30 text-blue-300 font-medium">
                          Verifier: {meta.verifier_status}
                        </span>
                      )}
                      {meta?.cache_hit && (
                        <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-purple-500/10 border border-purple-400/30 text-purple-300 font-medium">
                          Cached
                        </span>
                      )}
                    </div>
                    <h2 className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight break-words">
                      {data.startup_idea?.startup_name}
                    </h2>
                    <p className="text-cyan-300 text-base sm:text-lg leading-relaxed">
                      {data.startup_idea?.tagline}
                    </p>
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-3 self-start lg:self-center shrink-0">
                  <VentureScoreRing rawScore={data.startup_idea?.venture_score} />
                  <div data-html2canvas-ignore="true" className="flex flex-col gap-2">
                    <button
                      type="button"
                      onClick={exportPDF}
                      disabled={exportingPdf}
                      className="bg-gradient-to-r from-purple-600 to-pink-600 hover:brightness-110 transition-all px-4 py-2.5 rounded-xl font-semibold text-xs sm:text-sm text-white shadow-lg disabled:opacity-50"
                    >
                      {exportingPdf ? "Exporting..." : "Export PDF"}
                    </button>
                    <button
                      type="button"
                      onClick={() => generateStartup(niche)}
                      disabled={loading}
                      className="bg-slate-950/80 border border-cyan-400/35 hover:border-cyan-400 text-cyan-300 transition-all px-4 py-2 rounded-xl font-semibold text-xs disabled:opacity-50"
                    >
                      Generate Different Idea
                    </button>
                  </div>
                </div>
              </div>
            </div>

            {/* Row 2: Core Thesis Bento (4 symmetric cards) */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="h-full flex flex-col bg-slate-900/75 backdrop-blur-xl border border-white/10 hover:border-cyan-400/35 transition-colors rounded-2xl p-6 shadow-xl">
                <CardTopAccent />
                <span className="text-xs font-semibold tracking-wider uppercase text-rose-400 mb-2">
                  Problem
                </span>
                <p className="text-slate-300 leading-relaxed flex-1">
                  {data.startup_idea?.problem}
                </p>
              </div>

              <div className="h-full flex flex-col bg-slate-900/75 backdrop-blur-xl border border-white/10 hover:border-cyan-400/35 transition-colors rounded-2xl p-6 shadow-xl">
                <CardTopAccent />
                <span className="text-xs font-semibold tracking-wider uppercase text-emerald-400 mb-2">
                  Solution
                </span>
                <p className="text-slate-300 leading-relaxed flex-1">
                  {data.startup_idea?.solution}
                </p>
              </div>

              <div className="h-full flex flex-col bg-slate-900/75 backdrop-blur-xl border border-white/10 hover:border-cyan-400/35 transition-colors rounded-2xl p-6 shadow-xl">
                <CardTopAccent />
                <span className="text-xs font-semibold tracking-wider uppercase text-amber-400 mb-2">
                  Innovation
                </span>
                <p className="text-slate-300 leading-relaxed flex-1">
                  {data.startup_idea?.innovation}
                </p>
              </div>

              <div className="h-full flex flex-col bg-slate-900/75 backdrop-blur-xl border border-white/10 hover:border-cyan-400/35 transition-colors rounded-2xl p-6 shadow-xl space-y-4">
                <div>
                  <CardTopAccent />
                  <span className="text-xs font-semibold tracking-wider uppercase text-purple-400 block mb-2">
                    Business Model
                  </span>
                  <p className="text-slate-300 leading-relaxed">
                    {data.startup_idea?.business_model}
                  </p>
                </div>
                {data.startup_idea?.target_users?.length > 0 && (
                  <div>
                    <span className="text-[11px] font-semibold tracking-wider uppercase text-slate-400 block mb-2">
                      Target Users
                    </span>
                    <div className="flex flex-wrap gap-2">
                      {data.startup_idea.target_users.map((user, idx) => (
                        <span
                          key={idx}
                          className="text-xs px-2.5 py-1 rounded-full bg-slate-950/70 border border-white/10 text-slate-300"
                        >
                          {user}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
                {data.startup_idea?.go_to_market && (
                  <div className="pt-1 border-t border-white/5">
                    <span className="text-[11px] font-semibold tracking-wider uppercase text-slate-400 block mb-1">
                      Go-To-Market
                    </span>
                    <p className="text-sm text-slate-300">{data.startup_idea.go_to_market}</p>
                  </div>
                )}
              </div>
            </div>

            {/* Row 3: Build Blueprint */}
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
              <div className="lg:col-span-7 h-full flex flex-col bg-slate-900/75 backdrop-blur-xl border border-white/10 hover:border-cyan-400/35 transition-colors rounded-2xl p-6 shadow-xl">
                <CardTopAccent />
                <span className="text-xs font-semibold tracking-wider uppercase text-cyan-400 mb-4">
                  MVP Features
                </span>
                <div className="space-y-2.5 flex-1">
                  {data.startup_idea?.mvp_features?.map((feature, index) => (
                    <div
                      key={index}
                      className="flex items-start gap-3 bg-slate-950/60 border border-white/10 rounded-xl px-4 py-3"
                    >
                      <span className="shrink-0 w-6 h-6 rounded-lg bg-cyan-500/15 border border-cyan-400/30 text-cyan-300 text-xs font-bold flex items-center justify-center tabular-nums">
                        {index + 1}
                      </span>
                      <span className="text-slate-200 text-sm sm:text-base leading-relaxed">
                        {feature}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="lg:col-span-5 h-full flex flex-col bg-slate-900/75 backdrop-blur-xl border border-white/10 hover:border-cyan-400/35 transition-colors rounded-2xl p-6 shadow-xl">
                <CardTopAccent />
                <span className="text-xs font-semibold tracking-wider uppercase text-purple-400 mb-4">
                  Recommended Tech Stack
                </span>
                <div className="flex flex-wrap gap-2.5 content-start">
                  {data.startup_idea?.tech_stack?.map((tech, index) => (
                    <span
                      key={index}
                      className="px-3.5 py-2 rounded-xl bg-gradient-to-r from-blue-600/25 to-purple-600/25 border border-blue-400/30 text-slate-100 text-sm font-medium"
                    >
                      {tech}
                    </span>
                  ))}
                </div>
              </div>
            </div>

            {/* Row 4: Intelligence & Strategy Reports */}
            <div className="bg-slate-900/75 backdrop-blur-xl border border-white/10 hover:border-cyan-400/35 transition-colors rounded-2xl p-6 sm:p-8 shadow-xl">
              <CardTopAccent />
              <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
                <span className="text-xs font-semibold tracking-wider uppercase text-emerald-400">
                  Market Analysis
                </span>
                {(!data.market_analysis?.sources ||
                  data.market_analysis.sources.length === 0) && (
                  <span className="text-xs px-2.5 py-1 rounded-full bg-amber-500/10 border border-amber-400/30 text-amber-300">
                    Preliminary AI synthesis (no live sources)
                  </span>
                )}
              </div>

              <FormattedReportText text={data.market_analysis?.analysis} />

              {data.market_analysis?.sources?.length > 0 && (
                <div className="mt-6 pt-5 border-t border-white/10">
                  <h3 className="text-xs font-semibold tracking-wider uppercase text-cyan-400 mb-3">
                    Verified Research Sources
                  </h3>
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                    {data.market_analysis.sources.map((source, index) => (
                      <a
                        key={index}
                        href={source.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="group flex flex-col justify-between gap-2 bg-slate-950/60 border border-white/10 hover:border-cyan-400/40 rounded-xl p-3.5 transition-colors"
                      >
                        <span className="text-sm text-slate-200 group-hover:text-cyan-300 font-medium line-clamp-2">
                          {source.title || source.url}
                        </span>
                        <span className="text-[11px] text-slate-400 bg-slate-900/90 border border-white/10 rounded-md px-2 py-0.5 self-start">
                          {getHostname(source.url)} ↗
                        </span>
                      </a>
                    ))}
                  </div>
                </div>
              )}
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="h-full flex flex-col bg-slate-900/75 backdrop-blur-xl border border-white/10 hover:border-cyan-400/35 transition-colors rounded-2xl p-6 shadow-xl">
                <CardTopAccent />
                <span className="text-xs font-semibold tracking-wider uppercase text-rose-400 mb-4">
                  Competitor Analysis
                </span>
                <div className="flex-1">
                  <FormattedReportText text={data.competitor_analysis} />
                </div>
              </div>

              <div className="h-full flex flex-col bg-slate-900/75 backdrop-blur-xl border border-white/10 hover:border-cyan-400/35 transition-colors rounded-2xl p-6 shadow-xl">
                <CardTopAccent />
                <span className="text-xs font-semibold tracking-wider uppercase text-amber-400 mb-4">
                  Product Plan
                </span>
                <div className="flex-1">
                  <FormattedReportText text={data.product_plan} />
                </div>
              </div>
            </div>

            {/* Investor Pitch Highlight Card */}
            <div className="bg-gradient-to-br from-purple-950/50 via-slate-900/80 to-cyan-950/50 backdrop-blur-xl border border-purple-400/30 hover:border-cyan-400/45 transition-colors rounded-2xl p-6 sm:p-8 shadow-xl">
              <CardTopAccent />
              <span className="text-xs font-semibold tracking-wider uppercase text-pink-400 block mb-4">
                Investor Pitch
              </span>
              <FormattedReportText text={data.pitch} />
            </div>

            <footer className="text-center py-6 text-xs text-slate-500">
              Built with Groq AI &bull; ForgeMind X &bull; Verified Blackboard DAG
            </footer>
            </motion.div>
          </div>
        )}
      </div>
      </div>

      <FounderCopilot
        open={copilotOpen}
        onClose={() => setCopilotOpen(false)}
        startupName={data?.startup_idea?.startup_name}
        messages={copilotMessages}
        sending={copilotSending}
        onSendMessage={handleSendCopilotMessage}
      />

      <AuthModal
        open={authModalOpen}
        onClose={() => setAuthModalOpen(false)}
        onAuthSuccess={(user) => {
          setCurrentUser(user);
          fetchSessions();
        }}
      />
    </div>
  );
};

export default Dashboard;
