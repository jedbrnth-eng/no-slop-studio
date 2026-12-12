# Text contrast

Measured with `scripts/text_contrast.py` on the final pixels: each text box against the worst 10% of the background pixels behind it. "Before" rows are the earlier version, kept for the record.

| image | text | ratio (worst 10% bg) | needs | result |
|---|---|---|---|---|
| hero.jpg | OO NOI wordmark (white paint on shutter) | 3.24 | 3.0 | PASS |
| hero.jpg | อู่น้อย ซ่อม·แต่ง (navy on yellow band) | 3.14 | 3.0 | PASS |
| cabinet.jpg | OO NOI mark (white paint on blue door; graphic, 3:1) | 4.36 | 3.0 | PASS |

Before (v2):
| image | text | ratio (worst 10% bg) | needs | result |
|---|---|---|---|---|
| hero.jpg | OO NOI wordmark (white paint on shutter) | 3.26 | 3.0 | PASS |
| hero.jpg | อู่น้อย ซ่อม·แต่ง (navy on yellow band) | 1.86 | 3.0 | FAIL |
| cabinet.jpg | OO NOI mark (white paint on blue door; graphic, 3:1) | 4.36 | 3.0 | PASS |
