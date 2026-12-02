# Review phương pháp gói kết quả journal (ARS academic-paper-reviewer, chế độ methodology-focus)

02/12/2026 · Đối tượng review: `journal/REPORT.md` v1, `journal/results_book.tex` và các bảng, hình, `docs/preregistration.md` (Amendment 4–5), tất cả ở commit `d8c9fac`.

## Cách chạy

- **Hợp đồng:** `reviewer/reviewer_methodology_focus/v2`, Schema 13.2, đã kiểm hợp lệ. Panel có 2 ghế:
  - **Journal-Fit Reviewer** (vai `eic`): góc nhìn associate editor của một IEEE Transactions về mạng phi mặt đất (NTN) và FL, chấm D2 (trình bày).
  - **Methodology Reviewer** (vai `methodology`): chuyên gia phương pháp thực nghiệm ML, thống kê phi tham số, nén trong FL, chấm D1 (phương pháp, bắt buộc).
- **Cấu hình Pha 0** do tôi đặt mặc định, không hỏi lại bạn: lĩnh vực FL trên NTN/LEO, nghiên cứu mô phỏng có preregistration, đích cấp IEEE Transactions.
- **Mỗi ghế chạy hai lần gọi riêng**, mỗi lần một ngữ cảnh mới, không ghế nào thấy output của ghế kia:
  - Pha 1 không thấy bài: chỉ cam kết tiêu chí từ hợp đồng và metadata.
  - Pha 2 thấy bài: chấm theo đúng tiêu chí đã cam kết.
- **Bộ kiểm ARS:** `check_phase_conformance` PASS cho cả 4 thẻ; `check_panel_synthesis` PASS.
- **Hai ghế cùng một họ mô hình** (Claude Opus 5.5). Tách vai không có nghĩa là các lỗi của hai ghế độc lập với nhau.
- Chưa có preregistration nào gắn tiêu chí của một venue cụ thể (`criteria_binding_unavailable`), nên panel không phát biểu về độ khớp venue theo tiêu chí chính thức.

## Quyết định

**major revision**. Quyết định được tính cơ học theo hợp đồng.
- D1 = block, loại *sửa được*. Trigger: "a disclosed implementation error whose affected results were neither rerun nor quantified".
- D2 = block. Trigger: "A headline claim cannot be traced to any table or figure…".
- Điều kiện F2 (severity 90) thắng F4 (severity 40). Không có block loại fatal: không có dấu hiệu bịa số, mọi p-value khớp sàn của kiểm định chính xác.

## Tóm tắt tiếng Việt các phát hiện chính

**Điểm mạnh** (cả hai ghế cùng ghi nhận):
- Amendment có ngày và được commit trước run.
- Family Holm khai báo trước; seed held-out cho H5 và H7.
- Sàn p đạt được ghi rõ; tất định được *thi hành* bằng canary.
- Lưới đủ 100 %.
- Kết quả bất lợi (R1a thất bại, AUC ngược chiều, q4 ngang WA) được đặt ngay ở phần tóm tắt.
- Lỗi EF được tìm ra bằng một ablation định trước và công bố đầy đủ.

**Methodology Reviewer:**
- **W1 (Critical):**
  - Mọi phán quyết khẳng định được tính trên bản cài lỗi, trong khi phần hiệu chỉnh được thiết kế là thăm dò.
  - Biên của R1b (+6,6) cùng cỡ với độ lệch mà lỗi gây ra cho riêng WA (khoảng 5 điểm), nên dấu của R1b dưới thiết kế đúng là chưa biết.
  - Cách sửa: nộp Amendment 6 *trước* khi xem wave 5, ánh xạ kết quả sang giữ / hạ mức / rút. Mạnh hơn nữa: lặp lại R1b, R2, H5 trên seed mới 16–31.
- **W2–W9 (Major):**
  - W2: lỗi thổi phồng acc của chính WA mà văn bản không nói.
  - W3: EF client vẫn làm hại top-k, nên coi chế độ EF là siêu tham số của từng arm.
  - W4: R1b và R2 đo cái hại của thông tin *sai*, không đo giá trị của thông tin.
  - W5: không có kiểm định khẳng định nào so với baseline mạnh nhất (q4), và bản đồ chế độ được ghép hậu nghiệm.
  - W6: H7 không cô lập "lọt cửa sổ", và đối chứng QI-KAN chưa tune n_freq.
  - W7: 16 seed dùng chung một lịch pass.
  - W8: acc@7d chỉ là một thời điểm.
  - W9: phạm vi tất định bị nói rộng hơn bằng chứng.
- **W10–W16 (Minor):** Amendment 5 bỏ sót H7; seed đã lộ ở hội nghị không kiểm được; estimand của Wilcoxon khác với mean Δ; ± không định nghĩa; cờ exploratory sai; K = 4; độ công bằng của n_freq.
- **Kiểm số học:** mọi p_Holm khớp sàn chính xác (n = 16 → 2,14e-4; n = 11 → 2,93e-3; n = 8 → 0,031). p của R1b (8,5e-4) cùng r_rb 0,91 khớp với W⁻ = 6.

**Journal-Fit Reviewer:**
- **W1–W4 (Major), về khả năng truy vết:**
  - W1: AUC và last-24h vắng khỏi phần lớn bảng.
  - W2: H5 và H7 trích bảng có tập seed khác.
  - W3: Hình 3 ghi sai "best fixed" (bỏ sót q4).
  - W4: `tab_R1` bôi đậm khoảng cách với top-k vốn chỉ đo lỗi EF.
- **W16–W17 (Major):**
  - W16: tiêu đề kiểu "đề xuất phương pháp" không được kết quả khẳng định ủng hộ, và sẽ có nguy cơ desk-reject.
  - W17: mọi bằng chứng dương cho WA còn tạm thời cho đến khi có wave 5.
- **Khung đề xuất:** "When Does Knowing the Contact Window Help?". Ưu tiên IEEE TMLCN hoặc TNSE trước TWC/JSAC, vì mô hình liên kết còn mỏng.
- **Minor:** nhãn exploratory thiếu, kích thước head và tên arm trôi giữa các tài liệu, màu đỏ/xanh lá, Hình 9 khó đọc, hàng n_freq lệch cột, số run không khớp phép nhân, AUC chưa định nghĩa bằng tiếng Anh.
- **Tính mới:** cái bẫy EF hai lần có thể là kết quả dễ chuyển giao nhất, nhưng phải đối chiếu với DoubleSqueeze, EF21-P và các phương pháp giữ bản sao trung tâm.

**Việc đã làm sau review:** bảng ở mục 10 của `journal/REPORT.md`. Đáng chú ý nhất: Amendment 6 được commit `0195f5b` lúc 17:15, khi wave 5 còn RUNNING và chưa có output nào.

---

# Editorial decision and panel cards (English, verbatim ARS outputs)

# Editorial Decision (methodology-focus, panel 2: Journal-Fit Reviewer + Methodology Reviewer)

## Mechanical synthesis (sprint contract reviewer/reviewer_methodology_focus/v2)

Step 1, role-scoped matrix: D1 methodology_rigor, eligible seat methodology, assessed score block (block_class repairable). D2 writing_and_structure, eligible seat eic, assessed score block.

Step 2, conditions: F1 (D1 has a fatal block) not fired, the D1 block is repairable. F2 (D1 scores 'block') fired. F3 (D1 scores 'warn') not fired. F4 (D2 scores 'warn' or worse) fired. F0 (every dimension scores 'pass') not fired.

Step 3, precedence: F2 (severity 90) outranks F4 (severity 40).

dimension_verdicts: [D1=block, D2=block]
fired_conditions: [F2, F4]
da_critical_adjudications: []
editorial_decision=major_revision

---

# Phase 2 card: Methodology Reviewer

contract_role: methodology

## Dimension Scores

### D1: methodology_rigor
score: block
block_class: repairable
trigger: "a disclosed implementation error whose affected results were neither rerun nor quantified"

### D2: writing_and_structure
score: not_assessed

## Review Body

This is a preregistered, seed-replicated simulation study, and its infrastructure is unusually strong. It has dated amendments filed before the runs they govern, declared Holm families with fixed thresholds, held-out seeds for hypotheses generated from data, minimum attainable p-values stated for every n, a canary-enforced numerics pin, a per-run CPU and curve hash, and 100 % grid coverage. Every confirmatory p-value is arithmetically consistent with exact two-sided signed-rank floors and Holm adjustment (receipts below). The binding problems are about validity, not arithmetic.

All confirmatory verdicts were computed on an implementation with a server-side error-feedback defect. The defect's effect is large, differs by arm, and includes an inflation of about 5 points in WA (prereg.)'s own primary endpoint. The corrective wave is designed as exploratory, so as planned the journal paper would carry no confirmatory evidence about the correctly implemented method.

Beyond the defect, the confirmed contrasts support narrower claims than the narrative draws from them:
- R1b and R2 measure the cost of wrong window information, not its value.
- H7 largely measures head capacity against an untuned comparator.
- The regime map rests on exploratory contrasts selected after the fact.
- All replicates share one pass schedule.
- The primary endpoint is a single instant.

Each problem can be repaired within the stated compute budget. Most of the repair is an Amendment 6 filed before anyone inspects wave-5 outputs, plus one confirmatory run on fresh seeds. D1 is scored block (repairable) on the defect. Nothing in the package looks fabricated or reports a statistic that is impossible given its test and n, so the fatal trigger does not apply.

Statistical reporting, judged against the reporting checklist (effect sizes, intervals, power or attainable floors, test conventions, multiplicity): PARTLY_MEETS.
- Present: rank-biserial effect sizes, seed-level bootstrap intervals, n beside p, declared Holm families, and stated floors.
- Missing: the signed-rank statistic and raw p in the tables, the zero/tie and exact-versus-approximate convention, a definition of the ± term in most tables, and an interval that matches the estimand of the signed-rank test (W12, W13).

Sign consistency: I checked every confirmatory Δ against its interval and verdict in tab_confirmatory, REPORT §0 and results/j/stats/confirmatory.json. Each Δ lies inside its interval and its sign agrees with the verdict. R1a's interval [−0.65; 1.99] spans zero, consistent with p_Holm 0.433. Every other confirmatory interval excludes zero.

