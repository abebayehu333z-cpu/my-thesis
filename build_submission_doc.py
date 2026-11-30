import html
import re
from pathlib import Path

SOURCE = Path(r"C:\thesis\thesis_draft.md")
HTML_OUT = Path(r"C:\thesis\thesis_for_research_group.html")
RTF_OUT = Path(r"C:\thesis\thesis_for_research_group.rtf")

CSS = """
@page { size: A4; margin: 2.5cm; }
body { font-family: "Times New Roman", serif; font-size: 12pt; line-height: 1.5; color: #111; }
h1 { font-size: 18pt; text-align: center; margin-top: 24pt; }
h1.chapter { page-break-before: always; text-align: left; }
h2 { font-size: 15pt; margin-top: 18pt; }
h3 { font-size: 13pt; margin-top: 14pt; }
table { border-collapse: collapse; width: 100%; margin: 10pt 0; font-size: 10pt; }
th, td { border: 1px solid #666; padding: 5pt; vertical-align: top; }
th { background: #eee; }
blockquote { border-left: 4px solid #888; padding-left: 12pt; color: #444; }
pre { font-family: Consolas, monospace; font-size: 9pt; background: #f5f5f5; padding: 8pt; white-space: pre-wrap; }
code { font-family: Consolas, monospace; }
hr { border: none; border-top: 1px solid #999; }
"""


def inline(text):
    value = html.escape(text, quote=False)
    value = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", value)
    value = re.sub(r"`([^`]+)`", r"<code>\1</code>", value)
    return value


def markdown_to_html(lines):
    out = []
    paragraph = []
    list_items = []
    list_type = None
    in_code = False
    code_lines = []

    def flush_paragraph():
        if paragraph:
            text = " ".join(part.strip() for part in paragraph)
            out.append("<p>" + inline(text) + "</p>")
            paragraph.clear()

    def flush_list():
        nonlocal list_items, list_type
        if list_items:
            tag = "ol" if list_type == "ol" else "ul"
            body = "".join("<li>" + inline(item) + "</li>" for item in list_items)
            out.append("<" + tag + ">" + body + "</" + tag + ">")
            list_items = []
            list_type = None

    i = 0
    while i < len(lines):
        line = lines[i].rstrip("\n")
        stripped = line.strip()
        if stripped.startswith("```"):
            flush_paragraph()
            flush_list()
            if in_code:
                out.append("<pre><code>" + html.escape("\n".join(code_lines)) + "</code></pre>")
                in_code = False
            else:
                in_code = True
                code_lines = []
            i += 1
            continue
        if in_code:
            code_lines.append(line)
            i += 1
            continue
        if not stripped:
            flush_paragraph()
            flush_list()
            i += 1
            continue
        if stripped == "---":
            flush_paragraph()
            flush_list()
            out.append("<hr>")
            i += 1
            continue
        heading = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if heading:
            flush_paragraph()
            flush_list()
            level = len(heading.group(1))
            text = heading.group(2)
            attr = ' class="chapter"' if text.startswith("CHAPTER") else ""
            out.append(f"<h{level}{attr}>" + inline(text) + f"</h{level}>")
            i += 1
            continue
        if stripped.startswith("> "):
            flush_paragraph()
            flush_list()
            out.append("<blockquote><p>" + inline(stripped[2:]) + "</p></blockquote>")
            i += 1
            continue
        if stripped.startswith("|"):
            flush_paragraph()
            flush_list()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(lines[i].strip())
                i += 1
            parsed = []
            for row in rows:
                cells = [cell.strip() for cell in row.strip("|").split("|")]
                if all(re.fullmatch(r":?-+:?", cell) for cell in cells):
                    continue
                parsed.append(cells)
            if parsed:
                thead = "<thead><tr>" + "".join("<th>" + inline(cell) + "</th>" for cell in parsed[0]) + "</tr></thead>"
                tbody = "<tbody>" + "".join(
                    "<tr>" + "".join("<td>" + inline(cell) + "</td>" for cell in row) + "</tr>"
                    for row in parsed[1:]
                ) + "</tbody>"
                out.append("<table>" + thead + tbody + "</table>")
            continue
        unordered = re.match(r"^[-*]\s+(.*)$", stripped)
        ordered = re.match(r"^\d+\.\s+(.*)$", stripped)
        if unordered or ordered:
            flush_paragraph()
            current = "ul" if unordered else "ol"
            if list_type and list_type != current:
                flush_list()
            list_type = current
            list_items.append((unordered or ordered).group(1))
            i += 1
            continue
        flush_list()
        paragraph.append(stripped)
        i += 1
    flush_paragraph()
    flush_list()
    if in_code:
        out.append("<pre><code>" + html.escape("\n".join(code_lines)) + "</code></pre>")
    return "\n".join(out)


def rtf_text(text):
    value = text.replace("’", "'").replace("“", '"').replace("”", '"').replace("–", "-").replace("—", "-")
    return value.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")


def markdown_to_rtf(lines):
    parts = [r"{\rtf1\ansi\deff0{\fonttbl{\f0 Times New Roman;}{\f1 Consolas;}}\paperw11906\paperh16838\marg1418"]
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        heading = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if heading:
            level = len(heading.group(1))
            size = 32 if level == 1 else 28 if level == 2 else 24
            prefix = r"\pard\sb240\sa120\b\fs" + str(size)
            if level == 1:
                prefix += r"\qc"
            parts.append(prefix + " " + rtf_text(heading.group(2)) + r"\b0\fs24\par")
        elif stripped.startswith("```"):
            parts.append(r"\pard\f1\fs18 " + rtf_text(stripped) + r"\f0\fs24\par")
        elif stripped.startswith("|"):
            parts.append(r"\pard\f1\fs18 " + rtf_text(stripped) + r"\f0\fs24\par")
        elif stripped.startswith("> "):
            parts.append(r"\pard\li720\i " + rtf_text(stripped[2:]) + r"\i0\par")
        elif re.match(r"^[-*]\s+", stripped) or re.match(r"^\d+\.\s+", stripped):
            parts.append(r"\pard\li360 " + rtf_text(stripped) + r"\par")
        elif stripped == "---":
            parts.append(r"\pard\brdrb\brdrs\par")
        else:
            parts.append(r"\pard\sb60\sa60 " + rtf_text(stripped) + r"\par")
    parts.append("}")
    return "".join(parts)


def main():
    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    body = markdown_to_html(lines)
    document = (
        "<!DOCTYPE html>\n<html><head><meta charset=\"utf-8\">"
        "<title>Semantic-Guided Transfer Learning for Cross-Dataset Network Intrusion Detection</title>"
        "<style>" + CSS + "</style></head><body>" + body + "</body></html>\n"
    )
    HTML_OUT.write_text(document, encoding="utf-8")
    RTF_OUT.write_text(markdown_to_rtf(lines), encoding="ascii", errors="replace")
    print(f"Wrote {HTML_OUT}")
    print(f"Wrote {RTF_OUT}")


if __name__ == "__main__":
    main()
