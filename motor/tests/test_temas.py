from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "automation"))
import avaliar_categorias as a


class TemasTests(unittest.TestCase):
    def test_negocios_fica_de_fora(self):
        for titulo, cat in (("Margem ou markup?", "CONTEUDO"), ("Precificação com IA", "PROMPT"), ("Antes do desconto, faça a conta", "SITES"),
                            ("Como organizar a equipe", "NEGOCIOS")):
            self.assertEqual(a.decide(titulo, cat)["acao"], "FORA_DO_FOCO", titulo)

    def test_tecnologia_passa(self):
        for titulo, cat in (("Agente do Claude que revisa código", "AUTOMACAO"), ("Tipografia que foge do padrão da IA", "SITES"),
                            ("Legenda automática no Edits", "EDICAO"), ("Prompt pra campanha de anúncio", "PROMPT")):
            self.assertNotEqual(a.decide(titulo, cat)["acao"], "FORA_DO_FOCO", titulo)


if __name__ == "__main__":
    unittest.main()
