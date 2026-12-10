from fpdf import FPDF
from fpdf.enums import XPos, YPos


class ReportPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 10)
        self.cell(self.epw, 6, "ITCS317 | minitok - Part B Technical Comparison Report", align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(1)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "I", 8)
        self.cell(self.epw, 6, f"Page {self.page_no()}", align="C")


pdf = ReportPDF()
pdf.set_auto_page_break(auto=True, margin=15)
pdf.add_page()

# Title Block
pdf.set_font("Helvetica", "B", 17)
pdf.cell(pdf.epw, 10, "Part B Report: Rule-Based Scanner vs. BPE & tiktoken", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.set_font("Helvetica", "", 10)
pdf.cell(pdf.epw, 6, "Repository: sami88799/minitok-template | Files: partb/spec.json, partb/compare.py", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.ln(3)

# Section 1
pdf.set_font("Helvetica", "B", 12)
pdf.cell(pdf.epw, 8, "1. Corpus & Lexical Specification Overview", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.set_font("Helvetica", "", 10)
sec1 = [
    "- Corpus Size: 1,909 UTF-8 bytes combining Python-like statements, descriptive identifiers, decimals and integers, prose on lexical analysis and subword tokenization, rare words (zythum, quixoticity, phlogiston), and emojis.",
    "- Token Specification (partb/spec.json): Defines WS (skip=true), FLOAT, INT, IDENT, and OP (==, =, +, -, *, /). Characters outside the grammar or spec such as '(' at position 42 or emoji '🚀' trigger ScanError in minitok.",
    "- Validation Constraint: Shorthand classes in spec validation are limited to <digit> and <letter>, so unsupported operator sequences like '<=|>' were excluded from partb/spec.json.",
]
for line in sec1:
    pdf.multi_cell(pdf.epw, 5.5, line, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.ln(3)

# Section 2: Quantitative Table
pdf.set_font("Helvetica", "B", 12)
pdf.cell(pdf.epw, 8, "2. Quantitative Comparison Across Tokenizers", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.ln(1)

col_w = [44, 34, 36, 76]
headers = ["System", "Total Tokens", "Distinct Units", "Behavior & Notes"]
pdf.set_font("Helvetica", "B", 9)
for w, h in zip(col_w, headers):
    pdf.cell(w, 7, h, border=1, align="C")
pdf.ln()

pdf.set_font("Helvetica", "", 9)
rows = [
    ["minitok (DFA)", "N/A (full)", "Spec-matched", "Fails with ScanError on '(' at pos 42; exact lexemes on valid probes"],
    ["Scratch BPE (120)", "920", "140 pieces", "Trained on local corpus; lossless encode/decode round-trip verified"],
    ["tiktoken cl100k", "381", "229 IDs", "Pre-trained vocabulary & regex pre-tokenization; high compression"],
]
for r in rows:
    y_start = pdf.get_y()
    x_start = pdf.get_x()
    max_h = 7
    # Compute required height
    temp_heights = []
    for w, val in zip(col_w, r):
        lines_cnt = len(pdf.multi_cell(w - 2, 5, val, split_only=True))
        temp_heights.append(max(7, lines_cnt * 5 + 2))
    row_h = max(temp_heights)

    cur_x = x_start
    for w, val in zip(col_w, r):
        pdf.rect(cur_x, y_start, w, row_h)
        pdf.set_xy(cur_x + 1, y_start + 1)
        pdf.multi_cell(w - 2, 5, val)
        cur_x += w
    pdf.set_xy(x_start, y_start + row_h)

pdf.ln(4)

# Section 3: Probe Analysis
pdf.set_font("Helvetica", "B", 12)
pdf.cell(pdf.epw, 8, "3. Probe Segmentation Analysis", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.set_font("Helvetica", "", 9.5)
probes = [
    "- zythum: minitok -> ['zythum'] | tiktoken -> ['zy', 'th', 'um'] | scratch_bpe -> ['z', 'y', 'th', 'um']",
    "- quixoticity: minitok -> ['quixoticity'] | tiktoken -> ['qu', 'ix', 'otic', 'ity'] | scratch_bpe -> ['qu', 'i', 'x', 'o', 'tic', 'it', 'y']",
    "- compute_metric_score_for_rare_entities: minitok -> single IDENT lexeme | tiktoken & scratch_bpe -> split into subword/piece segments",
    "- 3.14159: minitok -> ['3.14159'] | tiktoken -> ['3', '.', '141', '59'] | scratch_bpe -> ['3', '.', '1', '4', '15', '9']",
    "- 2026: minitok -> ['2026'] | tiktoken -> ['202', '6'] | scratch_bpe -> ['20', '2', '6']",
    "- emoji [U+1F680]: minitok -> ScanError | tiktoken -> byte-level tokens | scratch_bpe -> single piece",
]
for p in probes:
    pdf.multi_cell(pdf.epw, 5.5, p, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.ln(3)

# Section 4: Discussion
pdf.set_font("Helvetica", "B", 12)
pdf.cell(pdf.epw, 8, "4. Discussion: Scratch BPE vs. tiktoken (and minitok)", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.set_font("Helvetica", "", 10)
discussion_paras = [
    "minitok operates as a deterministic lexical analyzer driven by regular expressions, NFA/DFA construction, longest-match scanning, and token-class priority. It is ideal when input must conform to an explicit formal grammar, but any character outside the defined rules raises ScanError rather than degrading gracefully.",
    "Scratch BPE trained with 120 merges on the 1,909-byte corpus adapts strictly to local character/byte co-occurrences and guarantees exact round-trip decoding. However, because the merge budget (120) and corpus size are modest, it produces more tokens (920) and breaks uncommon words or numbers into smaller pieces.",
    "By contrast, tiktoken (cl100k_base) leverages a large pre-trained subword vocabulary and structured pre-tokenization rules, achieving much shorter token sequences (381 tokens across 229 distinct IDs) and grouping familiar English morphemes and code patterns more compactly than a small scratch BPE model.",
]
for para in discussion_paras:
    pdf.multi_cell(pdf.epw, 5.8, para, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(1.5)

pdf.output("report.pdf")
print("Updated detailed report.pdf successfully")