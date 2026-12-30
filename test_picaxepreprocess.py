import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().with_name("picaxepreprocess.py")


class PicaxeDirectiveTests(unittest.TestCase):
    def preprocess(self, source):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "main.bas").write_text(source)
            result = subprocess.run([sys.executable, str(SCRIPT)], cwd=root,
                                    capture_output=True, text=True, check=True)
            # Preprocessor errors can also exit with status zero.
            self.assertIn("Done.", result.stdout)
            lines = (root / "compiled.bas").read_text().splitlines()
            return [line.strip() for line in lines if line.strip().startswith("high ")]

    def test_picaxe_defines_chip_label(self):
        output = self.preprocess("""#picaxe 08m2
#ifdef _08m2
    high 1
#else
    high 2
#endif
""")
        self.assertEqual(output, ["high 1"])

    def test_chip_label_ignores_case_and_trailing_comment(self):
        output = self.preprocess("""#PICAXE 14M2 ; board type
#ifndef _14m2
    high 1
#elseifdef _14M2
    high 2
#endif
""")
        self.assertEqual(output, ["high 2"])

    def test_label_uses_the_chip_not_its_shared_compiler(self):
        output = self.preprocess("""#picaxe 40X2 ' shares the 28X2 compiler
#ifdef _28x2
    high 1
#elseifndef _40x2
    high 2
#else
    high 3
#endif
""")
        self.assertEqual(output, ["high 3"])

    def test_skipped_directive_does_not_define_a_label(self):
        output = self.preprocess("""#ifdef UNDEFINED
    #picaxe 08m2
#endif
#ifndef _08m2
    high 1
#endif
""")
        self.assertEqual(output, ["high 1"])

    def test_skipped_undef_does_not_clear_the_chip_label(self):
        output = self.preprocess("""#picaxe 20m2
#ifdef UNDEFINED
    #undef _20m2
#endif
#ifdef _20m2
    high 1
#endif
""")
        self.assertEqual(output, ["high 1"])

    def test_chip_label_can_be_undefined(self):
        output = self.preprocess("""#picaxe 20m2
#ifdef _20m2
    high 1
#endif
#undef _20M2
#ifdef _20m2
    high 2
#endif
""")
        self.assertEqual(output, ["high 1"])

    def test_undefine_clears_chip_label(self):
        output = self.preprocess("""#picaxe 14m2
#undefine _14m2
#ifndef _14m2
    high 1
#endif
""")
        self.assertEqual(output, ["high 1"])
