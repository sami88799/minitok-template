from fpdf import FPDF
from fpdf.enums import XPos, YPos


class ReportPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 9.5)
        self.cell(self.epw, 6, "ITCS317 | minitok - Part B Technical Comparison Report", align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(1)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "I", 8)
        self.cell(self.epw, 6, f"Page {self.page_no()}", align="C")


pdf = ReportPDF()
pdf.set_auto_page_break(auto=True, margin=14)
pdf.add_page()

pdf.set_font("Helvetica", "B", 16)
pdf.cell(pdf.epw, 9, "Part B Report: Rule-Based Scanner vs. BPE & tiktoken", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.set_font("Helvetica", "", 9.5)
pdf.cell(pdf.epw, 5.5, "Repository: sami88799/minitok-template | Files: partb/spec.json, partb/compare.py", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.ln(2)

# 1. Corpus & Spec
pdf.set_font("Helvetica", "B", 11.5)
pdf.cell(pdf.epw, 7.5, "1. Corpus & Lexical Specification Overview", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.set_font("Helvetica", "", 9.5)
sec1 = [
    "- Corpus Size: 2,281 UTF-8 bytes (>= 2 KB requirement), combining Python-like functions, descriptive identifiers, numeric literals, prose on lexical analysis and subword tokenization, rare words (zythum, quixoticity, phlogiston), and emojis [U+1F680].",
    "- Token Specification (partb/spec.json): Defines WS (skip=true), FLOAT, INT, IDENT, OP (==, =, +, -, *, /), and PUNCT. On the full corpus, minitok raised ScanError on '\\n' at position 77, while matching valid probes cleanly.",
]
for line in sec1:
    pdf.multi_cell(pdf.epw, 5.2, line, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.ln(2)

# 2. Quantitative Comparison Table
pdf.set_font("Helvetica", "B", 11.5)
pdf.cell(pdf.epw, 7.5, "2. Quantitative Comparison (2,281-Byte Corpus)", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.ln(1)

col_w = [44, 32, 36, 78]
headers = ["Tokenizer", "Tokens", "Distinct Units", "Notes"]
pdf.set_font("Helvetica", "B", 9)
for w, h in zip(col_w, headers):
    pdf.cell(w, 6.5, h, border=1, align="C")
pdf.ln()

pdf.set_font("Helvetica", "", 8.8)
rows = [
    ["minitok (DFA)", "N/A (full)", "Spec lexemes", "ScanError on '\\n' at pos 77 & emoji; exact match on valid probes"],
    ["Scratch BPE (120)", "1,102", "147 pieces", "120 merges on 2,281-byte corpus; lossless encode/decode verified"],
    ["tiktoken cl100k", "455", "247 IDs", "Pre-trained subword vocabulary & regex pre-tokenization rules"],
]
for r in rows:
    y_start = pdf.get_y()
    x_start = pdf.get_x()
    heights = [max(6.5, len(pdf.multi_cell(w - 2, 4.8, val, split_only=True)) * 4.8 + 1.5) for w, val in zip(col_w, r)]
    row_h = max(heights)
    cur_x = x_start
    for w, val in zip(col_w, r):
        pdf.rect(cur_x, y_start, w, row_h)
        pdf.set_xy(cur_x + 1, y_start + 0.8)
        pdf.multi_cell(w - 2, 4.8, val)
        cur_x += w
    pdf.set_xy(x_start, y_start + row_h)

pdf.ln(3)

# 3. Probe Segmentation
pdf.set_font("Helvetica", "B", 11.5)
pdf.cell(pdf.epw, 7.5, "3. Probe Segmentation Comparison", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.set_font("Helvetica", "", 9)
probes = [
    "- zythum: minitok -> ['zythum'] | tiktoken -> ['zy', 'th', 'um'] | scratch_bpe -> ['z', 'y', 'th', 'um']",
    "- quixoticity: minitok -> ['quixoticity'] | tiktoken -> ['qu', 'ix', 'otic', 'ity'] | scratch_bpe -> ['q', 'u', 'i', 'x', 'o', 'tic', 'it', 'y']",
    "- compute_metric_score_for_rare_entities: minitok -> single IDENT | tiktoken & scratch_bpe -> split into subword/piece units",
    "- 3.14159: minitok -> ['3.14159'] | tiktoken -> ['3', '.', '141', '59'] | scratch_bpe -> ['3', '.', '1', '4', '1', '5', '9']",
    "- 2026: minitok -> ['2026'] | tiktoken -> ['202', '6'] | scratch_bpe -> ['2', '0', '2', '6']",
    "- emoji [U+1F680]: minitok -> ScanError | tiktoken -> byte-level replacement tokens | scratch_bpe -> ['U+1F680']",
]
for p in probes:
    pdf.multi_cell(pdf.epw, 5.2, p, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.ln(2)

# 4. Scratch BPE vs tiktoken + Theory to Practice
pdf.set_font("Helvetica", "B", 11.5)
pdf.cell(pdf.epw, 7.5, "4. Scratch BPE vs. tiktoken & Theory-to-Practice Link", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.set_font("Helvetica", "", 9.5)
paras = [
    "Scratch BPE (120 merges on the 2,281-byte corpus) learns merges strictly from local frequencies and achieves exact round-trip reconstruction, yielding 1,102 tokens across 147 distinct pieces. By contrast, tiktoken (cl100k_base) uses a large pre-trained subword vocabulary and regex pre-tokenization, producing 455 tokens across 247 distinct token IDs with stronger compression on common English and code patterns.",
    "Theory to Practice: Regular expressions correspond to hand-written lexer-level token classes compiled into finite automata, whereas BPE corresponds to frequency-driven subword tokens learned from data. Both feel 'finite-state-flavored' because scanning or merge/lookup rules process sequences step by step with bounded local state, yet only the compiled DFA in minitok is a true formal finite automaton recognizing regular languages by state transitions and accepting states.",
]
for para in paras:
    pdf.multi_cell(pdf.epw, 5.4, para, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(1.2)

pdf.output("report.pdf")
print("Final report.pdf generated successfully")