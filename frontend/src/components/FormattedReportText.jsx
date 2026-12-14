import React from "react";

/**
 * Renders inline **bold** segments cleanly without raw markdown asterisks.
 */
function renderInlineBold(text) {
  if (!text) return null;
  const parts = String(text).split(/(\*\*[^*]+\*\*)/g);
  return parts.map((part, idx) => {
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return (
        <strong key={idx} className="font-semibold text-white">
          {part.slice(2, -2)}
        </strong>
      );
    }
    return <React.Fragment key={idx}>{part}</React.Fragment>;
  });
}

/**
 * Cleanly formats AI-generated plain text / markdown-like strings into
 * structured headings, bullet lists, numbered lists, and paragraphs.
 */
const FormattedReportText = ({ text }) => {
  if (!text || typeof text !== "string") {
    return <p className="text-slate-400 italic">No content available.</p>;
  }

  const lines = text.split(/\r?\n/);

  return (
    <div className="space-y-2.5 text-slate-300 leading-relaxed break-words text-sm sm:text-base">
      {lines.map((rawLine, idx) => {
        const line = rawLine.trim();
        if (!line) {
          return <div key={idx} className="h-1" />;
        }

        // Markdown headings (#, ##, ###) or standalone bold heading lines
        const headingMatch = line.match(/^#{1,3}\s+(.*)$/);
        if (headingMatch) {
          return (
            <h4
              key={idx}
              className="text-base sm:text-lg font-semibold text-cyan-300 pt-2 first:pt-0"
            >
              {renderInlineBold(headingMatch[1])}
            </h4>
          );
        }

        // Numbered list item: "1. ..." or "1) ..."
        const numMatch = line.match(/^(\d+)[.)]\s+(.*)$/);
        if (numMatch) {
          return (
            <div key={idx} className="flex items-start gap-2.5 pl-1">
              <span className="shrink-0 mt-0.5 w-5 h-5 rounded-md bg-cyan-500/15 border border-cyan-400/30 text-cyan-300 text-xs font-semibold flex items-center justify-center tabular-nums">
                {numMatch[1]}
              </span>
              <span className="flex-1">{renderInlineBold(numMatch[2])}</span>
            </div>
          );
        }

        // Bullet list item: "- ...", "* ...", "• ..."
        const bulletMatch = line.match(/^[-*•]\s+(.*)$/);
        if (bulletMatch) {
          return (
            <div key={idx} className="flex items-start gap-2.5 pl-1">
              <span className="shrink-0 mt-2 w-1.5 h-1.5 rounded-full bg-cyan-400" />
              <span className="flex-1">{renderInlineBold(bulletMatch[1])}</span>
            </div>
          );
        }

        return <p key={idx}>{renderInlineBold(line)}</p>;
      })}
    </div>
  );
};

export default FormattedReportText;