Holm floors:
- n = 16: two-sided floor 3.05e-5. R1 (m = 7) gives 2.14e-4, reached by 5 of 7 acc@7d arms and all 7 AUC arms. R2 (m = 2) gives 6.1e-5.
- n = 11, m = 3: 2.93e-3 (H5).
- n = 8, m = 4: 0.031 (H7).

With n = 8 and Holm over 4, the first-ranked ratio can pass only if all 8 test seeds favour linear. H7's power therefore rests entirely on its large effect, which it has. I did not rerun the pipeline. The arithmetic and code observations come from reading src/fed/sim.py, src/compress/codec.py, src/eval/stats.py, scripts/run_stats_journal.py, tests/test_journal.py and the results/j/stats outputs.

### S1: Amendments are dated and timed relative to data
**Evidence Anchor**: text: Amendment 4 heading "Viết và commit TRƯỚC mọi run journal (kể cả cổng W0)."

Amendment 4 fixes the confirmatory families, endpoints, thresholds, seeds and a list of forbidden actions before any journal run. Amendment 5 states openly that it was written after all 4,630 runs and confines itself to an exploratory sensitivity wave. That is the disclosure a referee needs to separate confirmatory from post-hoc material.

### S2: The pairing unit, attainable floors and effect sizes are stated
**Evidence Anchor**: text: Amendment 4 Thiết kế "Seed 0–15 cho MỌI cell (n = 16; p_min Wilcoxon hai phía 3,05e-5)."

The seed is the declared pairing unit, and the bootstrap resamples seeds, not rounds or clients (run_stats_journal.py, boot_ci_mean). The minimum attainable p is stated for n = 16, 11 and 8. H7's verdict states that 0.031 is the floor for n = 8 under Holm-4. Rank-biserial values are reported, and the threshold |r_rb| above 0.5 is fixed in advance.

### S3: Held-out seeds for hypotheses generated from data
**Evidence Anchor**: table: tab_confirmatory, Seeds column

H5 is tested on seeds 5–15 and H7 on seeds 8–15. For H7, the "best" arms are selected on seeds 0–7, and the code enforces the split (confirm_H7 uses separate selection and test seed lists). This is the correct guard against selection on the test data.

### S4: The implementation defect was found by a preregistered ablation and disclosed with its history
**Evidence Anchor**: text: Amendment 5 Phát hiện "Lỗi có từ bản hội nghị."

A3, an ablation planned in advance, exposed the defect. The diagnosis is correct. I checked the UP step in src/fed/sim.py: Δ_up = g − server_view is compressed through ErrorFeedback.compress, which adds the residual that server_view tracking already carries. A unit test documents the mechanism, and the authors acknowledge that the conference paper inherits the defect.

### S5: Determinism is enforced, not assumed
**Evidence Anchor**: text: REPORT §1 "notebook lệch canary tự huỷ trước khi sinh dữ liệu"

Notebooks that miss the canary hash abort before producing data. Each run records its CPU model and curve hash, and determinism.json reports 0 mismatches. Within its verified scope (W9), this is a credible reproducibility mechanism.

### S6: The mechanism control is well built, and the degenerate oracle is excluded
**Evidence Anchor**: text: REPORT §3.1 "Vì vậy oracle được báo riêng, ngoài family."

The permuted control keeps the marginal distribution of window lengths and destroys only their assignment to passes. Because the oracle is identical to WA by construction when σ = 0, the authors keep it out of the Holm family.

### S7: Unfavourable results are reported prominently
**Evidence Anchor**: table: tab_R1, footnote stating R1a not confirmed

Several unfavourable results appear in the summary rather than being buried:
- R1a fails on all three criteria.
- The AUC reversal against fixed q8 is significant.
- H5 has a cost on last-24h.
- Fixed q4 matches WA at 2.4 kbps.
- The top-k gaps are marked as artefacts of the defect.

### S8: The grid is complete
**Evidence Anchor**: dataset: results/j/stats/cells.csv, columns n and n_expected

Every cell of groups A1 through E5c has n equal to n_expected. The only incomplete groups are F1 and F2, the declared running wave 5. There is no silent attrition of seeds or cells.

### W1: The confirmatory verdicts rest on the defective implementation, and the correction is exploratory by design
**Severity**: Critical
**Evidence Anchor**: text: Amendment 5, Hệ quả paragraph "Phán quyết R1, R2, H5, H7 theo Amendment 4 giữ nguyên như đã tính và được báo kèm cảnh báo này."
**Confidence**: 5 — I traced the double count in src/fed/sim.py and src/compress/codec.py and checked the A3 cell means in results/j/stats/cells.csv.

Reporting the preregistered verdicts as computed is correct practice. Using them as evidence about window-aware scheduling is not, because the defect's effect is large, specific to each arm, and of varying sign. A3 shows:
- WA (prereg.) gains 5.1 points of acc@7d from the defect (85.7 with EF on both sides against 80.6 with client-only EF).
- Top-20 % loses 58.6 points (11.0 against 69.6).

Every confirmatory contrast involves top-k uplink levels:
- R1b: WA versus permuted, prereg. ladder. WA alone sends 22 % of its uplinks as top-k at 2.4 kbps.
- R2: both ladders contain top-k levels.
- H5: both ladders contain top-k levels.

The permuted arm's exposure has never been measured. R1b's margin (+6.6) is the same size as the shift the defect produced in WA alone, so its sign under the correct design is genuinely unknown.

As designed, even a completed wave 5 yields only exploratory evidence about the corrected system. The pre-commitment to unchanged verdicts also opens a path to a fatal defect. If wave 5 removes the R1b or R2 effect and "confirmed" is still used as substantive support, a primary claim would stand on an effect the correction removed.

H5 is the most likely to survive: A3 gives a WA-Pareto AUC of 81.2 against 68.3 for WA (prereg.) with EF off.

Minimum remedy: before anyone inspects wave-5 outputs, file Amendment 6 that does two things.
- State that substantive claims about WA rest on the corrected-design contrasts.
- Pre-specify, for each of R1b, R2, H5 and H7, a rule that maps the sensitivity result to keep, qualify or withdraw.

Stronger remedy: a confirmatory replication of R1b, R2 and H5 under the corrected implementation on fresh seeds 16–31, with the same families and thresholds. That is roughly 6 cells × 16 seeds per dataset, which fits the CPU budget already used.

### W2: The narrative omits that the defect inflated WA's own primary endpoint
**Severity**: Major
**Evidence Anchor**: table: tab_A3, row Window-aware (prereg.), columns EF both and client
**Confidence**: 5 — values read from tab_A3 and cells.csv (efboth_wa 0.8567 ± 0.0215, efclient_wa 0.8057 ± 0.0699).

REPORT §0 item 2, §4 and the results-book abstract present the defect as a property of the top-k baselines ("Every fixed top-k baseline therefore measures this error"). For WA, §4 discusses only AUC: switching off server EF raises AUC by 2.2 points. Amendment 5 says WA and permuted are partly affected but gives no direction or size.

The table beside that text shows more. WA (prereg.) scores 85.7 ± 2.2 with EF on both sides, 80.6 ± 7.0 with the correct client-only EF, 80.0 ± 6.3 with EF off, and 85.6 with server-only EF. Its seed SD roughly triples.

Under the correct design, WA (prereg.) at 2.4 kbps sits about 4.4 points below fixed q8 on acc@7d, and q8 is essentially unaffected (85.0). An advisor reading §0 and §4 would conclude that the defect inflated only WA's margins over top-k.

Remedy: state the direction and size of the shift in WA's acc@7d and seed stability in §0, §4, the results-book abstract and every caption that cites R1. Add the acc@7d row to the §4 narrative.

### W3: The "correct" EF design still handicaps the top-k baselines
**Severity**: Major
**Evidence Anchor**: text: REPORT §4 "Ngay cả EF client đúng cũng làm hại top-k trong FedBuff bất đồng bộ (69,6 so với 88,0)"
**Confidence**: 4 — based on the A3 values and the wave-5 cell list in Amendment 5 and run_stats_journal.py sensitivity_F.

Amendment 5 makes client-only EF the corrected standard. It runs every arm under it and adds EF-off only for wa_ext and the top-k arms.

Client EF is a correct implementation, but whether it helps is an empirical property of each compressor under asynchronous FedBuff. Here it costs top-20 % about 18 points (69.6 ± 18.4 against 88.0 ± 0.8 with EF off). With EF off, top-20 % reaches an AUC of 85.2, above every WA arm at 2.4 kbps.

Pre-specified contrast (a) therefore still compares WA with a degraded top-k baseline. The choice of client EF as the standard was also made after A3's per-arm outcomes were visible.

Remedy: treat the EF mode as a per-arm hyperparameter. Compare WA with each baseline under that baseline's best EF mode, chosen on seeds not used for testing. Alternatively, report both modes for every arm at every wave-5 rate, including WA (prereg.) and permuted with EF off. Either way, say in Amendment 6 which comparison carries the claim.

### W4: R1b and R2 measure the cost of wrong window information, not its value
**Severity**: Major
**Evidence Anchor**: text: REPORT §3.1 "Thông tin về độ dài cửa sổ có giá trị thật: cùng thang nén, nếu xáo lịch pass thì kém hơn"
**Confidence**: 4 — based on the scheduler logic in sim.py (levels are chosen from the permuted duration, and a send succeeds only if it fits the true capacity) and the tables cited.

The permuted control feeds the scheduler wrong durations. It therefore picks levels that overflow the true window (failed sends) or that over-compress, so the contrast measures the harm of misinformation.

The value of window information is the gain over the best policy that lacks it, which is a window-unaware policy such as the best fixed level. Against that comparator, WA shows no advantage at the confirmatory operating point:
- EuroSAT, 2.4 kbps: fixed q4 scores 88.7 against 85.7 for WA (prereg.); AUC is 83.3 against 64.2.
- RESISC45 (tab_D): q4 scores 57.5 against 52.3.

The WA-minus-permuted contrast also mostly disappears at other rates (tab_E3): 86.7 against 85.6 at 1.2 kbps, and 88.5 against 88.6 at 38.4 kbps.

The confirmed verdicts are internally valid but support a narrower statement: the scheduler uses the window information it is given, and wrong information hurts it. Contribution 2's "value of window information confirmed on two datasets" does not follow.

Remedy: reword R1b and R2 as manipulation checks. Define the value of information as the best informed policy minus the best uninformed policy, both chosen on selection seeds, and estimate it per regime.

