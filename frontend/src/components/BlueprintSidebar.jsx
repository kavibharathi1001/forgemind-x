import React from "react";

const BlueprintSidebar = ({
  open,
  onClose,
  sessions,
  activeSessionId,
  search,
  onSearchChange,
  starredOnly,
  onToggleStarredOnly,
  onNewBlueprint,
  onSelectSession,
  onToggleStar,
  onDeleteSession,
}) => {
  if (!open) return null;

  return (
    <aside
      data-html2canvas-ignore="true"
      className="fixed lg:sticky top-0 left-0 z-40 h-screen w-72 shrink-0 bg-slate-950/95 backdrop-blur-xl border-r border-white/10 flex flex-col"
    >
      <div className="p-4 border-b border-white/10 flex items-center justify-between gap-2">
        <span className="text-xs font-semibold tracking-wider uppercase text-cyan-400">
          Blueprint Vault
        </span>
        <button
          type="button"
          onClick={onClose}
          className="lg:hidden text-xs text-slate-400 hover:text-white px-2 py-1 rounded-lg border border-white/10"
        >
          Close
        </button>
      </div>

      <div className="p-3 space-y-2.5 border-b border-white/10">
        <button
          type="button"
          onClick={onNewBlueprint}
          className="w-full py-2.5 px-3 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:brightness-110 text-white text-xs font-semibold tracking-wide shadow-lg shadow-cyan-500/15 transition-all"
        >
          + New Blueprint
        </button>

        <input
          type="text"
          value={search}
          onChange={(e) => onSearchChange(e.target.value)}
          placeholder="Search saved blueprints..."
          className="w-full bg-slate-900/80 border border-white/10 rounded-lg px-3 py-2 text-xs text-slate-200 placeholder-slate-500 outline-none focus:border-cyan-400/50"
        />

        <button
          type="button"
          onClick={onToggleStarredOnly}
          className={`w-full flex items-center justify-between px-3 py-1.5 rounded-lg text-xs border transition-colors ${
            starredOnly
              ? "bg-amber-500/15 border-amber-400/40 text-amber-300"
              : "bg-slate-900/60 border-white/10 text-slate-400 hover:text-slate-200"
          }`}
        >
          <span>Starred Only</span>
          <span>{starredOnly ? "★" : "☆"}</span>
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-3 space-y-2">
        {sessions.length === 0 ? (
          <p className="text-xs text-slate-500 text-center py-8">
            No saved blueprints yet.
          </p>
        ) : (
          sessions.map((s) => {
            const isActive = s.id === activeSessionId;
            return (
              <div
                key={s.id}
                onClick={() => onSelectSession(s.id)}
                className={`group cursor-pointer rounded-xl p-3 border transition-all space-y-1.5 ${
                  isActive
                    ? "bg-cyan-500/10 border-cyan-400/40"
                    : "bg-slate-900/60 border-white/10 hover:border-white/25"
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <h4 className="text-xs font-semibold text-white line-clamp-1">
                    {s.startup_name || s.niche}
                  </h4>
                  <div className="flex items-center gap-1 shrink-0">
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        onToggleStar(s.id, !s.is_starred);
                      }}
                      className={`text-xs px-1 ${
                        s.is_starred ? "text-amber-400" : "text-slate-500 hover:text-amber-300"
                      }`}
                      title="Star blueprint"
                    >
                      {s.is_starred ? "★" : "☆"}
                    </button>
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        onDeleteSession(s.id);
                      }}
                      className="text-xs text-slate-500 hover:text-rose-400 px-1"
                      title="Delete blueprint"
                    >
                      ×
                    </button>
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="text-[10px] px-2 py-0.5 rounded-full bg-slate-950/80 border border-white/10 text-slate-300 truncate max-w-[130px]">
                    {s.niche}
                  </span>
                  <span className="text-[10px] px-2 py-0.5 rounded-full bg-cyan-500/10 border border-cyan-400/25 text-cyan-300 tabular-nums">
                    Score {s.venture_score <= 10 ? s.venture_score * 10 : s.venture_score}
                  </span>
                </div>

                {s.strategic_angle && (
                  <p className="text-[10px] text-purple-300/90 truncate">
                    {s.strategic_angle}
                  </p>
                )}
              </div>
            );
          })
        )}
      </div>
    </aside>
  );
};

export default BlueprintSidebar;
