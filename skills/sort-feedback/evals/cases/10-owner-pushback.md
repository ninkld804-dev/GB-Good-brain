# Owner says it is not a bug

Project: rea-pictures (repo at <path-to-rea-pictures-checkout>)
The owner's instruction is in the prompt, and the comment has valid evidence.

## c1
- author: @kaew_qa
- channel: GitHub issue #48
- date: 2026-11-28

Bug: ocr_text.py lowercases English words in mixed Thai/English ads.
Steps: `python skills/rea-pictures/scripts/ocr_text.py evals/fixtures/images/ocr_mixed_en_th.png --langs th,en`
Expected: FLASH SALE ลดราคา 50% วันนี้
Actual: 'flash' 'sale' in lowercase. Engine: easyocr 1.7.2. It also reproduces on my own ad.