### W5: No confirmatory test against the strongest fixed baseline, and the regime map is assembled after the fact
**Severity**: Major
**Evidence Anchor**: text: REPORT §6 "khi không mức cố định nào lọt phần lớn cửa sổ (rate thấp, ít trạm, uplink hẹp)" and REPORT §0 "q4 không nằm trong family R1 đã định trước, nên đây là phát hiện thăm dò."
**Confidence**: 4 — based on the family definition in Amendment 4, the exploratory tables, and the row count of paired_explore.csv.

The R1 family replicates the conference family. It contains fixed q8 and the top-k levels but not fixed q4, although fixed q4 was run in the same campaign and belongs to the Pareto ladder. The strongest simple baseline is therefore never tested confirmatorily. R1a failed anyway, so the omission inflated nothing, but it leaves every favourable WA-versus-q4 statement exploratory.

The proposed regime-map contribution is built from contrasts chosen after inspecting the grid:
- 1 station: +7.4 [1.9; 13.2] against q4.
- 1.2 kbps: +3.7 acc@7d but −26 AUC against q4.
- Uplink 1/8: +2.2 [0.8; 3.5].

§5.3 calls the 1-station regime the best one in which to sell WA. paired_explore.csv holds 858 paired contrasts across 17 groups and three metrics, so a handful of uncorrected intervals that exclude zero are expected by chance. The 1.2 kbps and 1-station regimes also make the heaviest use of top-k uplink levels, so they are the most exposed to the defect.

Remedy: present the regime map as hypothesis-generating. If it is to be a contribution, preregister a confirmatory regime test on fresh seeds under the corrected EF design:
- Arms: WA and WA-Pareto against q4, q8 and top-k under its best EF mode.
- Regimes: 1 station, 2 stations, 1.2 kbps, uplink 1/8.
- Analysis: endpoint fixed in advance, Holm within each regime.

### W6: H7 is confirmed, but its contrast does not isolate window fit
**Severity**: Major
**Evidence Anchor**: text: REPORT §3.4 "Khoảng cách 5 điểm gần như bằng khoảng cách ở chế độ tập trung (linear 94,8 so với QI-KAN 89,6)."
**Confidence**: 4 — based on tab_B2, tab_E1, tab_E1b and confirm_H7 in run_stats_journal.py.

H7 compares the best linear head (5.1k) with the best compressed QI-KAN head (19.5k). The two arms differ in head family, size and compression, so the test cannot attribute the gap to window fit. The confirmed margins (4.9 to 6.7) match the centralised capacity gap at the default n_freq = 3, and the report itself concedes that H7 mostly reflects head capacity.

E1b shows QI-KAN reaching 93.9 centralised with n_freq = 1, which shrinks that gap to about 0.9. No federated QI-KAN run uses n_freq = 1, so H7 is confirmed against a comparator handicapped by an untuned hyperparameter. Only the 1/8 contrast involves the window at all.

Remedy: describe H7 as "a small linear head beats default-configured QI-KAN at every uplink ratio". Test window fit with a design that holds the head fixed and varies only whether its update fits: for example, MLP 19.4k uncompressed against compressed across ratios (tab_B2, tab_B3). Alternatively, add QI-KAN with n_freq = 1 to the H7 comparator set in a fresh-seed run.

### W7: All replicates share one pass schedule, so inference is conditional on one realised schedule
**Severity**: Major
**Evidence Anchor**: absence: REPORT §2 and §7 — expected a statement that all 16 seeds share one SGP4 pass schedule and an analysis varying the TLE epoch or simulation start time; checked REPORT §2 Thiết kế, §7 Hạn chế, Amendment 4 Thiết kế, tab_C and the fig09 caption
**Confidence**: 4 — from code: passes is a fixed input to run_simulation. The seed enters the schedule only through the permutation of the control arm and the C3 noise injection, and the stats.py docstring states the shared schedule.

Seeds vary only the data partition, initialisation and SGD order. The Wilcoxon tests therefore generalise over seeds conditional on a single realised schedule (one TLE snapshot, one start epoch, one 7-day window).

The deep, synchronised final-day drops reported in §3.3 are a symptom. Pass and buffer-flush events near t = 7 d fall at the same times in every replicate, so seed replication cannot average them out. C1 (Walker) and C4 (14 days) each add one more fixed schedule, not a sample of schedules.

Remedy: for at least the confirmatory contrasts, add a schedule factor, such as 4 start epochs spread across the TLE validity window × 4 seeds, or a random start offset per seed. Analyse with the schedule as a blocking or random factor, and state the conditional scope in Methods.

### W8: The primary endpoint is a single instant, and verdicts change with the evaluation window
**Severity**: Major
**Evidence Anchor**: text: REPORT §3.3 "Vì vậy acc@7d một thời điểm của nó dễ vỡ, và last-24h kém hơn."
**Confidence**: 4 — based on the curve-derived metrics in run_stats_journal.py (acc_final is the last evaluation point) and tab_A1.

acc@7d is the global model's test accuracy at the last evaluation point. In an asynchronous system whose aggregation events are fixed by the shared schedule, that instant can land on either side of a transient drop. The package shows the consequences:
- H5 gives +3.3 on acc@7d but −5.6 on last-24h, both significant.
- At 1.2 kbps, WA (prereg.) has the highest acc@7d of any arm (86.7) while its AUC is 55.7, against 81.9 for q4.
- R2 and H7 are decided on acc@7d alone.

The endpoint was preregistered and cannot be switched. Remedy:
- Report every confirmatory contrast on a time-averaged endpoint (last-24h, already computed) next to acc@7d.
- Flag any verdict whose sign differs between endpoints.
- Do not pick exploratory winners by acc@7d.

### W9: The determinism claim is broader than its evidence
**Severity**: Major
**Evidence Anchor**: text: results_book Fig. 11 caption "checked for cross-machine reproducibility with canary runs repeated on every notebook" and REPORT §6 "Tái lập từng byte, có canary và preregistration."
**Confidence**: 3 — based on determinism.json and the W0 record. The severity reflects that this is pitched as the lead contribution.

determinism.json lists a single CPU model (Intel Xeon @ 2.20 GHz) for all 4,630 runs, 8 duplicated jobs and 2 canary rows, with 0 mismatches. At W0 step 0, Intel and AMD diverged. The adopted setting (step 2) was never observed on AMD.

The report discloses this limit, but the draft caption says "cross-machine" and §6 proposes byte-level reproducibility as the most solid contribution. Two further scope limits are not stated:
- The RESISC45 features were extracted on a GPU, outside the pinned CPU path.
- Bit identity also depends on the torch and MKL versions in the Kaggle image.

Remedy: scope the claim to bit-identical results across notebooks with the same CPU model under the pinned stack, naming the versions. Publish the hashes of the feature files. Either run the canary on an AMD or local machine and report the outcome, or drop "cross-machine".

### W10: The Amendment 5 sensitivity plan omits H7 and the direct H5 contrast
**Severity**: Minor
**Evidence Anchor**: text: Amendment 5 "Câu trả lời mà wave 5 phải cho được: kết luận nào của R1/R2/H5 còn đứng khi bỏ lỗi EF server."
**Confidence**: 4 — based on the F1/F2 cell lists in Amendment 5 and sensitivity_F in run_stats_journal.py.

H7 keeps its verdict with no planned check, although several of its arms use ladders with top-k levels:
- QI-KAN comparators at 1/8 and 1/2: WA (prereg.) and WA-Pareto.
- Linear arms at 1/8 and 1/4: WA-Pareto.

EuroSAT linear under client EF is not in F1. The direct H5 contrast (wa_ext minus wa under client EF at 2.4 kbps) can be computed from F1 but is not among pre-specified analyses (a) to (c).

Remedy: add both to Amendment 6 before unblinding. Given A3, the H7 margins are expected to grow, which is worth confirming rather than assuming.

### W11: The held-out status of the H5 and H7 test seeds cannot be audited
**Severity**: Minor
**Evidence Anchor**: absence: Amendment 4 H5 and H7 entries and REPORT §1 — expected a per-experiment record of which conference arms and seeds were observed before Amendment 4; checked Amendment 4, REPORT §1, §3.3, §3.4 and the tab_confirmatory caption
**Confidence**: 3 — this is an audit gap, not evidence of leakage.

The package says H5 came from conference E6 (seeds 0–4) and H7 from conference E5c (seeds 0–7). The conference used 5, 8 or 16 seeds depending on the experiment, and journal E5c carries a WA (Pareto) column. A reader therefore cannot verify that no conference run exposed WA-Pareto against WA (prereg.) on seeds 5–7, or linear against compressed QI-KAN on seeds 8–15.

The journal harness is new, but the same seed implies the same partition and initialisation, so earlier observations would be highly correlated with the journal values.

Remedy: add a table listing, for each conference experiment, the arms and seeds observed.

### W12: The effect estimate does not match the test's estimand, and test conventions are unstated
**Severity**: Minor
**Evidence Anchor**: text: REPORT header "Δ là hiệu mean ghép cặp, đơn vị điểm phần trăm."
**Confidence**: 4 — based on paired_test and boot_ci_mean in the cited code.

The Wilcoxon signed-rank test targets the pseudo-median of paired differences, while Δ and its interval are the mean paired difference. With skewed differences, as in WA minus permuted where some permuted seeds collapse, the two can diverge. Percentile bootstrap intervals with n = 8 (H7) and n = 11 (H5) tend to undercover. The package does not state how zero differences, ties or exact-versus-approximate p are handled; the code uses zero_method wilcox with the SciPy default method.

Remedy: for confirmatory contrasts, report the Hodges–Lehmann estimate with its exact signed-rank interval next to the mean Δ, or use BCa intervals. State the zero, tie and exact-versus-approximate conventions.

### W13: The ± term is undefined in most tables, and some rounding is inconsistent
**Severity**: Minor
**Evidence Anchor**: table: tab_A1, caption (no definition of the ± term)
**Confidence**: 5 — cells.csv confirms that ± is the seed SD.

Only tab_R1 defines ± (s.d.). The report header says intervals are bootstrap 95 % CIs, so a reader can take 80.6 ± 7.0 as a CI half-width. QI-KAN q4 at uplink 1/4 is printed as 88.8 in §3.4 and 88.7 in tab_B2 (the 16-seed mean is 88.75).

