import React, { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import FormattedReportText from "./FormattedReportText";

const STARTER_PROMPTS = [
  "30-day first 10 customers plan",
  "Pricing & unit economics critique",
  "How do we beat the top competitor?",
  "Cold outreach email to beta users",
];

const FounderCopilot = ({
  open,
  onClose,
  startupName,
  messages,
  sending,
  onSendMessage,
}) => {
  const [input, setInput] = useState("");

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!input.trim() || sending) return;
    onSendMessage(input.trim());
    setInput("");
  };

  return (
    <AnimatePresence>
      {open && (
        <motion.aside
          data-html2canvas-ignore="true"
          initial={{ x: "100%" }}
          animate={{ x: 0 }}
          exit={{ x: "100%" }}
          transition={{ type: "spring", damping: 28, stiffness: 280 }}
          className="fixed top-0 right-0 z-50 h-screen w-full sm:w-[420px] bg-slate-950/95 backdrop-blur-xl border-l border-cyan-400/25 shadow-2xl flex flex-col"
        >
          <div className="p-4 border-b border-white/10 flex items-center justify-between gap-3">
            <div className="min-w-0">
              <span className="text-[11px] font-semibold tracking-wider uppercase text-cyan-400 block">
                AI Founder Copilot
              </span>
              <h3 className="text-sm font-bold text-white truncate">
                {startupName || "Active Blueprint"}
              </h3>
            </div>
            <button
              type="button"
              onClick={onClose}
              className="text-xs px-2.5 py-1 rounded-lg bg-slate-900 border border-white/10 text-slate-300 hover:text-white"
            >
              Close
            </button>
          </div>

          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {messages.length === 0 && (
              <div className="space-y-3">
                <p className="text-xs text-slate-400 leading-relaxed">
                  Ask anything about GTM, pricing, architecture, or investor objections for this blueprint:
                </p>
                <div className="flex flex-wrap gap-2">
                  {STARTER_PROMPTS.map((prompt) => (
                    <button
                      key={prompt}
                      type="button"
                      disabled={sending}
                      onClick={() => onSendMessage(prompt)}
                      className="text-left text-xs px-3 py-2 rounded-xl bg-slate-900/80 border border-white/10 hover:border-cyan-400/40 text-slate-200 transition-colors"
                    >
                      {prompt}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {messages.map((m, idx) => (
              <div
                key={m.id || idx}
                className={`rounded-2xl p-3.5 text-sm ${
                  m.role === "user"
                    ? "bg-cyan-500/15 border border-cyan-400/30 text-white ml-8"
                    : "bg-slate-900/85 border border-white/10 text-slate-200 mr-4"
                }`}
              >
                {m.role === "user" ? (
                  <p className="leading-relaxed">{m.content}</p>
                ) : (
                  <FormattedReportText text={m.content} />
                )}
              </div>
            ))}

            {sending && (
              <div className="bg-slate-900/85 border border-white/10 rounded-2xl p-3.5 mr-4">
                <div className="h-3 w-2/3 bg-cyan-400/20 rounded animate-pulse mb-2" />
                <div className="h-3 w-1/2 bg-purple-400/20 rounded animate-pulse" />
              </div>
            )}
          </div>

          <form onSubmit={handleSubmit} className="p-3 border-t border-white/10 flex gap-2">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask your Founder Copilot..."
              className="flex-1 bg-slate-900/80 border border-white/10 rounded-xl px-3.5 py-2.5 text-sm text-white placeholder-slate-500 outline-none focus:border-cyan-400/60"
            />
            <button
              type="submit"
              disabled={sending || !input.trim()}
              className="px-4 py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-purple-600 text-white text-xs font-semibold disabled:opacity-50"
            >
              Send
            </button>
          </form>
        </motion.aside>
      )}
    </AnimatePresence>
  );
};

export default FounderCopilot;
