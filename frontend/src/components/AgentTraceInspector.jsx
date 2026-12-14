import React, { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";

const ScoreBar = ({ label, score, colorClass }) => {
  const val = typeof score === "number" ? Math.max(0, Math.min(100, score)) : 0;
  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between text-xs">
        <span className="text-slate-300 font-medium">{label}</span>
        <span className="text-white font-semibold tabular-nums">
          {typeof score === "number" ? `${val} / 100` : "N/A"}
        </span>
      </div>
      <div className="h-2 w-full rounded-full bg-slate-950/80 border border-white/10 overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-500 ${colorClass}`}
          style={{ width: `${typeof score === "number" ? val : 0}%` }}
        />
      </div>
    </div>
  );
};

const AgentTraceInspector = ({ meta }) => {
  const [open, setOpen] = useState(false);

  if (!meta) return null;

  const crag = meta.crag || {};
  const memory = meta.episodic_memory || {};
  const critic = meta.critic_panel || {};
  const nodeTrace = Array.isArray(meta.node_trace) ? meta.node_trace : [];

  return (
    <div data-html2canvas-ignore="true" className="space-y-3">
      <div className="flex justify-end">
        <button
          type="button"
          onClick={() => setOpen((prev) => !prev)}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-slate-900/80 border border-cyan-400/30 hover:border-cyan-400/60 text-cyan-300 text-xs font-semibold tracking-wider uppercase transition-colors shadow-lg"
        >
          <span>{open ? "Hide Agent Trace (VB-DAG)" : "Inspect Agent Trace (VB-DAG)"}</span>
          <span>{open ? "▲" : "▼"}</span>
        </button>
      </div>

      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            className="overflow-hidden"
          >
            <div className="bg-slate-900/80 backdrop-blur-xl border border-cyan-400/25 rounded-2xl p-6 shadow-xl space-y-6">
              {/* CRAG & Episodic Memory Strip */}
              <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-white/10">
                <div className="flex flex-wrap items-center gap-2">
                  <span
                    className={`text-xs px-2.5 py-1 rounded-full border font-medium ${
                      meta.research_mode === "live"
                        ? "bg-emerald-500/10 border-emerald-400/30 text-emerald-300"
                        : "bg-amber-500/10 border-amber-400/30 text-amber-300"
                    }`}
                  >
                    {meta.research_mode === "live" ? "Live Research" : "Degraded Research"}
                  </span>
                  <span className="text-xs px-2.5 py-1 rounded-full bg-slate-950/70 border border-white/10 text-slate-300 tabular-nums">
                    Evidence: {meta.evidence_count ?? 0}
                  </span>
                  {typeof crag.coverage_score === "number" && (
                    <span className="text-xs px-2.5 py-1 rounded-full bg-cyan-500/10 border border-cyan-400/30 text-cyan-300 tabular-nums">
                      CRAG Score: {crag.coverage_score}
                      {crag.corrective_hop_used ? " (Corrected)" : ""}
                    </span>
                  )}
                  <span className="text-xs px-2.5 py-1 rounded-full bg-purple-500/10 border border-purple-400/30 text-purple-300 tabular-nums">
                    Episodic Memory: {memory.recalled_items ?? 0} recalled / {memory.persisted_items ?? 0} saved
                  </span>
                </div>
                {typeof meta.total_latency_ms === "number" && (
                  <span className="text-xs text-slate-400 tabular-nums">
                    Total Latency: {(meta.total_latency_ms / 1000).toFixed(2)}s
                  </span>
                )}
              </div>

              {/* Pipeline Execution Timeline */}
              {nodeTrace.length > 0 && (
                <div className="space-y-3">
                  <h4 className="text-xs font-semibold tracking-wider uppercase text-cyan-400">
                    Pipeline Execution Timeline
                  </h4>
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                    {nodeTrace.map((item, idx) => (
                      <div
                        key={idx}
                        className="bg-slate-950/70 border border-white/10 rounded-xl p-3 space-y-1.5"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-semibold text-white truncate">
                            {item.node}
                          </span>
                          <span className="text-[10px] px-2 py-0.5 rounded-full bg-cyan-500/15 text-cyan-300 uppercase">
                            {item.status}
                          </span>
                        </div>
                        <div className="text-[11px] text-slate-400 truncate">{item.model}</div>
                        <div className="flex items-center justify-between text-[11px] text-slate-500 tabular-nums">
                          <span>{item.detail}</span>
                          <span>{item.latency_ms} ms</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Dual-Lens Critic Panel */}
              <div className="bg-slate-950/60 border border-white/10 rounded-xl p-4 space-y-4">
                <div className="flex items-center justify-between">
                  <h4 className="text-xs font-semibold tracking-wider uppercase text-purple-400">
                    Adversarial Dual-Lens Critic Panel
                  </h4>
                  <span className="text-[11px] text-slate-400 tabular-nums">
                    Repairs Executed: {critic.repairs_executed ?? 0}
                  </span>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <ScoreBar
                    label="Skeptical VC Critic"
                    score={critic.vc_score}
                    colorClass="bg-gradient-to-r from-cyan-400 to-blue-500"
                  />
                  <ScoreBar
                    label="Principal Architect Critic"
                    score={critic.architect_score}
                    colorClass="bg-gradient-to-r from-purple-500 to-pink-500"
                  />
                </div>
                {Array.isArray(critic.top_risks) && critic.top_risks.length > 0 && (
                  <div className="pt-2 border-t border-white/5 space-y-1.5">
                    <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                      Top Risks Identified
                    </span>
                    <ul className="space-y-1 text-xs text-slate-300 list-disc list-inside">
                      {critic.top_risks.map((risk, idx) => (
                        <li key={idx}>{risk}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};

export default AgentTraceInspector;