Remedy: define ± in every caption and apply one rounding rule.

### W14: The machine output labels exploratory E3 strata as confirmatory
**Severity**: Minor
**Evidence Anchor**: dataset: results/j/stats/paired_explore.csv, group E3, column exploratory
**Confidence**: 5 — I inspected the file and the generating line in run_stats_journal.py.

Every E3 row carries exploratory = False, including the 1.2, 9.6 and 38.4 kbps strata that Amendment 4 classes as exploratory. The cause is the expression `exploratory: g not in ("E3",)`. The E3 2.4 kbps stratum also duplicates R1 with a separately computed Holm family, so table builders that read this file could mislabel contrasts or pick the wrong p.

Remedy: set the flag per stratum, and read R1 p-values only from confirmatory.json.

### W15: The confirmatory verdicts are conditional on an unfavourable FedBuff operating point
**Severity**: Minor
**Evidence Anchor**: text: REPORT §5.3 "cấu hình cơ sở K = 4 được chọn từ bản hội nghị, không phải tối ưu"
**Confidence**: 4 — based on tab_C and the §5.3 text.

All confirmatory tests run at K = 4. This is the point at which WA's AUC deficit is largest: 64.2 at K = 4 against 82.4 at K = 8. C2 has no permuted arm, so the generality of R1b across K is untested.

Remedy: state that the verdicts are conditional on K = 4, and if feasible add the permuted arm at K = 2 and K = 8.

### W16: The fairness check for the QI-KAN negative result is incomplete
**Severity**: Minor
**Evidence Anchor**: table: tab_E1b, last row (QI-KAN n_freq sweep)
**Confidence**: 3 — the package gives no parameter counts for each n_freq.

The n_freq sweep exists only in the centralised setting. The package does not say whether the 19.5k budget is re-matched at n_freq = 1. Every federated QI-KAN result, including the base configuration of all WA experiments, uses n_freq = 3.

Remedy: report parameter counts for each n_freq, state how n_freq would be selected (on validation), and rerun at least the decisive federated configuration with n_freq = 1.

### Questions for the authors
1. At 2.4 kbps, what are the permuted arm's uplink level mix, its share of failed transmissions and its number of top-k uplink sends? These determine its exposure to the defect relative to WA.
2. Was client-only EF chosen as the corrected standard before or after the per-arm A3 outcomes were inspected? What rule will set each baseline's EF mode in the corrected comparison?
3. Which conference experiments observed which arms on which seeds?
4. Is the RESISC45 feature file hashed, and can it be regenerated deterministically?
5. Does the seed change anything about the pass schedule, such as the start epoch or station availability?

## Arithmetic Receipts

### AR1
procedure_id: p_from_test_statistic
evidence_anchor: table: tab_R1, p_Holm entries printed as 2.1e-04
reported_inputs: paired Wilcoxon signed-rank, two-sided, n = 16 seeds, Holm over 7 arms per metric, reported p_Holm 2.1e-04 (tab_R1), stated p_min 3,05e-5 (Amendment 4)
assumptions: exact null distribution of the signed-rank statistic with no zero differences, as implied by the stated p_min, and Holm step-down with m = 7 as stated in the tab_R1 caption
derivation: outside the bounded t/z/F/chi-square families, advisory audit only; exact two-sided floor 2/2^16 = 3.0518e-5; Holm first step 7 x 3.0518e-5 = 2.1362e-4; later floor-level steps (6x, 5x) are lifted to 2.1362e-4 by Holm monotonicity
derived_value_or_range: advisory only, 2.1362e-4 (no bounded-procedure value)
comparison_rule: advisory agreement at the two significant digits printed; no verdict issued because the test family is outside the bounded procedure
status: not_computable
not_computable_reason: nonstandard_p_procedure
tail_convention: two-tailed

### AR2
procedure_id: p_from_test_statistic
evidence_anchor: table: tab_confirmatory, R2 rows p_Holm 6.1e-05
reported_inputs: paired Wilcoxon signed-rank, two-sided, n = 16 seeds, Holm family of 2 (R2), reported p_Holm 6.1e-05 for both rows, r_rb = 1,0 (REPORT §3.2)
assumptions: exact null distribution with no zero differences, and Holm with m = 2 as stated in Amendment 4
derivation: outside the bounded families, advisory audit only; r_rb = 1.0 implies all 16 differences share one sign, so W- = 0; exact two-sided p = 2/2^16 = 3.0518e-5; Holm 2 x 3.0518e-5 = 6.1035e-5 for the first row, and the second row is lifted to the same value
derived_value_or_range: advisory only, 6.1035e-5 (no bounded-procedure value)
comparison_rule: advisory agreement at the two significant digits printed; no verdict issued
status: not_computable
not_computable_reason: nonstandard_p_procedure
tail_convention: two-tailed

### AR3
procedure_id: p_from_test_statistic
evidence_anchor: table: tab_confirmatory, H5 row p_Holm 0.003
reported_inputs: paired Wilcoxon signed-rank, two-sided, seeds 5-15 (n = 11), Holm over 3 metrics, reported p_Holm 0,003 for all three metrics, stated p_min 9,8e-4 (Amendment 4)
assumptions: exact null distribution with no zero differences, and Holm with m = 3 as stated in Amendment 4
derivation: outside the bounded families, advisory audit only; exact two-sided floor 2/2^11 = 9.7656e-4 (matches stated 9,8e-4); Holm 3 x 9.7656e-4 = 2.9297e-3, and the remaining floor-level steps are lifted to the same value
derived_value_or_range: advisory only, 2.9297e-3 (no bounded-procedure value)
comparison_rule: advisory agreement at the three decimals printed; no verdict issued
status: not_computable
not_computable_reason: nonstandard_p_procedure
tail_convention: two-tailed

### AR4
procedure_id: p_from_test_statistic
evidence_anchor: table: tab_confirmatory, H7 rows p_Holm 0.031
reported_inputs: paired Wilcoxon signed-rank, two-sided, seeds 8-15 (n = 8), Holm over 4 uplink ratios, reported p_Holm 0,031 for all four ratios, stated floor 0,031 (Amendment 4)
assumptions: exact null distribution with no zero differences, and Holm with m = 4 as stated in Amendment 4
derivation: outside the bounded families, advisory audit only; exact two-sided floor 2/2^8 = 7.8125e-3; Holm 4 x 7.8125e-3 = 3.125e-2, and the remaining floor-level steps are lifted to the same value
derived_value_or_range: advisory only, 3.125e-2 (no bounded-procedure value)
comparison_rule: advisory agreement at the three decimals printed; no verdict issued
status: not_computable
not_computable_reason: nonstandard_p_procedure
tail_convention: two-tailed

### AR5
procedure_id: p_from_test_statistic
evidence_anchor: text: REPORT §0 R1b row "p_Holm = 8,5e-4, r = 0,91"
reported_inputs: paired Wilcoxon signed-rank, two-sided, n = 16, Holm over 7 arms (acc@7d), reported p_Holm 8,5e-4 and rank-biserial r 0,91 for WA minus permuted, the other five arms in the family at 2.1e-04 and q8 at 0.433 (tab_R1)
assumptions: exact null distribution with no zero differences; the signed-rank statistic is not printed, so a joint reachability argument is used
derivation: outside the bounded families, advisory audit only; there are 14 subsets of ranks 1..16 with sum at most 6, so W- = 6 gives a two-sided p of 2 x 14/65536 = 4.2725e-4; with five arms at the floor and q8 last, permuted is Holm step 6 of 7, so 2 x 4.2725e-4 = 8.5449e-4; r_rb = (130 - 6)/136 = 0.9118
derived_value_or_range: advisory only, p_Holm 8.5449e-4 and r_rb 0.9118 jointly reachable at W- = 6 (no bounded-procedure value)
comparison_rule: advisory joint agreement of both printed values at the precision printed; no verdict issued
status: not_computable
not_computable_reason: nonstandard_p_procedure
tail_convention: two-tailed

### AR6
procedure_id: grim
evidence_anchor: table: tab_R1, Window-aware (prereg.) acc@7d 85.7 ± 2.2
reported_inputs: mean acc@7d 85.7 percent over n = 16 seeds, per-seed accuracy on a test set whose size is not stated in the package
assumptions: none licensed beyond n = 16, because the per-seed granularity (one divided by the test-set size) is not reported
derivation: GRIM needs the granularity of the per-seed values; with the test-set size unstated the reachable set of 16-seed means cannot be enumerated
derived_value_or_range: not derived
comparison_rule: not applied because a required input is missing
status: not_computable
not_computable_reason: scale_granularity_unknown

---

# Phase 2 card: Journal-Fit Reviewer

contract_role: eic
## Dimension Scores

### D1: methodology_rigor
score: not_assessed

### D2: writing_and_structure
score: block
trigger: "A headline claim cannot be traced to any table or figure, or the table or figure it cites reports a different value, metric, configuration or seed count than the text states"

## Review Body

### Reviewer stance and scope

I review from the Journal-Fit seat, as an associate editor for an IEEE Transactions venue covering non-terrestrial networking and federated learning. The package has five parts: a Vietnamese advisor report, preregistration Amendments 4 and 5, an English IEEEtran results book with draft captions, 19 generated LaTeX tables, and 12 figures, which I viewed as PNGs. I judged the English material against Transactions conventions and judged the whole package on how well it converts into a Transactions paper. The Vietnamese report is an internal document, so I did not penalise its language. I did check its numbers against the exhibits. I did not assess D1. Where a presentation defect touches rigor, I name it and leave the judgement to the methodology seat. Cells left pending by Amendment 5 ("--") are not penalised in themselves.

### Summary assessment

The package documents a preregistered, bit-reproducible journal extension of a conference study. The study schedules per-pass update compression for asynchronous FL over a real LEO constellation: 20 Planet Flock satellites, an SGP4 pass schedule, FedBuff, EuroSAT and RESISC45, 16 seeds per cell and 4,630 runs. Its evidential standard is high for this sub-field. The confirmatory tests were fixed before any run. The failed primary replication (R1a) is reported as failed. An implementation error in server-side error feedback (EF) is disclosed, with a sensitivity wave specified before it runs.

