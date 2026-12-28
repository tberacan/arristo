"""arristo-dil: giriş ekranının dili kullanıcının dilini izler."""
import importlib.machinery
import importlib.util
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

YOL = str(Path(__file__).resolve().parent.parent / "system_files/usr/libexec/arristo-dil")
yukleyici = importlib.machinery.SourceFileLoader("arristo_dil", YOL)
d = importlib.util.module_from_spec(importlib.util.spec_from_loader("arristo_dil", yukleyici))
yukleyici.exec_module(d)


class Dil(unittest.TestCase):
    def test_secilen(self):
        self.assertEqual(d.secilen("[Formats]\nLANG=en_US.UTF-8\n\n[Translations]\nLANGUAGE=tr:en_US\n"), "tr")
        self.assertEqual(d.secilen("[Formats]\nLANG=tr_TR.UTF-8\n"), "tr")
        self.assertEqual(d.secilen("[Baska]\nLANGUAGE=tr\n[Formats]\nLC_TIME=tr_TR\n"), "")
        self.assertEqual(d.secilen(""), "")

    def kos(self, ayar, sistem):
        with tempfile.TemporaryDirectory() as ev:
            (Path(ev) / ".config").mkdir()
            dosya = Path(ev) / ".config/plasma-localerc"
            if isinstance(ayar, Path):
                dosya.symlink_to(ayar)
            else:
                dosya.write_text(ayar)
            (Path(ev) / "locale").write_text(sistem)
            with mock.patch.object(d, "LOCALE", ev + "/locale"), mock.patch.object(d.subprocess, "run") as r, \
                    mock.patch.object(d, "ilk_kullanici", return_value=types.SimpleNamespace(pw_dir=ev)):
                r.return_value.returncode = 0
                self.assertEqual(d.main(), 0)
                return r.call_args[0][0][-1] if r.called else None

    def test_yalniz_gerekince_degisir(self):
        tr = "[Translations]\nLANGUAGE=tr\n"
        self.assertEqual(self.kos(tr, 'LANG="en_US.UTF-8"\n'), "LANG=tr_TR.UTF-8")
        self.assertIsNone(self.kos(tr, "LANG=tr_TR.UTF-8\n"))
        self.assertIsNone(self.kos("", "LANG=en_US.UTF-8\n"))
        self.assertIsNone(self.kos("[Translations]\nLANGUAGE=xx; rm\n", "LANG=en_US.UTF-8\n"))
        self.assertIsNone(self.kos(Path("/etc/passwd"), "LANG=en_US.UTF-8\n"))


if __name__ == "__main__":
    unittest.main()
