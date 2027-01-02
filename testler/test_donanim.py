"""Donanım denetimi: çalışmayan parçaya "çalışıyor" denmemeli."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "system_files/usr/share/arristo/python"))
import arristo_donanim as d  # noqa: E402

LSPCI = """Slot:\t0000:07:00.0
Class:\tVGA compatible controller [0300]
Vendor:\tNVIDIA Corporation [10de]
Device:\tGA106 [GeForce RTX 3060 Lite Hash Rate] [2504]
Driver:\t{}

Slot:\t0000:05:00.0
Class:\tEthernet controller [0200]
Vendor:\tRealtek [10ec]
Device:\tRTL8111 [8168]
"""
NV, VK = "NVIDIA GeForce RTX 3060, 580.1\n", "deviceName = NVIDIA GeForce RTX 3060\ndeviceName = llvmpipe (LLVM)"


class Parcalar(unittest.TestCase):
    def kart(self, surucu="nvidia", nv=NV, vk=VK, sb=False):
        return d.ekran_karti(d.pci(LSPCI.format(surucu)), nv, vk, sb)[0]

    def test_ekran_karti(self):
        self.assertEqual((self.kart().durum, self.kart().ozet), (d.TAMAM, "NVIDIA GeForce RTX 3060, sürücü 580.1"))
        self.assertEqual(self.kart("nouveau", None).durum, d.HATA)
        self.assertIn("Secure Boot", self.kart("", None, sb=True).oneri)
        self.assertEqual(self.kart(vk="deviceName = llvmpipe").durum, d.HATA)
        self.assertEqual(d.ekran_karti([], None, None, False)[0].durum, d.HATA)
        amd = {"sinif": "0300", "ad": "Navi 33 [Radeon RX 7600]", "surucu": "amdgpu", "uretici": "1002"}
        self.assertEqual(d.ekran_karti([amd], None, "deviceName = AMD", False)[0].durum, d.TAMAM)

    def test_ag(self):
        eksik = [a for a in d.pci(LSPCI) if a["sinif"] == "0200"]
        self.assertEqual(d.ag("ethernet:connected", "full", []).durum, d.TAMAM)
        self.assertEqual(d.ag("wifi:connected", "portal", []).durum, d.UYARI)
        self.assertEqual(d.ag("", "", eksik).durum, d.HATA)

    def test_disk(self):
        iyi, kotu, bos = d.diskler([{"ad": "A", "kotu": False, "saat": 17520}, {"ad": "B", "kotu": True}, {"ad": "C", "kotu": None}])
        self.assertEqual((iyi.durum, kotu.durum, bos.durum), (d.TAMAM, d.HATA, d.BILGI))
        self.assertIn("2,0 yıl", iyi.ozet)
        self.assertEqual(d.bos_yer(5e9, 1e12).durum, d.UYARI)
        self.assertEqual(d.bos_yer(200e9, 1e12).durum, d.TAMAM)

    def test_ekran_hizi(self):
        boy = {"width": 1920, "height": 1080}
        def cikti(simdi):
            return json.dumps({"outputs": [{"name": "DP-1", "connected": True, "enabled": True, "currentModeId": simdi, "modes": [
                {"id": "1", "size": boy, "refreshRate": 60.0}, {"id": "2", "size": boy, "refreshRate": 143.98},
                {"id": "3", "size": {"width": 1280, "height": 720}, "refreshRate": 240.0}]}]})
        s = d.ekranlar(cikti("1"))[0]
        self.assertEqual((s.durum, s.komut), (d.UYARI, ("kscreen-doctor", "output.DP-1.mode.2")))
        self.assertEqual(d.ekranlar(cikti("2"))[0].durum, d.TAMAM)
        self.assertEqual(d.ekranlar(None) + d.ekranlar("bozuk"), [])

    def test_bellek_ses_kol(self):
        self.assertEqual(d.bellek("MemTotal:       16301940 kB").ozet, "16 GB")
        self.assertEqual(d.bellek("MemTotal:       3900000 kB").durum, d.UYARI)
        self.assertEqual(d.ses("auto_null\n", []).durum, d.UYARI)
        self.assertEqual(d.ses("alsa_output.x\n", []).durum, d.TAMAM)
        kol = 'I: Bus=0003\nN: Name="Xbox Wireless Controller"\nH: Handlers=event5 js0 \n\nN: Name="Klavye"\nH: Handlers=kbd event1'
        self.assertEqual(d.oyun_kolu(kol).ozet, "Xbox Wireless Controller")
        self.assertEqual(d.oyun_kolu("").durum, d.BILGI)

    def test_ozet(self):
        s = lambda x: d.Sonuc("", "", x, "")  # noqa: E731
        self.assertEqual(d.ozet([s(d.TAMAM), s(d.BILGI)]), "Her şey yolunda görünüyor")
        self.assertIn("öneri", d.ozet([s(d.UYARI)]))
        self.assertIn("2 parçada", d.ozet([s(d.HATA), s(d.HATA)]))


if __name__ == "__main__":
    unittest.main()
