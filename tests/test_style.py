"""The style checker catches the AI habits listed in references/style.md and style-th.md."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "evals"))
import check_style  # noqa: E402


class Style(unittest.TestCase):
    def problems(self, text):
        return check_style.check(text)

    def test_english_ai_words(self):
        p = self.problems("- This genuinely matters because the stakes are intricate.\n")
        self.assertTrue(any("genuinely" in x for x in p))
        self.assertTrue(any("matters because" in x for x in p))

    def test_thai_translationese(self):
        p = self.problems("- ทำการตั้ง stop loss เพื่อสะท้อนให้เห็นถึงวินัย\n")
        self.assertTrue(any("ทำการ" in x for x in p))
        self.assertTrue(any("สะท้อนให้เห็นถึง" in x for x in p))

    def test_thai_spacing(self):
        self.assertTrue(any("no space" in x for x in self.problems("- เสีย5,000 บาท\n")))
        self.assertTrue(any("no space" in x for x in self.problems("- ใช้leverage 10 เท่า\n")))
        self.assertEqual(self.problems("- ใช้ leverage 10 เท่า เสีย 5,000 บาท\n"), [])

    def test_thai_particle(self):
        self.assertTrue(any("นะค่ะ" in x for x in self.problems("- ลองดูนะค่ะ\n")))

    def test_clean_thai_answer_passes(self):
        text = ("**DANGER:** ใช้ leverage 100 เท่า ราคาสวนทางแค่ 1% เงิน 5,000 บาทก็หมด\n\n"
                "**ทำไม**\n- 100 เท่า คือถือทองมูลค่า 500,000 บาท ด้วยเงินตัวเองแค่ 5,000 บาท\n")
        self.assertEqual(self.problems(text), [])


if __name__ == "__main__":
    unittest.main()