The empirical picture is clear and useful:
- Knowing the window has real value against a permuted schedule (R1b, R2).
- At the base configuration, a well-chosen fixed 4-bit level matches window-aware (WA) scheduling.
- WA helps clearly only when contact is scarce.
- An uncompressed linear head that fits the window beats every compressed QI-KAN configuration (H7).
- The quantum-inspired head is a negative result.

In substance the package is close to a Transactions paper. In form it is not. The claim-to-evidence chain breaks where it matters:
- AUC and stability numbers that the narrative relies on are absent from the exhibits.
- The main time-series figure mislabels its "best fixed" baseline.
- The EF caveat is missing from the confirmatory R1 table.

The English captions are also inconsistent about uncertainty notation, labels and head sizes. Finally, the method-paper framing implied by the title is not supported by the package's own confirmatory results. Every D2 defect can be fixed by regenerating exhibits and rewriting captions. The framing and significance concerns depend on wave 5.

### D2 scoring rationale

The block binds to the traceability clause of my Phase 1 block trigger, which is met in three independent ways:
- **(i)** The report's AUC and stability claims for E2, C2, C4 and E5c, the q4 stability advantage and the one-station q4 comparison appear in no table, or only graphically (W1).
- **(ii)** The H5 section cites tab_A1 for values on held-out seeds 5 to 15. tab_A1 covers all 16 seeds and has no last-24h column (W2).
- **(iii)** The caption of Fig. fig03 states a best-fixed selection rule that its panels do not follow (W3).

The other block clauses are not met:
- A reader can tell which conclusions were pre-specified, through tab_confirmatory, the abstract of the results book and the Amendment 5 sensitivity labels.
- All exhibits come from the v1 snapshot (commit 8fdac67), with pending cells visible as such.
- Arm names drift (W8), but the configuration can still be identified.

Many warn-level conditions are also present (W4 to W15). Because D2 is a normal-priority dimension, this seat's score carries no block class.

### Journal fit

Topically, FL over LEO with link-window-aware compression sits squarely within NTN and edge-learning scope. Which venue fits depends on what the paper claims.

**Communication-theory Transactions.** For TWC- or JSAC-type venues the system model is thinner than referees there expect:
- capacity is rate × (duration − 10 s), with no fading, packet loss or ground-station contention;
- features come from a frozen ResNet-18 and only the head is trained.

The package itself lists the link model as limitation 3.

**Venues that reward reproducible empirical ML-for-networking studies.** At such venues (for example IEEE Transactions on Machine Learning in Communications and Networking, IEEE TNSE or IEEE TMC), or at a systems-oriented aerospace venue (IEEE TAES), the preregistered, canary-enforced, bit-reproducible design is a real differentiator. I would steer the advisor to TMLCN or TNSE first and check their current scope statements before committing.

**Length.** Twelve figures and 19 tables exceed the usual budget of a regular Transactions paper. A plausible main-text set:
- **Figures:** fig01 harness, fig02 capacity, fig04 R1 forest, fig06 regime map, fig07 model-fits-window, fig08(c) geometry, fig12 EF sensitivity.
- **Tables:** an expanded tab_confirmatory, tab_R1 with its caveat, tab_C with q4 and permuted rows, tab_E1 with the n_freq sweep, and merged F1/F2.

Everything else goes to the supplement.

### Originality

Each system ingredient is established on its own: TLE/SGP4 pass schedules, FedBuff aggregation, quantisation, top-k and EF. The novelty lies in the combination and in the evidential standard. Three elements look new for this sub-field:
1. **The harness:** an open, canary-enforced, bit-reproducible harness with preregistered confirmatory families. This is rare in satellite-FL papers.
2. **The regime map:** it pins down when window awareness helps (scarce contact, narrow uplink, low rate) and when a fixed level that fits suffices.
3. **The EF pitfall:** server-side error feedback double-counts the residual when the server compresses deltas against a tracked replica of the client.

Item 3 may be the most transferable result. Its novelty must first be checked against the bidirectional-compression literature, where server-side replica tracking and error feedback are analysed (for example DoubleSqueeze, EF21-P and preserved-central-model methods). I have not verified how much they overlap. The advisor should check against the project's verified citation ledger before claiming it as new.

The QI-KAN negative result is honest but has low novelty. At n_freq = 1 the head reduces to a sin/cos feature layer, as the report itself notes.

### Significance

Significance is conditional. Suppose wave 5 leaves R1b, R2 and the scarce-contact advantage intact under client-side EF. The paper then gives designers an actionable rule: size the post-compression update to the window, and add window-aware switching only where no fixed level fits most passes. The reach is the NTN-FL sub-field, not the whole discipline.

The strongest WA regime (one ground station: +7.4 points over q4, CI [1.9; 13.2]) is exploratory, its interval is wide, and it involves EF-affected arms (W17).

### Strongest framing for a Transactions paper

**Working title:** "When Does Knowing the Contact Window Help? A Preregistered, Bit-Reproducible Study of Update Compression for Federated Learning over LEO Constellations". Keep "quantum-inspired" out of the title and the claims.

**Contributions, in order:**
1. The deterministic open harness and the preregistered protocol.
2. The regime map, including the finding that a correctly chosen fixed level suffices outside scarce-contact regimes.
3. The model-fits-window design rule across two datasets, including RESISC45, where even the linear head must be compressed.
4. The EF double-counting pitfall, with sensitivity results.
5. The matched-budget negative result for KAN-type heads, with a fairness sweep.

**Section order:**
1. System model: geometry, capacity, an explicit direction convention, FedBuff, codecs and EF modes.
2. Policies, with the window-aware rule given as an algorithm.
3. Protocol: preregistration, determinism and statistics.
4. Confirmatory results.
5. Regime map and mechanism.
6. Model-fits-window.
7. EF sensitivity.
8. Head families.
9. Limitations.

### Desk-reject risks a handling editor would act on

1. **Method framing.** A "we propose window-aware compression" framing sits next to a failed preregistered primary test and parity with a fixed 4-bit level (W16).
2. **Timing.** Submitting before wave 5, or showing the EF-affected top-k gaps as evidence (W4, W17).
3. **Link realism.** The link model is too simple for a communication-theory venue (see Journal fit).
4. **Base model.** Every scheduling experiment uses a head the paper itself shows is dominated. A referee can argue the scheduling problem is self-inflicted. Pre-empt this by leading with model-fits-window and the RESISC45 case.
5. **Hype vocabulary.** The project's working title includes "quantum-inspired". The results book has already dropped it, which is right.

### Structural coherence, title and abstract

The advisor report is coherent from §0 to §7: summary, confirmatory results, the error, exploratory results, the proposed story, then limitations. The conclusions follow from the tables it cites, except where noted in W1 to W3.

The results book is an exhibit collection with no prose. Its abstract is a good model of candid writing. It places the setting and harness figures last and has no conclusion; report §6 plays that role. Converting it means writing every section from scratch, which is expected for a results package. The defects below are the ones that would cost the advisor time, or would carry errors into the paper.

### Preliminary journal-fit signal

This signal is non-binding and is given for the synthesizer. The package is not yet ready to submit. Submitted to a Transactions venue today, it would draw at best a major-revision response, driven by framing (W16) and the pending wave (W17), not by presentation. The D2 presentation defects alone are minor-revision work.

### S1: Confirmatory and exploratory analyses are separated up front, and the failed primary test is reported as failed
**Evidence Anchor**: text: results_book.tex abstract "were fixed in preregistration Amendment~4 before any run"

The confirmatory family is declared before any data and summarised in one table (tab_confirmatory). R1a is shown as "no" next to the confirmed tests, and the report sets the replication verdict beside the conference verdict. Transactions referees rarely see this.

### S2: The implementation error is disclosed transparently, in a dated amendment
**Evidence Anchor**: text: preregistration Amendment 5 header "wave hiệu chỉnh 5 là PHÂN TÍCH ĐỘ NHẠY, không đổi phán quyết khẳng định"

The EF double-counting is traced to code, checked by a unit test and dated. The original verdicts are kept as the record, and the sensitivity analysis is specified before it runs. The caption of Fig. fig04 and tab_A3 already carry the caveat.

### S3: Every number is generated by scripts and tied to a commit
**Evidence Anchor**: text: REPORT.md §9 "Commit chứa bản v1 (4.630 run)"

The tables, figures and LaTeX macros are generated from results/j by named scripts. Each run records cfg_hash, seed, CPU model and a sha256 of its accuracy curve. A forbidden-string gate runs over the book. The paper's numbers can therefore be traced and kept up to date.

### S4: The report already proposes a framing that the evidence supports, and it bans hype vocabulary
**Evidence Anchor**: text: REPORT.md §6 "Không dùng các chuỗi cấm"

§6 already lists the harness, the regime map, model-fits-window and honest negative results as the contributions, and it bans "quantum advantage" and similar phrasing. This is the right basis for the paper. W16 asks that the title and exhibits follow it.

### S5: The visual encoding is consistent across figures
**Evidence Anchor**: figure: fig06_regime_map.png (one colour and marker per policy, shared with fig03, fig08, fig09 and fig11)

WA (prereg.) is always blue circles, WA (Pareto) teal diamonds, Fixed 8-bit orange squares, Fixed 4-bit pink triangles and the permuted control a dashed yellow line. Panel letters, axis units and 95% CI bands are present throughout. Font sizes in the PNGs read at roughly 8 pt at the stated column widths.

### S6: The forest plot is self-contained
**Evidence Anchor**: figure: fig04_forest_R1.png (in-figure note defining n, CI type, the filled-marker rule and the off-scale arrows)

Fig. fig04 states n = 16, bootstrap 95% CIs, filled marker for p_Holm < 0.05, and the value printed for off-scale effects. Its caption carries the EF caveat. This is the standard the other exhibits should meet.

### S7: The negative result for the head family is reported at matched budgets on two datasets
**Evidence Anchor**: table: journal/tables/tab_E1.tex (four head families at three budgets, EuroSAT and RESISC45)

The head comparison uses matched parameter budgets, two datasets, selection on validation data and 16 seeds. It is paired with learning-rate and n_freq sweeps (tab_E1b), which anticipate the obvious fairness objection.

### W1: Co-primary AUC and stability metrics are missing from most exhibits, so several headline claims cannot be traced
**Severity**: Major
**Evidence Anchor**: text: REPORT.md §5.3 "Độ hụt AUC của WA chỉ xuất hiện với FedBuff (bất đồng bộ, K = 4)"
**Confidence**: 5 (checked every table and figure in the package against each number in the report)

