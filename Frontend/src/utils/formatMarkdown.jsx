import React from "react";

function renderInline(text) {
  const parts = String(text).split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return parts.map((part, i) => {
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return <strong key={i} style={{ color: "#0f1117", fontWeight: 600 }}>{part.slice(2, -2)}</strong>;
    }
    if (part.startsWith("`") && part.endsWith("`") && part.length > 2) {
      return (
        <code
          key={i}
          style={{
            background: "#eef2ff",
            color: "#1e40af",
            padding: "1px 5px",
            borderRadius: "4px",
            fontSize: "0.9em",
            fontFamily: "monospace",
          }}
        >
          {part.slice(1, -1)}
        </code>
      );
    }
    return <React.Fragment key={i}>{part}</React.Fragment>;
  });
}

function parseTableCells(line) {
  return line
    .trim()
    .replace(/^\|/, "")
    .replace(/\|$/, "")
    .split("|")
    .map((c) => c.trim());
}

function isSeparatorRow(line) {
  return /^\|?(\s*:?-+:?\s*\|)+\s*:?-+:?\s*\|?$/.test(line.trim());
}

export default function FormattedMarkdown({ text }) {
  if (!text) return null;
  const lines = String(text).split(/\r?\n/);
  const blocks = [];
  let listItems = [];
  let tableRows = [];

  const flushList = (keyPrefix) => {
    if (listItems.length > 0) {
      blocks.push(
        <ul key={`${keyPrefix}-list`} style={{ margin: "6px 0 10px", paddingLeft: "20px", color: "#1f2937" }}>
          {listItems.map((item, idx) => (
            <li key={idx} style={{ marginBottom: "4px", lineHeight: "1.55" }}>{renderInline(item)}</li>
          ))}
        </ul>
      );
      listItems = [];
    }
  };

  const flushTable = (keyPrefix) => {
    if (tableRows.length === 0) return;
    const headerCells = parseTableCells(tableRows[0]);
    const bodyRows = tableRows
      .slice(1)
      .filter((r) => !isSeparatorRow(r))
      .map(parseTableCells);

    blocks.push(
      <div key={`${keyPrefix}-table`} className="table-wrap" style={{ margin: "10px 0 14px" }}>
        <table>
          <thead>
            <tr>
              {headerCells.map((cell, ci) => (
                <th key={ci}>{renderInline(cell)}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {bodyRows.map((row, ri) => (
              <tr key={ri}>
                {headerCells.map((_, ci) => (
                  <td key={ci}>{renderInline(row[ci] ?? "—")}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
    tableRows = [];
  };

  lines.forEach((rawLine, idx) => {
    const line = rawLine.trim();
    if (!line) {
      flushList(idx);
      flushTable(idx);
      return;
    }

    if (line.startsWith("|") && line.includes("|")) {
      flushList(idx);
      tableRows.push(line);
      return;
    }

    flushTable(idx);

    const bulletMatch = line.match(/^(?:[-*]|\d+\.)\s+(.+)$/);
    if (bulletMatch) {
      listItems.push(bulletMatch[1]);
      return;
    }

    flushList(idx);

    const headingMatch = line.match(/^#{1,4}\s+(.+)$/);
    if (headingMatch) {
      blocks.push(
        <div key={`h-${idx}`} style={{ fontSize: "14px", fontWeight: 700, color: "#0f1117", margin: "10px 0 4px" }}>
          {renderInline(headingMatch[1])}
        </div>
      );
      return;
    }

    blocks.push(
      <p key={`p-${idx}`} style={{ margin: "0 0 8px", fontSize: "14px", color: "#1f2937", lineHeight: "1.6" }}>
        {renderInline(line)}
      </p>
    );
  });

  flushList("end");
  flushTable("end");

  return <div>{blocks}</div>;
}
