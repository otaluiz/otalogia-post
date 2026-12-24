import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "automation"))
import telegram_aprovacao as t


def toque(chat, dado, de=None):
    return {"update_id": 1, "callback_query": {"from": {"id": de or chat}, "data": dado, "message": {"chat": {"id": chat}}}}


class TelegramTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for p in (mock.patch.object(t, "RAIZ", Path(tmp.name)), mock.patch.dict(os.environ, TELEGRAM_CHAT_ID="7", TELEGRAM_BOT_TOKEN="segredo")):
            p.start()
            self.addCleanup(p.stop)
        for s, n in (("x", 10), ("y", 11)):
            (t.RAIZ / s / "png").mkdir(parents=True)
            t.gravar(s, {"status": "rascunho", "tema": s, "aprovacao": {"mensagem": n}})
        self.svc = mock.MagicMock()

    def aplicar(self, toques, notas=None, quatro=("x", "y")):
        with mock.patch.object(t, "api"):
            t.aplicar(self.svc, {"04": "Q", "06": "S"}, {"04": {s: "id-" + s for s in quatro}, "06": {}}, toques, notas or {})

    def test_so_o_chat_cadastrado_decide(self):
        ups = [toque(9, "a:x"), toque(7, "a:x", de=9), toque(7, "a:nao-existe"), toque(7, "z:y")]
        self.assertEqual(t.decisoes(ups, "7", t.enviados()), ({}, {}))

    def test_ultimo_toque_vale_e_resposta_vira_nota(self):
        ups = [toque(7, "a:x"), toque(7, "r:x"),
               {"update_id": 2, "message": {"chat": {"id": 7}, "text": "troca a capa", "reply_to_message": {"message_id": 11}}}]
        self.assertEqual(t.decisoes(ups, "7", t.enviados()), ({"x": "r"}, {"y": "troca a capa"}))

    def test_aprovar_move_e_recusar_nao(self):
        self.aplicar({"x": "a", "y": "r"}, {"y": "fraco"})
        self.svc.files().update.assert_called_once_with(fileId="id-x", addParents="S", removeParents="Q", fields="id")
        self.assertEqual((t.ler("x")["status"], t.ler("y")["status"], t.ler("y")["aprovacao"]["comentario"]), ("aprovado", "rejeitado", "fraco"))

    def test_repetir_nao_move_de_novo_e_sem_pasta_nao_aprova(self):
        self.aplicar({"x": "a"}); self.aplicar({"x": "a"}); self.aplicar({"y": "a"}, quatro=())
        self.assertEqual(self.svc.files().update.call_count, 1)
        self.assertEqual(t.ler("y")["status"], "rascunho")

    def test_erro_de_rede_nao_mostra_o_token(self):
        with mock.patch.object(t.requests, "post", side_effect=t.requests.ConnectionError("https://api.telegram.org/botsegredo/x")):
            with self.assertRaises(RuntimeError) as e:
                t.api("getMe")
        self.assertNotIn("segredo", str(e.exception))

    def test_envia_so_rascunho_novo_do_estilo_post(self):
        base = {"tema": "T", "status": "rascunho", "template": "P1-P3", "slides": [1, 2]}
        for s, extra in (("novo", {}), ("antigo", {"template": "T1-T4"}), ("recusado", {"status": "rejeitado"})):
            (t.RAIZ / s / "png").mkdir(parents=True)
            t.gravar(s, {**base, **extra})
        arq = {"slide-01.png": "1", "slide-02.png": "2", "metadata.json": "m"}

        class Leitor:
            def __init__(self, b, _): self.b = b
            def next_chunk(self): self.b.write(b'{"legenda": "L"}'); return None, True
        falso = mock.MagicMock(return_value={"message_id": 5})
        with mock.patch.object(t, "api", falso), mock.patch.dict(sys.modules, {
                "upload_drive": mock.MagicMock(filhos=lambda *a: arq), "googleapiclient": mock.MagicMock(),
                "googleapiclient.http": mock.MagicMock(MediaIoBaseDownload=Leitor)}):
            t.enviar(self.svc, {"04": {s: s for s in ("novo", "antigo", "recusado", "x")}, "06": {}})
        self.assertEqual([c.args[0] for c in falso.call_args_list], ["sendMediaGroup", "sendMessage"])
        self.assertEqual(t.ler("novo")["aprovacao"], {"mensagem": 5})
        self.assertNotIn("aprovacao", t.ler("antigo"))


if __name__ == "__main__":
    unittest.main()