Amendment 4 makes normalised AUC co-primary for R1 and primary for H5, and makes last-24h the stability metric. Yet only tab_R1, tab_A1, tab_A2 and tab_F1 carry AUC or last-24h. tab_B1, tab_B2, tab_B3, tab_C, tab_C3, tab_D, tab_E2, tab_E4 and tab_E5c report acc@7d only.

The following claims therefore exist only in the CSV files, not in any exhibit:
- E2's finding that the AUC deficit appears only with FedBuff at K = 4 (AUC about 83 for FedAvg and FedProx);
- C2's finding that the deficit nearly vanishes at K = 8 (82.4 vs 64.2);
- C4's 14-day AUC (72.9 vs 83.9) and the permuted arm's 81.6;
- the MLP-vs-linear AUC gap of −2.7 in §0 item 4;
- q4's +13.1 last-24h advantage over WA-Pareto in §0 item 3;
- the one-station comparisons with q4 and the permuted arm. tab_C has no rows for either, and Fig. fig08(c) shows them only graphically.

Contribution 2 of the proposed story ("WA pays in stability under FedBuff") rests on exactly these contrasts, and the advisor cannot cite them from the paper's own exhibits.

**Remedy:**
- Regenerate the exploratory tables with acc@7d, AUC and last-24h, or add one companion AUC/last-24h table.
- Add q4 and permuted rows to tab_C.
- Add a paired-Δ [95% CI] column wherever the report states a paired contrast.

### W2: The confirmatory sections cite exhibits that use a different seed set or omit the tested arm
**Severity**: Minor
**Evidence Anchor**: text: REPORT.md §3.3 "Kết quả trên seed held-out 5–15"
**Confidence**: 5 (read §3.3 and §3.4 against tab_A1, tab_confirmatory and Fig. fig06(b))

§3.3 cites tab_A1 for H5 and reports values on the held-out seeds. tab_A1 covers all 16 seeds, so its AUC difference is about 8.9 rather than +9.2, and it has no last-24h column. The acc@7d of +3.3 and last-24h of −5.6 that qualify the H5 verdict appear in no exhibit, because tab_confirmatory lists only the AUC row.

§3.4 cites Fig. fig06(b) for H7. That panel omits Fixed 4-bit, which is H7's QI-KAN comparator at ratio 1/4, and it omits the MLP rows.

**Remedy:**
- Add H5's secondary metrics on seeds 5 to 15 to tab_confirmatory.
- Mark tab_A1 and tab_B2 as "n = 16, descriptive".
- Add Fixed 4-bit to Fig. fig06(b).

### W3: The caption of Fig. fig03 states a best-fixed selection rule that its panels do not follow
**Severity**: Major
**Evidence Anchor**: figure: fig03_time_by_rate.png (panel titles "1.2 kbps · best fixed: top-5% 4b" and "2.4 kbps · best fixed: 8-bit", against the caption rule in results_book.tex)
**Confidence**: 5 (panel titles read from the PNG; values checked in tab_B1 and tab_E3)

The caption says the best fixed level "is chosen per rate by mean accuracy at day 7". In fact the panels pick only from the preregistered R1 family, which excludes q4:
- At 2.4 kbps the panel shows 8-bit (85.0), while Fixed 4-bit reaches 88.7 (tab_B1).
- At 1.2 kbps it shows top-5% 4-bit (25.0, tab_E3), an arm the authors now say measures the EF error, while Fixed 4-bit reaches 83.1.

This is the main time-series figure. A reader would infer that WA beats "the best fixed level" by about 60 points at 1.2 kbps. The package's own §0 item 3 reports +3.7 over q4, with a 26-point AUC loss.

**Remedy:** do one of the following.
- Redraw the figure with the overall best fixed level (q4 included) and mark the R1-family arm separately.
- Or restate the caption as "best level within the preregistered R1 family (q4 not included)" and flag the 1.2 kbps top-k curve as affected by the EF error.

### W4: The confirmatory R1 table shows the EF-affected top-k gaps in bold, with no caveat
**Severity**: Major
**Evidence Anchor**: table: journal/tables/tab_R1.tex (bold Δ in the four fixed top-k rows, e.g. +74.7, under a caption that does not mention error feedback)
**Confidence**: 5 (read every caption of an exhibit that contains a fixed top-k arm)

tab_R1 bolds +74.7, +59.6, +61.4 and +64.5, plus their AUC and last-24h counterparts, under the rule |Δ| > 2σ and p_Holm < 0.05. Yet Amendment 5 states that these gaps must not be used as evidence for WA.

The caveat appears in the caption of Fig. fig04 and in tab_A3, F1 and F2. It is missing from:
- tab_R1;
- tab_E3 (top-k rows at four rates);
- tab_E4 (a top-20% row, with a caption that presents it as the conference comparator);
- Fig. fig08(b).

A reader who sees only the confirmatory table will take the bold entries as the strongest evidence for window-aware scheduling.

**Remedy:**
- Unbold or grey the top-k rows.
- Add a footnote marker stating that these arms measure the server-side EF double-counting (Amendment 5) and are not evidence for WA.
- Apply the same marker to every exhibit that contains a fixed top-k arm.

### W5: The confirmatory table omits part of the preregistered decision rule
**Severity**: Minor
**Evidence Anchor**: table: journal/tables/tab_confirmatory.tex (columns Test, Statement, Seeds, Δ, p_Holm, Confirmed; no effect-size or interval column)
**Confidence**: 5 (compared the table columns with the Amendment 4 decision rule)

Amendment 4 confirms a test only if all three conditions hold: the predicted direction, p_Holm < 0.05 and |r_rb| > 0.5. R1a also requires the 2σ noise floor. tab_confirmatory reports only Δ and p_Holm, so "Confirmed: yes" cannot be checked from the table. The report gives r_rb for R1b (0.91) and R2 (1.0), but not for H5 or H7, and no exhibit gives the CIs.

**Remedy:** add r_rb and bootstrap 95% CI columns, plus a footnote with R1a's 2σ value. The methodology seat may also want to check the criteria.

### W6: The meaning of ± is undefined in most table captions and appears to contradict the preregistered descriptive standard
**Severity**: Minor
**Evidence Anchor**: table: journal/tables/tab_A1.tex (cells such as 85.7 ± 2.2, identical to the mean ± s.d. in tab_R1, under a caption that does not define ±)
**Confidence**: 4 (the s.d. reading is inferred from identical values in tab_A1 and tab_R1)

Only tab_R1 says "mean ± s.d.". The other tables print ± without definition. Because tab_A1's 85.7 ± 2.2 equals the s.d. in tab_R1, the exploratory tables appear to report s.d. However, report §5 and Amendment 4 say exploratory results are described as mean ± bootstrap 95% CI, and the figure captions use 95% CI bands. Readers will mix the two.

**Remedy:** name the quantity in every caption, and preferably report CIs or CIs of the paired differences, as preregistered. For the methodology seat, this is also a question of conformance with the preregistration.

### W7: Exploratory labelling is incomplete, although the report says it is complete
**Severity**: Minor
**Evidence Anchor**: text: REPORT.md §5 "Mọi bảng đều dán nhãn"
**Confidence**: 5 (checked every table and figure caption for the label)

Amendment 4 requires every exploratory table and figure to be labelled, and §5 says every table is. In practice:
- tab_D, tab_E1 and tab_B2 carry no "exploratory" label;
- among the figures, only fig08's caption says "Exploratory". Those of fig05, fig06, fig07, fig09, fig10 and fig11 do not.

**Remedy:** label every non-confirmatory caption. Mixed exhibits (tab_B2, tab_D, tab_E3) should state which row or column is confirmatory.

### W8: Head sizes, arm names and units drift between exhibits
**Severity**: Minor
**Evidence Anchor**: figure: fig07_model_fits_window.png (point labels QI-KAN 20.4k, MLP 19.4k and KAN 18.8k, where tab_E5c lists the same heads as 19.5k)
**Confidence**: 5 (cross-read labels in the figures, tables and report)

**Head sizes.** The same head appears under different sizes:
- QI-KAN: 19.5k in tab_B1, tab_E5c and report §2, but 20.4k in fig07 and report §5.4;
- MLP: 19.5k in tab_B2 and tab_E5c, but 19.4k in fig07;
- KAN: 19.5k vs 18.8k;
- the large heads: 80k vs 79.9k.

In a model-fits-window argument the update size is the variable of interest, so the paper needs one convention. For example, use the nominal budget in the text and give actual counts and bytes in one table.

**Arm names.** Most tables use "prereg." and "Pareto". tab_confirmatory uses "wa", "wa-ext", "none" and "q4". tab_B3 uses code-style labels ("linear none", "mlp WA (Pareto)").

**Units.** The H7 prediction compares 20.5 KB with 12.8 KiB, although §1 lists KB/KiB mixing as fixed.

**Smaller items:**
- R1a's Δ is +0.65 in tab_confirmatory but +0.6 in tab_R1.
- p-values are printed as 8.5e-04 rather than in IEEE style.
- tab_C's caption labels a 14-day row as acc@7d.

**Remedy:** keep one glossary of arm names and sizes, and have the table and figure generators apply it.

### W9: Two figures encode categories by colour alone, including red/green pairs
**Severity**: Minor
**Evidence Anchor**: figure: fig05_mechanism.png panel (b) (ten compression levels distinguished by hue alone)
**Confidence**: 4 (visual judgement from the PNGs; no colour-vision simulation run)

Fig. fig05(b) separates ten levels by colour only. The confusable pairs include top-20% (green) vs top-5% (red), and 4-bit (pink) vs top-2% (light red). Fig. fig04 colours its off-scale arrows green or red with no key. These pairs fail for readers with red-green colour-vision deficiency and in greyscale print, although §8 says the palette was validated.

**Remedy:** hatch or directly label the bar segments, or group the top-k levels under one family of shades. Define or drop the arrow colours in fig04.

### W10: The single-column horizon figure cannot be read, and several other figures have local legibility problems
**Severity**: Minor
**Evidence Anchor**: figure: fig09_horizon_14d.png (single-column figure, six overlapping unsmoothed series over 14 days)
**Confidence**: 4 (visual judgement at the stated single-column width)

