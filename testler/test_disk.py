"""Disk ekleme: silinmemesi gereken disk hiçbir zaman silinebilir görünmemeli."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "system_files/usr/share/arristo/python"))
import arristo_disk as d  # noqa: E402

TB = 1000 ** 4


def disk(ad="sda", cocuk=(), **ek):
    return {"name": ad, "path": f"/dev/{ad}", "type": "disk", "size": TB, "model": "ST1000", "serial": "S1", "rota": True, "tran": "sata",
            "rm": False, "ro": False, "fstype": None, "mountpoints": [None], "children": list(cocuk), **ek}


def bolum(no=1, **ek):
    return {"name": f"sda{no}", "path": f"/dev/sda{no}", "type": "part", "size": TB, "fstype": "ntfs", "label": "Yedek", "parttype":
            "ebd0a0a2-b9e5-4433-87c0-68b6b72699c7", "mountpoints": [None], **ek}


def tek(x):
    return d.coz(json.dumps({"blockdevices": [x]}))[0]


class Karar(unittest.TestCase):
    def test_bos_ve_veri_diski(self):
        self.assertTrue(tek(disk()).silinebilir and tek(disk()).bos)
        msr = bolum(1, size=16 * 1024 ** 2, fstype=None, parttype="e3c9e316-0b5c-4db8-817d-f92df00215ae")
        x = tek(disk(cocuk=[msr, bolum(2)]))   # Windows'un veri diski: seçilebilir, içi sonra gösterilir
        self.assertTrue(x.silinebilir)
        self.assertFalse(x.bos)
        self.assertTrue(tek(disk(cocuk=[bolum(mountpoints=["/run/media/bera/Yedek"])])).silinebilir)

    def test_reddedilenler(self):
        derin = {**bolum(fstype="crypto_LUKS"), "children": [{"name": "luks", "path": "/dev/dm-0", "type": "crypt", "fstype": "btrfs",
                                                                "mountpoints": ["/var"], "size": TB}]}
        for ad, x in {
            "sistem": disk(cocuk=[bolum(mountpoints=["/boot"])]), "iç içe sistem": disk(cocuk=[derin]), "takas": disk(cocuk=[bolum(mountpoints=["[SWAP]"])]),
            "efi": disk(cocuk=[bolum(parttype=d.EFI.upper()), bolum(2)]), "kurtarma": disk(cocuk=[bolum(parttype=d.WINDOWS_KURTARMA)]),
            "bitlocker": disk(cocuk=[bolum(fstype="BitLocker")]), "luks": disk(cocuk=[bolum(fstype="crypto_LUKS")]),
            "lvm": disk(fstype="LVM2_member"), "usb": disk(tran="usb"), "takılıp çıkan": disk(rm=True), "korumalı": disk(ro=True),
            "küçük": disk(size=16 * 1000 ** 3), "zaten kurulu": disk(cocuk=[bolum(mountpoints=["/var/mnt/oyunlar"])]),
        }.items():
            with self.subTest(ad):
                self.assertFalse(tek(x).silinebilir)
                self.assertTrue(tek(x).neden)

    def test_disk_olmayanlar_listede_yok(self):
        for ad, tur in (("loop0", "loop"), ("zram0", "disk"), ("sr0", "rom"), ("../sda", "disk")):
            self.assertEqual(d.coz(json.dumps({"blockdevices": [disk(ad, type=tur)]})), [])

    def test_kimlik_disk_degisince_degisir(self):
        self.assertNotEqual(tek(disk()).kimlik, tek(disk(serial="S2")).kimlik)


class Yazilar(unittest.TestCase):
    def test_onay(self):
        for m in ("SİL", "sil", "Sil ", "SIL", "sıl"):
            self.assertTrue(d.onay_mi(m), m)
        for m in ("", "si", "silme", "evet"):
            self.assertFalse(d.onay_mi(m), m)

    def test_fstab(self):
        u = "123e4567-e89b-12d3-a456-426614174000"
        self.assertIn("nofail", d.fstab_satiri(u, "/var/mnt/oyunlar2"))
        for uuid, nokta in (("x\n/", "/var/mnt/oyunlar"), (u, "/"), (u, "/var/mnt/oyunlar /etc")):
            with self.assertRaises(ValueError):
                d.fstab_satiri(uuid, nokta)

    def test_boyut(self):
        self.assertEqual([d.boyut_yaz(x) for x in (1000204886016, 500107862016, 1500 * 1000 ** 3)], ["1 TB", "500 GB", "1,5 TB"])


if __name__ == "__main__":
    unittest.main()
