import unittest
from pathlib import Path


class PruebasE4(unittest.TestCase):
    def setUp(self):
        self.base_dir = Path(__file__).resolve().parent.parent
        self.e4_dir = self.base_dir / "docs" / "E4"

    def test_entregables_e4_completos(self):
        """Verifica que todos los documentos exigidos en E4 existan y no estén vacíos."""
        requeridos = [
            self.e4_dir / "ENTREGA.md",
            self.e4_dir / "reporte-inteligencia.md",
            self.e4_dir / "reporte-tecnico-final.md",
            self.e4_dir / "modelo-negocio.md",
            self.e4_dir / "pitch-demo-day.md",
            self.e4_dir / "guion-video-2min.md",
            self.base_dir / "docs" / "relatoria-final.md",
        ]
        for ruta in requeridos:
            self.assertTrue(ruta.exists(), f"Falta entregable E4: {ruta}")
            self.assertGreater(ruta.stat().st_size, 300, f"Entregable vacío o incompleto: {ruta}")

    def test_sello_tdl_visible_en_tablero(self):
        """Verifica que el tablero público muestre visiblemente el Sello TDL."""
        tablero = (self.base_dir / "docs" / "index.html").read_text(encoding="utf-8")
        self.assertIn("Sello TDL", tablero)


if __name__ == "__main__":
    unittest.main()