At 3.5 in, Fig. fig09 does not show what it is cited for: a WA-minus-permuted gap of 7.3 points persisting at 14 days (report §5.3). Its caption also does not say whether the 6-h smoothing of fig03 applies. Other figures have local problems:
- **Fig. fig05(c):** the same tangled-line problem. It now duplicates fig12 while showing only the flawed "both" mode and the "off" mode, not the correct client-only design.
- **Fig. fig07:** the caption does not define the shaded region.
- **Fig. fig10(b):** no x-tick labels below 50k.

**Remedy:**
- fig09: smooth it as in fig03 or plot daily means, keep three series and move it to the supplement.
- fig05(c): replace it with fig12.

### W11: The n_freq sweep sits in a malformed table row and in no figure
**Severity**: Minor
**Evidence Anchor**: table: journal/tables/tab_E1b.tex (final row, QI-KAN n_freq = 1/3/5/8, set under the learning-rate column headers)
**Confidence**: 5 (read from the table source)

§0 item 5 says the paper must report the n_freq sweep. In tab_E1b it is a single row whose four values run under the learning-rate headers, so 93.9 can be misread as the result at lr = 3e-4. Fig. fig10(c) shows only the learning-rate sweep.

**Remedy:** give n_freq its own column block, or its own panel in fig10.

