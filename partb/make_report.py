from fpdf import FPDF
from fpdf.enums import XPos, YPos

pdf = FPDF()
pdf.set_auto_page_break(auto=True, margin=15)
pdf.add_page()

pdf.set_font("Helvetica", "B", 16)
pdf.cell(pdf.epw, 10, "ITCS317 minitok - Part B Report", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

pdf.set_font("Helvetica", "B", 12)
pdf.cell(pdf.epw, 8, "1. Quantitative Comparison (Corpus: 1909 bytes)", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.set_font("Helvetica", "", 10)
lines = [
    "- minitok scanner: DFA-based rule scanner; raises ScanError on unsupported chars such as ( at pos 42 or emoji [U+1F680].",
    "- tiktoken (cl100k_base): 381 tokens total | 229 distinct token IDs.",
    "- Scratch BPE (120 merges): 920 tokens total | 140 distinct pieces (lossless encode/decode round-trip).",
]
for line in lines:
    pdf.multi_cell(pdf.epw, 6, line, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

pdf.ln(3)
pdf.set_font("Helvetica", "B", 12)
pdf.cell(pdf.epw, 8, "2. Probe Segmentation Comparison", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.set_font("Helvetica", "", 10)
probes = [
    "zythum -> minitok: [zythum] | tiktoken: [zy, th, um] | scratch_bpe: [z, y, th, um]",
    "quixoticity -> minitok: [quixoticity] | tiktoken: [qu, ix, otic, ity] | scratch_bpe: [qu, i, x, o, tic, it, y]",
    "compute_metric_score_for_rare_entities -> minitok: [compute_metric_score_for_rare_entities] | tiktoken: multi-subword | scratch_bpe: multi-subword",
    "3.14159 -> minitok: [3.14159] | tiktoken: [3, ., 141, 59] | scratch_bpe: [3, ., 1, 4, 15, 9]",
    "2026 -> minitok: [2026] | tiktoken: [202, 6] | scratch_bpe: [20, 2, 6]",
    "emoji [U+1F680] -> minitok: ScanError | tiktoken: byte-level tokens | scratch_bpe: [U+1F680]",
]
for p in probes:
    pdf.multi_cell(pdf.epw, 6, p, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

pdf.ln(3)
pdf.set_font("Helvetica", "B", 12)
pdf.cell(pdf.epw, 8, "3. Scratch BPE vs. tiktoken Discussion", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.set_font("Helvetica", "", 10)
discussion = (
    "minitok uses deterministic regular-expression automata and token-class priority to recognize structured "
    "lexemes, failing with ScanError whenever input contains characters outside the specification. "
    "Scratch BPE (120 merges on the local corpus) produces 920 tokens and 140 distinct pieces with exact "
    "reconstruction, whereas tiktoken (cl100k_base) uses a large pre-trained vocabulary and regex pre-tokenization "
    "rules, yielding 381 tokens and 229 distinct token IDs with more compact grouping on common English and code patterns."
)
pdf.multi_cell(pdf.epw, 6, discussion, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

pdf.output("report.pdf")
print("Generated report.pdf successfully")