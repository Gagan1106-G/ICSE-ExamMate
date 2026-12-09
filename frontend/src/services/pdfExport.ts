export interface PdfCard {
  badge?: string;
  title?: string;
  meta?: string[];
  content?: string;
  note?: string;
  related?: PdfCard[];
}

export interface PdfSection {
  heading: string;
  items?: string[];
  content?: string;
  cards?: PdfCard[];
}

function escapeHtml(value: string): string {
  return value
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

/**
 * Keep common LaTeX-style math readable in browser-generated PDFs.
 * Unknown commands are retained instead of being silently removed.
 */
export function preserveMathText(value: string): string {
  let text = value || "";
  const replacements: Record<string, string> = {
    "\\times": "×", "\\cdot": "·", "\\div": "÷", "\\pm": "±",
    "\\leq": "≤", "\\le": "≤", "\\geq": "≥", "\\ge": "≥",
    "\\neq": "≠", "\\approx": "≈", "\\pi": "π", "\\theta": "θ",
    "\\alpha": "α", "\\beta": "β", "\\gamma": "γ", "\\delta": "δ",
    "\\infty": "∞", "\\angle": "∠", "\\degree": "°", "\\circ": "°",
    "\\rightarrow": "→", "\\Rightarrow": "⇒", "\\leftarrow": "←",
    "\\therefore": "∴", "\\because": "∵", "\\sqrt": "√",
    "\\parallel": "∥", "\\perp": "⊥", "\\cong": "≅", "\\sim": "∼",
    "\\triangle": "△", "\\sum": "∑", "\\prod": "∏", "\\int": "∫",
    "\\in": "∈", "\\notin": "∉", "\\subset": "⊂", "\\subseteq": "⊆",
    "\\cup": "∪", "\\cap": "∩", "\\emptyset": "∅",
    "\\left": "", "\\right": "", "\\displaystyle": "", "\\textstyle": "",
    "\\quad": "    ", "\\qquad": "        ", "\\,": " ", "\\;": " ",
  };
  // Replace longer commands first so \in does not corrupt \infty/\notin,
  // and \subset does not corrupt \subseteq.
  for (const [source, target] of Object.entries(replacements).sort(([left], [right]) => right.length - left.length)) {
    text = text.replaceAll(source, target);
  }
  // Convert common symbol-set notation without stripping its mathematical content.
  text = text.replace(/\\mathbb\s*\{\s*R\s*\}/g, "ℝ")
    .replace(/\\mathbb\s*\{\s*N\s*\}/g, "ℕ")
    .replace(/\\mathbb\s*\{\s*Z\s*\}/g, "ℤ")
    .replace(/\\mathbb\s*\{\s*Q\s*\}/g, "ℚ");
  // Keep the text inside common LaTeX formatting wrappers.
  text = text.replace(/\\(?:mathrm|mathbf|mathit|mathsf|operatorname|text)\s*\{([^{}]*)\}/g, "$1");
  text = text.replace(/\\overline\s*\{([^{}]+)\}/g, "$1\u0305")
    .replace(/\\vec\s*\{([^{}]+)\}/g, "$1⃗")
    .replace(/\\hat\s*\{([^{}]+)\}/g, "$1̂");
  // Resolve simple/nested fractions from the innermost braces outward.
  for (let index = 0; index < 6; index += 1) {
    const previous = text;
    text = text.replace(/\\(?:dfrac|tfrac|frac)\s*\{([^{}]+)\}\s*\{([^{}]+)\}/g, "($1)/($2)");
    text = text.replace(/\\sqrt\s*\[([^\]]+)\]\s*\{([^{}]+)\}/g, "$1√($2)");
    text = text.replace(/√\s*\{([^{}]+)\}/g, "√($1)");
    text = text.replace(/\^\s*\{([^{}]+)\}/g, "^($1)");
    text = text.replace(/_\s*\{([^{}]+)\}/g, "_($1)");
    if (text === previous) break;
  }
  // Array/matrix environment markers carry no visible content; cell separators
  // and row breaks remain as readable text/line breaks.
  const hasMatrixEnvironment = /\\begin\s*\{(?:array|matrix|pmatrix|bmatrix)\}/.test(text);
  text = text.replace(/\\(?:begin|end)\s*\{(?:aligned|array|matrix|pmatrix|bmatrix|cases)\}/g, "");
  if (hasMatrixEnvironment) text = text.replace(/\s*&\s*/g, "   │   ");
  text = text.replace(/\\\\/g, "\n");
  text = text.replace(/\$\$?/g, "");
  text = text.replace(/\\\(|\\\)|\\\[|\\\]/g, "");
  return text;
}