### W12: The results book, the generated exhibits and the report's cross-references are out of sync
**Severity**: Minor
**Evidence Anchor**: absence: journal/results_book.tex — expected an inclusion of the generated tab_E3, or a note retiring it; checked all 18 tabfile calls in results_book.tex, the table citations in REPORT.md sections 3 to 5, and the REPORT.md section 8 inventory
**Confidence**: 5 (listed the tabfile calls and the report's table and figure citations)

**tab_E3.** It is generated, but the book does not include it and the report does not cite it, although §8 says the book collects every exhibit. It largely duplicates tab_B1 plus the EF-affected top-k rows.

**Figure numbering.** The book prints figures in an order that makes fig03 into Fig. 1 and fig12 into Fig. 4, while the report cites file numbers ("Hình 3, 4", "Hình 12"). The two documents' cross-references therefore disagree.

**Order.** The setting and harness figures (fig01, fig02) come last, the reverse of Transactions order.

**Pending cells.** Wave-5 cells appear as "--" in tab_F1 and tab_F2, or as missing markers in fig12(c), and no caption marks them as pending.

**Remedy:**
- Include tab_E3 explicitly or drop it.
- Cite exhibits by LaTeX label in both documents.
- Add "pending (wave 5)" to the affected captions.

### W13: The run-count arithmetic in the design section does not hold as written
**Severity**: Minor
**Evidence Anchor**: text: REPORT.md §2 "359 cell × 16 seed = 4.630 run duy nhất sau khử trùng lặp"
**Confidence**: 4 (the product is exact; deduplication or gate runs may account for part of the gap)

359 × 16 = 5,744, not 4,630. Moreover, 4,630 is not a multiple of 16, although every cell is said to have 16 seeds. Deduplication of shared cells may explain part of the gap, but the paper needs one reconciled sentence covering cells, seeds, unique runs and gate or canary runs. I flag this for the methodology seat as well.

### W14: The caption of Fig. fig11 overstates reproducibility and embeds a repository path
**Severity**: Minor
**Evidence Anchor**: text: results_book.tex fig11 caption "checked for cross-machine reproducibility with canary runs repeated on every notebook"
**Confidence**: 5 (compared the caption with report limitation 1 and the W0 note in Amendment 4)

Report limitation 1 and the W0 note in Amendment 4 say that every run and every passing canary was on Intel Xeon, and that the only AMD notebook diverged. "Cross-machine" will be read as covering different vendors.

**Remedy:**
- Rephrase as "bit-identical across Intel Xeon notebooks; reproducibility across CPU vendors not established".
- Move the results/j path to a data-availability statement.

### W15: The English material does not define the normalised AUC, and the link-direction convention will confuse FL readers
**Severity**: Minor
**Evidence Anchor**: absence: results_book.tex and journal/tables captions — expected an English definition of how the AUC is normalised (time span, evaluation cadence, scale); checked the abstract, every figure caption in results_book.tex, and all 19 table captions
**Confidence**: 5 (read every English caption and the book's abstract)

The normalisation of the AUC to [0, 100] is stated only in the Vietnamese report §2. The package also uses the satellite convention:
- downlink = satellite to ground, which carries the client update;
- uplink = ground to satellite, which carries the global model.

This is the reverse of FL usage, where uplink means client to server. Only tab_A2's caption states it.

**Remedy:**
- Write a system-model section with the capacity formula, the direction convention, the metric definitions and the WA selection rule as an algorithm.
- Until then, put a one-paragraph glossary at the front of the results book.

### W16: The title presents a method paper that the package's own confirmatory results do not support
**Severity**: Major
**Evidence Anchor**: table: journal/tables/tab_confirmatory.tex (row R1a: Δ +0.65, p_Holm 0.433, Confirmed no)
**Confidence**: 4 (editorial judgement on framing; numbers from tab_confirmatory and tab_A1)

The results book title ("Window-Aware Compression for Federated Learning over LEO Constellations") and the project's working title present window-aware scheduling as the contribution. The evidence does not support this:
- The preregistered primary test R1a is not confirmed, and the AUC difference is significant in the wrong direction (−18.1).
- At the base configuration, Fixed 4-bit matches WA-Pareto on accuracy and beats it by 10.2 AUC points.
- Every scheduling experiment uses the QI-KAN head, which H7 shows is beaten by an uncompressed linear head that already fits the window.

A handling editor who reads a "we propose" framing next to these results would desk-reject. Report §6 already sketches the right reframing (S4), but the title, the abstract and the exhibit order do not yet follow it.

**Remedy:**
- Retitle and restructure around the regime map and the model-fits-window rule (see "Strongest framing").
- Present WA as one policy among the baselines.
- Give q4 main-text status, labelled exploratory.

### W17: The positive evidence for WA is provisional until wave 5 reports the corrected design
**Severity**: Major
**Evidence Anchor**: text: preregistration Amendment 5 "Arm dùng mức top-k trên uplink (window_aware và permuted, các thang prereg/ext) bị ảnh hưởng một phần"
**Confidence**: 3 (judgement of readiness; the size of the EF effect on WA minus permuted is for the methodology seat)

Amendment 5 says that WA and permuted arms using top-k levels on the uplink are partly affected by the EF error. Every positive result for window awareness compares such arms on the flawed design:
- the two confirmed results, R1b and R2;
- the strongest exploratory regime (one station).

The only corrected number available is WA (prereg.) under client-only EF. It reaches 80.6 ± 7.0 (tab_F1), five points below the confirmatory 85.7. Until wave 5 reports WA minus permuted under client-side EF, the significance statement and the abstract cannot be written. This is a judgement about significance and readiness for submission. Whether the verdicts stand is for the methodology seat.

**Remedy:** do not draft the WA claims in the abstract or contributions until tab_F1 and tab_F2 are complete, and prepare text for both outcomes.

### Questions for the authors

1. Which Transactions venue is targeted, and does its scope require a richer link model (fading, loss, station contention) than the current capacity formula?
2. Which results will lead the main text: the confirmatory verdicts on the preregistered design, or the wave-5 results on the corrected design? How will the other be presented?
3. Why keep QI-KAN as the base head for the scheduling experiments, when MLP 19.4k is the best compressed head and also needs compression at 2.4 kbps?
4. Will the paper keep FedBuff K = 4 as the base, given that C2 shows it is the worst of {2, 4, 8} for both WA and q8?
5. Will Fixed 4-bit appear in the main comparison figures as an exploratory baseline, given that it drives the regime-map conclusion?

---

## Attachment: Reviewer Claim Check (advisory, #1002)

The judge answered 33 of 33 findings from 2 reviewers: it marked 3 as contradicted, and 7 cannot be checked from the manuscript alone.

The judge marked these findings as contradicted by the manuscript. The script checked only the words of each quote: that they occur in the manuscript, or, for words the finding quotes, that they do not. The judge gave the locations, and the script did not check them. Read each quote to decide:
- Journal-Fit Reviewer · W1: Co-primary AUC and stability metrics are missing from most exhibits, so several headline claims cannot be traced
  > “H5 &amp; WA Pareto $&gt;$ WA prereg., AUC &amp; 5--15 &amp; +9.24 &amp; 0.003 &amp; yes” (journal/tables/tab\_confirmatory.tex, H5 row (caption: 'AUC points for H5'))
- Reviewer 1 · W1: The confirmatory verdicts rest on the defective implementation, and the correction is exploratory by design
  > “H7 &amp; uplink 1: best linear (none) $&gt;$ best QI-KAN (q8) &amp; 8--15 &amp; +5.08 &amp; 0.031 &amp; yes” (journal/tables/tab\_confirmatory.tex, H7 uplink-1 row)
- Journal-Fit Reviewer · W16: The title presents a method paper that the package's own confirmatory results do not support
  > “MLP 19,4k cần nén. Không nén: 9,8 % ở 1,2 kbps, 69–72 % ở 1,8–4,8 kbps, 92,7 % ở 9,6 kbps. Với WA-Pareto: 93,0–94,1 ở mọi rate.” (REPORT §5.2, B3 (also tab\_B2, tab\_D, tab\_E5c))

The author decides what to do with each row. This check does not change the decision, the consensus counts, or the Revision Roadmap. The judge is the session model; as this judge, the #1002 contrast test passed Claude Opus 5.5 and Claude Fable 5.1 (gpt-6-astra and Gemini 4 Argon passed it in part one, through other transports); other models are untested.

## Attachment: Suggested-Reference Check (advisory, #1001)

Did not run: neither Reviewer 2 nor Reviewer 3 is a seat of the methodology-focus panel.

## Attachment: Acronym Check (advisory, #849)

### Acronym check (advisory; no reply needed)
Coverage: body (partial)
Not in this input: English abstract, Chinese abstract.
Not checked:
- Body, line 299: IID (the initials before its parentheses do not spell it)

| Scope | Line | Rule | Acronym | Uses |
|---|---|---|---|---|
| Body | 3 | Not defined | LaTeX | 3 |
| Body | 3 | Not defined | PNG | 2 |
| Body | 10 | Not defined | LEO | 1 |
| Body | 32 | Not defined | AVX2 | 3 |
| Body | 32 | Not defined | CNR | 1 |
| Body | 32 | Not defined | MKL | 2 |
| Body | 36 | Not defined | EF | 17 |
| Body | 38 | Not defined | AUC | 26 |
| Body | 38 | Not defined | KAN | 23 |
| Body | 38 | Not defined | QI | 22 |
| Body | 40 | Not defined | WA | 38 |
| Body | 49 | Not defined | MLP | 8 |
| Body | 79 | Not defined | SGP4 | 3 |
| Body | 79 | Not defined | TLE | 2 |
| Body | 83 | Not defined | CPU | 6 |
| Body | 83 | Not defined | GPU | 1 |
| Body | 83 | Not defined | vCPU | 1 |
| Body | 85 | Not defined | ISA | 2 |
| Body | 85 | Not defined | oneDNN | 2 |
| Body | 87 | Not defined | AMD | 5 |
| Body | 155 | Not defined | KB | 2 |
| Body | 155 | Not defined | KiB | 2 |
| Body | 162 | Not defined | UP | 2 |
| Body | 294 | Not defined | FL | 2 |
| Body | 359 | Not defined | ARS | 1 |
| Body | 370 | Not defined | SOTA | 1 |
| Body | 440 | Not defined | ATen | 1 |
| Body | 440 | Not defined | AVX | 1 |
| Body | 444 | Not defined | NG | 1 |
| Body | 468 | Not defined | EPYC | 1 |
| Body | 472 | Not defined | CH | 1 |
| Body | 472 | Not defined | NH | 2 |
| Body | 476 | Not defined | TH | 1 |
| Body | 476 | Not defined | TR | 1 |

---

# Appendix: Phase 1 pre-commitments (written before either seat saw the package)

## Methodology Reviewer

## Contract Paraphrase

D1 (methodology_rigor) is the mandatory dimension this seat owns, and I read it as one question: would a transactions-tier referee in ML experimental methodology accept the study's design, data handling, statistical reporting and reproducibility support as enough to carry its claims? For a preregistered, seed-replicated simulation study in communication-efficient federated learning, that means several things. The confirmatory hypotheses, endpoints, test family and multiplicity correction must be fixed before outcomes are seen, and every later amendment must be logged with its timing and rationale. The paired nonparametric tests must use the correct pairing unit, and effect sizes and resampling intervals must be reported next to p-values. Baselines must be tuned and budgeted on equal terms. The simulated network and data partitioning must be described well enough to regenerate. Implementation defects found during the study must be disclosed together with their effect on reported numbers. Finally, any determinism or exact-reproducibility claim must be limited to the hardware and software stack where it was actually checked. Because a fatal D1 block maps to reject while any other D1 block or warn maps to major revision, my thresholds must clearly separate defects that a revision can repair from defects that invalidate the evidence.

D2 (writing_and_structure) is a normal-priority dimension owned by the EIC seat and is not eligible for the methodology role, so I commit no score or triggers for it. From a methodology standpoint, presentation matters to me only where it affects whether a reader can find the analysis plan, the amendment record and the mapping from each claim to its test and evidence. Any such retrievability problem that bears on rigor will be assessed under D1, not D2.

## Scoring Plan

### D1: methodology_rigor
dimension_id: D1
what_to_look_for: (a) a dated, frozen analysis plan naming primary hypotheses, endpoints, the paired test and its pairing unit, the multiplicity family with its alpha, and the per-cell replicate count, plus an amendment log stating for each change whether it preceded or followed inspection of outcomes; (b) every reported claim labelled confirmatory or exploratory, with sensitivity and ablation results kept outside the corrected family unless declared in advance and never worded as confirmations; (c) seed discipline, meaning seeds fixed in advance, no seeds added, dropped or replaced after results, and any held-out or replication seeds unused during design or tuning; (d) for each confirmatory contrast, an effect size such as the median paired difference or matched-pairs rank-biserial, a resampling interval with its unit, method and resample count stated, n reported beside p, the handling of zero differences and ties stated, and the minimum attainable p for the stated n and test acknowledged as a limit on what the correction can declare; (e) baseline fairness, meaning an identical model, data partition, local-training budget and tuning effort across methods, comparisons at matched communication cost or matched contact opportunity, and compression and error-feedback baselines implemented as originally defined; (f) a simulation and data-handling specification covering constellation geometry, visibility or contact windows, link model, non-IID partitioning and train/test separation; (g) disclosure of implementation errors found mid-study, with affected runs, rerun scope and before/after values; (h) reproducibility artefacts, namely a code revision and per-source hashes traceable to each reported number, a run manifest, accounting for grid completeness and failed or missing jobs, and determinism claims limited to the verified hardware and library stack.
what_triggers_block: Repairable defects that need reanalysis, reruns or added disclosure before acceptance. These are: a blurred confirmatory/exploratory boundary, or tests moved into or out of the corrected family without a dated amendment; an amendment made after outcome inspection but not flagged as such; a headline contrast reported without an effect size or resampling interval, or with resampling at the wrong unit (for example rounds or clients instead of seeds); baselines given unequal tuning effort, or compared at unequal communication cost or contact opportunity, in ways a rerun could fix; missing or failed cells in the job grid not accounted for; a disclosed implementation error whose affected results were neither rerun nor quantified; or determinism or bit-exactness claimed in general when it was verified on only one hardware or library configuration.
what_triggers_warn: Reporting or justification gaps that weaken but do not undermine the evidence. These are: a missing justification for the replicate count, such as a power argument or a note on minimum attainable p under the chosen correction; an unstated zero-difference or tie convention, interval method or resample count; no discussion of what the signed-rank statistic estimates when paired differences are asymmetric; a family boundary that is stated but thinly motivated; a tuning protocol not described although final hyperparameter values are listed; untested simulation assumptions such as channel model, contact-window model or partition skew where sensitivity is plausible; cross-hardware numerical drift acknowledged but its size not reported; or reproducibility artefacts described but not yet accessible to referees.
what_triggers_fatal: Evidence-invalidating defects that no revision-cycle reanalysis or disclosure can cure. These are: undisclosed outcome switching, selective seed or cell reporting, or hypotheses presented as preregistered that the dated plan does not contain; a primary claim still asserted after a corrected implementation removes or reverses the supporting effect; a structurally invalid comparison, in which the proposed method gets information, communication or contact budget that baselines are denied, such that the primary claim cannot be evaluated; leakage between federated training data and evaluation data that compromises every accuracy endpoint; or reported statistics that cannot arise from the stated test, n and method (for example, exact-test p-values below the attainable minimum, or adjusted p-values smaller than their unadjusted counterparts), indicating a pipeline failure or fabrication.
criteria_binding_unavailable

[CONTRACT-ACKNOWLEDGED]

## Journal-Fit Reviewer

## Contract Paraphrase

D1 (methodology_rigor) is mandatory and belongs to the methodology seat, not to mine. From an editorial-oversight standpoint it asks whether the experimental design, the treatment of data, seeds and runs, the way statistical results and their uncertainty are reported, and the material that would let an outside group rerun the experiments would survive a methodology referee at the target tier. It carries most of the weight in the panel outcome: a fatal problem here alone leads to rejection, and a block or a warn here alone forces a major revision. I will neither plan nor score D1. I note it so that my D2 findings do not duplicate or water down methodology findings, and so that any rigor concern I notice while reading for presentation goes to the methodology seat instead of being scored as a writing defect.

D2 (writing_and_structure) is normal priority and belongs to my seat. It asks whether the submission is organised so a reader can follow each argument from claim to evidence, whether the exposition is clear and internally consistent, and whether it follows the conventions the panel's target tier (an IEEE Transactions venue in non-terrestrial networking and federated learning) expects of a paper whose contribution is a method and its empirical evaluation. The configuration describes the submission as a results package that an advisor will turn into a journal article, so I also read "structure" as convertibility: can every claim, figure, table, caption and amendment be moved into a journal manuscript without the advisor having to work out its meaning, provenance or scope again? Under the contract, a warn or a block on D2 moves the outcome to at least minor revision, and D2 alone cannot push it further. That is why I must keep presentation problems separate from problems of substance.

## Scoring Plan

### D2: writing_and_structure
dimension_id: D2
what_to_look_for: A traceable claim-to-evidence chain in which every stated finding points to a named table or figure, and that artifact reports the same comparison, metric, configuration, number of seeds or runs, and uncertainty measure the text cites it for; self-contained captions that state the setting, metric and its direction, baseline, n, interval or test type, and what highlighted cells or markers mean, using the same symbols as the body text; consistent notation, method names, baseline names and abbreviations across the report, the results book, the generated tables and the amendments; a visible separation between preregistered confirmatory analyses and exploratory or post-amendment analyses, with each amendment dated, justified and linked to the results it changes; figures readable at IEEE single-column width (legible fonts, line styles that remain distinguishable in grayscale, colour-blind-safe palettes); IEEE-style tables whose significant figures match the reported uncertainty; and an order that maps onto the usual Transactions structure (system model, problem formulation, method, experimental setup, results, discussion, limitations), so that conversion does not require restructuring.
what_triggers_block: A headline claim cannot be traced to any table or figure, or the table or figure it cites reports a different value, metric, configuration or seed count than the text states; confirmatory and post-amendment or exploratory results are presented together with no way for a reader to tell which conclusions were pre-specified; tables or figures produced from different run versions or result snapshots are mixed without labelling which version each one reflects; or the core method, its variants, metrics or baselines are named or defined so inconsistently that a reader cannot determine which configuration a reported result belongs to.
what_triggers_warn: The claim-to-evidence chain holds, but the package needs editorial work before it can become a Transactions submission. Examples: captions that are not self-contained (missing n, interval type, metric direction or the meaning of highlighting); leftover draft-caption placeholders or TODO markers; notation or abbreviation drift between documents; figures with fonts or line weights unreadable at single-column width, or that rely on colour alone; numeric precision beyond what the reported uncertainty supports; redundant, unreferenced or out-of-order tables and figures; amendments described without a date or a pointer to the affected results; limitations or null and negative findings that are buried or missing; or prose in a register or language the target venue would not accept without a full rewrite.

criteria_binding_unavailable

[CONTRACT-ACKNOWLEDGED]
