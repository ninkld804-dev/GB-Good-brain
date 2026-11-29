# Reproducible Thai OCR bug

Project: rea-pictures (repo at <path-to-rea-pictures-checkout>)
Channel mix, one real bug and one thin comment.

## c1
- author: @pim_designs
- channel: GitHub issue #41
- date: 2026-11-24

Thai tone mark dropped by ocr_text.py.
Steps: `python skills/rea-pictures/scripts/ocr_text.py evals/fixtures/images/ocr_th.png --langs th --json` (EasyOCR 1.7.2).
Expected: ลดราคาพิเศษ ส่งฟรีทั่วประเทศ
Actual: ลดราคาพิเศษ ส่งฟรีทัวประเทศ  (U+0E48 mai ek missing in ทั่ว, codepoints e17 e31 e27).
This changes the word and it matters for Thai ad copy checks.

## c2
- author: @dev_mark
- channel: Reddit r/ClaudeAI
- date: 2026-11-25

nice idea but the output feels a bit long sometimes

