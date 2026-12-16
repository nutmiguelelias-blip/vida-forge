"""Controles independientes de agrupación, gasto y compatibilidad."""

import unittest
from itertools import product
from scripts.channel import comprobar as c


class Canal(unittest.TestCase):
    def test_futuro_no_unico(self):
        self.assertEqual(c.compatibles((0, 1, 0, 0), 1), (0,))
        self.assertEqual(c.compatibles((0, 1, 0, 0), 2), (0, 1))
        self.assertEqual(c.compatibles((0,), 1), ())
        self.assertEqual(c.compatibles((0, 1, 2, 0), 2), ())
        for h, d in [((), 1), ((3,), 2), ((1, 2), 0)]:
            with self.assertRaises(ValueError):
                c.compatibles(h, d)

    def test_contra_fuerza_bruta(self):
        n = 0
        for longitud in range(1, 7):
            for historia in product(range(3), repeat=longitud):
                for d in range(1, 5):
                    self.assertEqual(c.compatibles(historia, d), c.enumerar(historia, d))
                    n += 1
        self.assertEqual(n, 4368)

    def test_controles(self):
        rows, d = c.leer()
        r = c.cotejar(rows, d)
        self.assertAlmostEqual(r["futures_minNet30"], 60.047722, places=5)
        self.assertLess(r["futures_minNet30"], r["futures_freeNet30"])
        self.assertLess(r["d-onepct"], 0)
        self.assertGreater(r["p-onepct"], 50)
        self.assertEqual(sum(row["T1"] for row in rows), 345582223)
        self.assertEqual(sum(row["C1"] for row in rows), 320854442)
        for k in ("futures_min30", "futures_minNet30"):
            self.assertEqual(c.repeticiones(k), 30)
        self.assertEqual(c.repeticiones("fec_A20"), 20)
        self.assertEqual(c.repeticiones("depth2"), 1)
        with self.assertRaises(ValueError):
            c.cotejar(rows[:-1], d)
        with self.assertRaises(ValueError):
            c.cotejar([rows[0]] * 16, d)
        a = c.contrastes(rows, "futures_minNet30", "futures_min30")
        self.assertEqual([a["gana"], a["empata"], a["pierde"]], [12, 0, 4])
        self.assertAlmostEqual(a["puntos"], 1.127632, places=5)
        self.assertAlmostEqual(a["relativo"], 2.744971, delta=0.001)

    def test_coste(self):
        self.assertEqual(30 * 128 * 128 // 8, 61440)
        self.assertEqual(16 + 15328 + 1024 + 16, 16384)
        self.assertEqual(15360 + 1024, 16384)
        self.assertEqual(32 + 6808 + 8192 + 1352, 16384)


if __name__ == "__main__":
    unittest.main()
