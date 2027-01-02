"""Kurulum USB'si: hangi disk seçilebilir, hangi sürüm kurulur?"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kurulum-usb/kok/usr/share/arristo-kur"))
import arristo_kur as k  # noqa: E402

TB = 1000 ** 4


def d(ad, boyut=TB, cocuk=(), **ek):
    return {"name": ad, "path": f"/dev/{ad}", "type": "disk", "size": boyut, "model": ad.upper(), "serial": f"S{ad}", "children": list(cocuk), **ek}


class Kur(unittest.TestCase):
    def test_diskler(self):
        liste = k.coz(json.dumps({"blockdevices": [
            d("sda", tran="usb", rm=True), d("sdb", tran="usb"), d("nvme0n1", cocuk=[{"fstype": "vfat"}, {"fstype": "ntfs"}]),
            d("nvme1n1", cocuk=[{"fstype": "BitLocker"}]), d("sdc", cocuk=[{"parttype": "E3C9E316-0B5C-4DB8-817D-F92DF00215AE"}]),
            d("sdd"), d("sde", cocuk=[{"fstype": "ext4"}]), d("sdf", 32 * 1000 ** 3), d("sdg", cocuk=[{"fstype": "ext4", "mountpoints": ["/run/x"]}]),
            d("sdh", ro=True), {"name": "sr0", "type": "rom"}, d("zram0")]}))
        self.assertEqual({x.ad: (x.icerik, bool(x.engel)) for x in liste},
                         {"nvme0n1": ("windows", False), "nvme1n1": ("windows", False), "sdc": ("windows", False), "sdd": ("bos", False),
                          "sde": ("dolu", False), "sdf": ("bos", True), "sdh": ("bos", True)})

    def test_surum(self):
        for satir, imaj, uyari in (
                ("0000:01:00.0 VGA compatible controller [0300]: NVIDIA Corporation GA106 [GeForce RTX 3060 Lite Hash Rate] [10de:2504] (rev a1)", "arristo-nvidia", False),
                ("0000:01:00.0 VGA compatible controller [0300]: NVIDIA Corporation TU117 [GeForce GTX 1650] [10de:1f82]", "arristo-nvidia", False),
                ("0000:01:00.0 VGA compatible controller [0300]: NVIDIA Corporation GP106 [GeForce GTX 1060 6GB] [10de:1c03]", "arristo", True),
                ("0000:03:00.0 VGA compatible controller [0300]: AMD/ATI Navi 32 [Radeon RX 7800 XT] [1002:747e]", "arristo", False),
                ("0000:00:02.0 VGA compatible controller [0300]: Intel Corporation UHD [8086:9a60]\n0000:01:00.0 3D controller [0302]: NVIDIA Corporation AD107M [GeForce RTX 4060] [10de:28e0]",
                 "arristo-nvidia", False), ("", "arristo", False)):
            s = k.surum_sec(satir)
            self.assertEqual((s[0], bool(s[2])), (imaj, uyari), satir)
        self.assertIn("RTX 4060", k.surum_sec("0000:01:00.0 3D controller [0302]: NVIDIA Corporation AD107M [GeForce RTX 4060] [10de:28e0]")[1])

    def test_ad_sifre(self):
        self.assertEqual([k.kullanici_adi(x) for x in ("Ayşe Öz", "IŞIL", "İbrahim", " 42 ", "Çağrı")], ["ayse", "isil", "ibrahim", "", "cagri"])
        self.assertTrue(k.sifre_hatasi("123", "123"))
        self.assertTrue(k.sifre_hatasi("1234", "1235"))
        self.assertEqual(k.sifre_hatasi("1234", "1234"), "")
        self.assertTrue(k.onay_mi(" SİL "))
        self.assertFalse(k.onay_mi("evet"))

    def test_degisen_diske_dokunmaz(self):
        disk = k.Disk("sda", "/dev/sda", TB, "A", "1", False, "bos")
        asil, k.diskler = k.diskler, lambda: [k.Disk("sda", "/dev/sda", TB, "B", "2", False, "windows")]
        cagri, asil_popen = [], k.subprocess.Popen
        k.subprocess.Popen = lambda *a, **b: cagri.append(a)
        try:
            with self.assertRaises(k.Hata):
                k.kur(disk, "arristo", "x", "1234", lambda *a: None)
        finally:
            k.diskler, k.subprocess.Popen = asil, asil_popen
        self.assertEqual(cagri, [])

    def test_gelen_bayt(self):
        with tempfile.TemporaryDirectory() as g:
            for ad, n in (("lo", 5), ("eth0", 7), ("wlan0", 3)):
                y = Path(g) / ad / "statistics"
                y.mkdir(parents=True)
                (y / "rx_bytes").write_text(f"{n}\n")
            self.assertEqual(k.gelen_bayt(g), 10)


if __name__ == "__main__":
    unittest.main()
