import os, struct, unittest
A = os.path.join(os.path.dirname(__file__), "..", "assets", "wagons")


class HuongXeTest(unittest.TestCase):
    def test_huong_dem_theo_chieu_kim_dong_ho(self):
        # Ares: khung 8 = quay sang PHAI, khung 24 = sang TRAI. Xe nha co ngua keo phia truoc -> khung lech ve phia truoc.
        for ten in ("enmcv", "frmcv"):
            b = open(os.path.join(A, ten + ".shp"), "rb").read()
            W = struct.unpack_from("<H", b, 2)[0]
            def tam(k):
                x, _, w, _ = struct.unpack_from("<4H", b, 8 + 24 * k)
                return x + w / 2 - W / 2
            self.assertGreater(tam(8), 0, ten)
            self.assertLess(tam(24), 0, ten)
