import importlib.util
import tempfile
import unittest
from pathlib import Path

from openpyxl import load_workbook

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "validar_whatsapp.py"


def carrega_modulo():
    spec = importlib.util.spec_from_file_location("validar_whatsapp", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


vw = carrega_modulo()


class TestCandidatosWhatsapp(unittest.TestCase):
    def test_celular_11_digitos_um_candidato(self):
        self.assertEqual(vw.candidatos_whatsapp("(99) 98511-4073"), ["5599985114073"])

    def test_celular_11_digitos_sem_pontuacao(self):
        self.assertEqual(vw.candidatos_whatsapp("99985114073"), ["5599985114073"])

    def test_fixo_10_digitos_duas_variacoes(self):
        # (99) 3521-1234 -> DDD 99 + 8 dígitos. Pode ser fixo ou celular pré-2017.
        self.assertEqual(
            vw.candidatos_whatsapp("(99) 3521-1234"),
            ["559935211234", "5599935211234"],
        )

    def test_numero_ja_com_ddi(self):
        self.assertEqual(vw.candidatos_whatsapp("+55 (99) 98511-4073"), ["5599985114073"])

    def test_sem_telefone(self):
        self.assertEqual(vw.candidatos_whatsapp(""), [])


class TestLinkWhatsapp(unittest.TestCase):
    def test_formato(self):
        self.assertEqual(vw.link_whatsapp("5599985114073"), "https://wa.me/5599985114073")

    def test_sem_mensagem_pre_definida(self):
        link = vw.link_whatsapp("5599985114073")
        self.assertNotIn("text=", link)
        self.assertNotIn("?", link)


from unittest import mock


class TestClassificaTelefone(unittest.TestCase):
    def test_sem_telefone(self):
        r = vw.classifica_telefone(None, "")
        self.assertEqual(r["status_whatsapp"], "sem_numero")
        self.assertEqual(r["link_whatsapp"], "")

    def test_formato_invalido(self):
        r = vw.classifica_telefone(None, "123")
        self.assertEqual(r["status_whatsapp"], "errado")

    def test_ativo_gera_link(self):
        with mock.patch.object(vw, "verifica_numero", return_value=("ativo", "SolarX", "5599985114073")):
            r = vw.classifica_telefone(None, "(99) 98511-4073")
        self.assertEqual(r["status_whatsapp"], "ativo")
        self.assertEqual(r["nome_whatsapp"], "SolarX")
        self.assertEqual(r["link_whatsapp"], "https://wa.me/5599985114073")

    def test_inativo_passa_todos_candidatos(self):
        with mock.patch.object(vw, "verifica_numero", return_value=("inativo", "", "")) as m:
            r = vw.classifica_telefone(None, "(99) 3521-1234")
        # verifica_numero recebe os dois candidatos (fixo e celular)
        self.assertEqual(m.call_args[0][1], ["559935211234", "5599935211234"])
        self.assertEqual(r["status_whatsapp"], "inativo")
        self.assertEqual(r["link_whatsapp"], "")


class TestEscritores(unittest.TestCase):
    REGISTROS = [
        {"nome": "SolarX", "telefone": "(99) 98511-4073", "endereco": "Centro", "categoria": "Energia solar",
         "busca": "solar imperatriz", "status": "", "status_whatsapp": "ativo",
         "nome_whatsapp": "SolarX", "link_whatsapp": "https://wa.me/5599985114073", "validacao": "WhatsApp ativo: SolarX"},
        {"nome": "Empresa B", "telefone": "(99) 3521-1234", "endereco": "", "categoria": "",
         "busca": "", "status": "", "status_whatsapp": "inativo",
         "nome_whatsapp": "", "link_whatsapp": "", "validacao": ""},
    ]

    def test_xlsx_tem_hiperlink_na_coluna_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            saida = Path(tmp) / "leads_validados.xlsx"
            vw.escreve_xlsx(self.REGISTROS, saida)
            wb = load_workbook(saida)
            ws = wb.active
            cabecalho = [c.value for c in ws[1]]
            self.assertIn("link_whatsapp", cabecalho)
            li = cabecalho.index("link_whatsapp") + 1
            cel = ws.cell(row=2, column=li)
            self.assertEqual(cel.hyperlink.target, "https://wa.me/5599985114073")
            self.assertIsNone(ws.cell(row=3, column=li).hyperlink)

    def test_pdf_e_gerado(self):
        with tempfile.TemporaryDirectory() as tmp:
            saida = Path(tmp) / "leads_validados.pdf"
            vw.escreve_pdf(self.REGISTROS, saida)
            self.assertTrue(saida.exists())
            self.assertGreater(saida.stat().st_size, 1000)
            with saida.open("rb") as f:
                self.assertEqual(f.read(4), b"%PDF")