/**
 * Opens a self-contained, print-optimised study pack. The browser's print
 * dialog lets the student choose "Save as PDF"; no third-party renderer or
 * network request is required. Math glyphs and line breaks are preserved.
 */
export function exportStudyPdf(title: string, subtitle: string, sections: PdfSection[]): boolean {
  const renderCard = (card: PdfCard, related = false): string => {
    const badge = card.badge ? `<span class="report-badge">${escapeHtml(card.badge)}</span>` : "";
    const meta = card.meta?.length
      ? `<div class="report-meta">${card.meta.map((item) => `<span>${escapeHtml(item)}</span>`).join("")}</div>`
      : "";
    const content = card.content
      ? `<div class="report-question">${escapeHtml(preserveMathText(card.content))}</div>`
      : "";
    const note = card.note ? `<p class="report-note">${escapeHtml(card.note)}</p>` : "";
    const nested: string = card.related?.length
      ? `<div class="report-related">${card.related.map((item) => renderCard(item, true)).join("")}</div>`
      : "";
    return `<article class="report-card${related ? " report-card-related" : ""}"><div class="report-card-top">${badge}</div>${card.title ? `<h3>${escapeHtml(card.title)}</h3>` : ""}${meta}${content}${note}${nested}</article>`;
  };
  const body = sections.filter((section) => Boolean(
    (section.content && section.content.trim()) || section.items?.length || section.cards?.length
  )).map((section) => {
    const paragraphs = section.content
      ? `<p class="section-content">${escapeHtml(preserveMathText(section.content))}</p>`
      : "";
    const items = section.items?.length
      ? `<ol>${section.items.map((item) => `<li>${escapeHtml(preserveMathText(item))}</li>`).join("")}</ol>`
      : "";
    const cards = section.cards?.length
      ? `<div class="report-card-list">${section.cards.map((card) => renderCard(card)).join("")}</div>`
      : "";
    return `<section class="study-section"><h2>${escapeHtml(section.heading)}</h2>${paragraphs}${cards}${items}</section>`;
  }).join("");

  const createdAt = new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(new Date());
  const html = `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>${escapeHtml(title)}</title>
<style>
  @page { size: A4; margin: 15mm 15mm 16mm; }
  * { box-sizing: border-box; }
  body { margin: 0; color: #17243a; font: 10.5pt/1.48 "Segoe UI", Arial, sans-serif; }
  header { border-bottom: 2px solid #526ce5; padding: 0 0 10px; margin: 0 0 13px; break-after: avoid-page; }
  .brand { color: #526ce5; text-transform: uppercase; letter-spacing: .16em; font-size: 8pt; font-weight: 700; }
  h1 { font-size: 22pt; line-height: 1.2; margin: 7px 0 4px; }
  .subtitle { color: #536177; margin: 0; }
  .created { color: #778398; font-size: 8pt; margin-top: 7px; }
  .study-section { margin: 12px 0 16px; break-inside: auto; page-break-inside: auto; }
  h2 { font-size: 13pt; margin: 0 0 7px; padding-bottom: 4px; border-bottom: 1px solid #d8dfeb; break-after: avoid-page; page-break-after: avoid; }
  p, li { white-space: pre-wrap; overflow-wrap: anywhere; font-family: "Cambria Math", "STIX Two Math", "Noto Sans Math", "Segoe UI", serif; unicode-bidi: plaintext; }
  .section-content { margin: 5px 0; }
  .empty-section { color: #68758b; font-style: italic; margin: 5px 0; }
  ol { margin: 6px 0 0; padding-left: 21px; }
  li { margin: 0 0 8px; padding-left: 4px; break-inside: avoid; page-break-inside: avoid; }
  .report-card-list { display: grid; gap: 10px; margin-top: 9px; }
  .report-card { padding: 10px 12px; border: 1px solid #dfe5ef; border-radius: 8px; break-inside: avoid; page-break-inside: avoid; }
  .report-card-top { display: flex; align-items: center; gap: 8px; margin-bottom: 5px; }
  .report-badge { display: inline-block; color: #244fc3; background: #edf2ff; border: 1px solid #dce5ff; border-radius: 999px; padding: 3px 8px; font: 700 8pt/1.2 "Segoe UI", Arial, sans-serif; }
  .report-card h3 { margin: 3px 0 5px; font-size: 10.5pt; line-height: 1.3; }
  .report-meta { display: flex; flex-wrap: wrap; gap: 4px 12px; color: #65738a; font-size: 8pt; margin: 4px 0 7px; }
  .report-question { white-space: pre-wrap; overflow-wrap: anywhere; font: 10pt/1.5 "Cambria Math", "STIX Two Math", "Noto Sans Math", "Segoe UI", serif; }
  .report-note { color: #65738a; font-size: 8.5pt; margin: 6px 0 0; }
  .report-related { border-left: 3px solid #9baef5; margin: 9px 0 0 8px; padding-left: 10px; }
  .report-card-related { background: #f7f9ff; }
  .footer { border-top: 1px solid #d8dfeb; padding-top: 7px; margin-top: 18px; color: #778398; font-size: 8pt; }
  @media screen { body { max-width: 820px; margin: 24px auto; padding: 0 30px 35px; } }
  @media print { a { color: inherit; text-decoration: none; } }
</style>
</head>
<body>
<header><div class="brand">ICSE ExamMate · Personal study pack</div><h1>${escapeHtml(title)}</h1><p class="subtitle">${escapeHtml(subtitle)}</p><div class="created">Prepared on ${escapeHtml(createdAt)} · Use “Save as PDF” in the print dialog for an offline copy.</div></header>
${body}
<div class="footer">Generated from the student's own ExamMate syllabus and uploaded learning material. Similarity and priority indicators are study aids, not examination predictions.</div>
</body></html>`;

  // Open the Blob URL directly from the click event. This avoids printing an
  // about:blank document, which appeared in the browser's default print footer.
  const blob = new Blob([html], { type: "text/html;charset=utf-8" });
  const blobUrl = URL.createObjectURL(blob);
  const printWindow = window.open(blobUrl, "_blank", "width=1000,height=760");
  if (!printWindow) {
    URL.revokeObjectURL(blobUrl);
    return false;
  }

  let printStarted = false;
  const prepareAndPrint = async () => {
    if (printStarted || printWindow.closed) return;
    printStarted = true;
    try {
      if (printWindow.document.fonts?.ready) await printWindow.document.fonts.ready;
    } catch {
      // Continue with system fonts if the browser does not expose font readiness.
    }
    printWindow.requestAnimationFrame(() => printWindow.requestAnimationFrame(() => {
      if (!printWindow.closed) {
        printWindow.focus();
        printWindow.print();
      }
    }));
  };

  printWindow.addEventListener("load", () => { void prepareAndPrint(); }, { once: true });
  // Some browser engines may complete the initial Blob navigation before the
  // event listener is observed. A short fallback is safe because the Blob URL
  // was opened synchronously from the user action.
  printWindow.setTimeout(() => { void prepareAndPrint(); }, 500);
  printWindow.addEventListener("afterprint", () => {
    URL.revokeObjectURL(blobUrl);
  }, { once: true });
  printWindow.addEventListener("pagehide", () => URL.revokeObjectURL(blobUrl), { once: true });
  return true;
}
