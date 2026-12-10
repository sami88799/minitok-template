"""Part B comparison script: minitok scanner, scratch BPE, and tiktoken."""

from __future__ import annotations

from pathlib import Path
import tiktoken

from minitok.automata import ScanError, build_token_dfa, scan
from minitok.bpe_from_scratch import decode as bpe_decode, encode as bpe_encode, train_bpe
from minitok.spec import load_spec

SPEC_PATH = Path(__file__).resolve().parent / "spec.json"

CORPUS = """def compute_metric_score_for_rare_entities(alpha_val, beta_val, epoch_count):
    threshold_limit_parameter = 0.75
    accumulator_variable_name = 120
    for idx_counter in range(epoch_count):
        if alpha_val == threshold_limit_parameter:
            accumulator_variable_name = accumulator_variable_name + 15
        else:
            accumulator_variable_name = accumulator_variable_name - 5
    ratio_output_value = accumulator_variable_name / 4
    return ratio_output_value

def evaluate_batch_calibration(first_weight, second_weight, step_limit):
    baseline_offset_value = 1.50
    running_total_metric = 64
    for iteration_step in range(step_limit):
        running_total_metric = running_total_metric + first_weight * second_weight
    adjusted_score_output = running_total_metric / baseline_offset_value
    return adjusted_score_output

sample_identifier_one = compute_metric_score_for_rare_entities(0.25, 0.80, 12)
sample_identifier_two = compute_metric_score_for_rare_entities(0.95, 0.10, 8)
calibration_constant_value = 3.14159
retry_limit_counter = 2026
fallback_tolerance_factor = 0.001
status_code_flag = 1
total_iterations_run = sample_identifier_one + sample_identifier_two
final_adjusted_metric = total_iterations_run * calibration_constant_value

In computational linguistics and compiler engineering, lexical analysis divides raw input text into structured units according to formal rules. Classical scanners rely on regular expressions compiled into non-deterministic and deterministic finite automata, matching the longest valid lexeme at each position while resolving ties by token-class priority. Subword tokenizers used in modern language models take a statistical route, learning merge operations from corpus frequencies so frequent patterns stay intact and uncommon sequences split into smaller pieces.

Across technical documentation and benchmark prompts, rare terms like zythum, quixoticity, and phlogiston appear alongside long descriptive identifiers, numeric literals such as 2026 and 3.14159, and expressive symbols or emojis like 🚀 and ✨. Observing how a deterministic rule-based scanner handles these inputs compared with a subword encoding highlights the boundary between explicit formal languages and data-driven segmentation.
"""


def _safe_scan(dfa, spec, text: str):
    try:
        return [t.lexeme for t in scan(dfa, spec, text)]
    except ScanError as exc:
        return f"<ScanError: {exc}>"


def main() -> None:
    corpus_bytes = len(CORPUS.encode("utf-8"))
    spec = load_spec(SPEC_PATH)
    dfa = build_token_dfa(spec)

    mini_res = _safe_scan(dfa, spec, CORPUS)

    enc = tiktoken.get_encoding("cl100k_base")
    tik_ids = enc.encode(CORPUS)

    merges = train_bpe(CORPUS, num_merges=120)
    bpe_toks = bpe_encode(CORPUS, merges)
    assert bpe_decode(bpe_toks) == CORPUS

    print(f"Corpus size (bytes): {corpus_bytes}")
    if isinstance(mini_res, list):
        print(f"minitok token count: {len(mini_res)} | distinct lexemes: {len(set(mini_res))}")
    else:
        print(f"minitok full-corpus scan: {mini_res}")
    print(f"tiktoken (cl100k_base) token count: {len(tik_ids)} | distinct token IDs: {len(set(tik_ids))}")
    print(f"Scratch BPE merges: {len(merges)} | token count: {len(bpe_toks)} | distinct pieces: {len(set(bpe_toks))}")

    for probe in ["zythum", "quixoticity", "compute_metric_score_for_rare_entities", "3.14159", "2026", "🚀"]:
        m_probe = _safe_scan(dfa, spec, probe)
        t_probe = [enc.decode([i]) for i in enc.encode(probe)]
        b_probe = bpe_encode(probe, merges)
        print(f"Probe {probe!r} -> minitok={m_probe} | tiktoken={t_probe} | scratch_bpe={b_probe}")


if __name__ == "__main__":
    main()