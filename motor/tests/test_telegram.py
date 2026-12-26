import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "automation"))
import ajustes  # noqa: E402
import telegram_aprovacao as t  # noqa: E402

with mock.patch.dict(sys.modules, {"upload_drive": mock.MagicMock()}):
    import aprovar_drive  # noqa: E402


def toque(chat, dado, de=None, msg=10):
    return {"update_id": 1, "callback_query": {"from": {"id": de or chat}, "data": dado, "message": {"message_id": msg, "chat": {"id": chat}}}}


def texto(t, para=None, chat=7, de=7):
    m = {"message_id": 99, "chat": {"id": chat}, "from": {"id": de}, "text": t}
    return {"update_id": 2, "message": {**m, **({"reply_to_message": {"message_id": para}} if para else {})}}


class TelegramTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for p in (mock.patch.object(t, "RAIZ", Path(tmp.name)), mock.patch.dict(os.environ, TELEGRAM_CHAT_ID="7", TELEGRAM_BOT_TOKEN="segredo")):
            p.start()
            self.addCleanup(p.stop)
        for s, n in (("x", 10), ("y", 11)):
            (t.RAIZ / s / "png").mkdir(parents=True)
            t.gravar(s, {"status": "rascunho", "tema": s, "aprovacao": {"mensagem": n, "fotos": [n * 10 + 1, n * 10 + 2]}})
        self.svc = mock.MagicMock()

    def aplicar(self, toques, notas=None, quatro=("x", "y"), seis=()):
        with mock.patch.object(t, "api", return_value={"message_id": 50}) as self.api:
            t.aplicar(self.svc, {"04": "Q", "06": "S"},
                      {"04": {s: "id-" + s for s in quatro}, "06": {s: "id-" + s for s in seis}}, toques, notas or {})

    def test_so_o_chat_cadastrado_decide(self):
        ups = [toque(9, "a:x"), toque(7, "a:x", de=9), toque(7, "a:nao-existe"), toque(7, "z:y", msg=11),
               texto("troca", 10, chat=9, de=9), texto("troca", 10, de=9), toque(7, "a:x", msg=3)]  # o último é botão de versão antiga
        self.assertEqual(t.decisoes(ups, "7", t.enviados()), ({}, {}, [], [10, 3]))

    def test_ultimo_toque_vale_e_resposta_vira_nota(self):
        ups = [toque(7, "a:x"), toque(7, "r:x"), texto("troca a capa", 11), texto("menor", 112), texto("/start"), texto("oi")]
        self.assertEqual(t.decisoes(ups, "7", t.enviados()), ({"x": "r"}, {"y": ["troca a capa", "[slide 2] menor"]}, [99], []))

    def test_aprovar_move_e_recusar_nao(self):
        self.aplicar({"x": "a", "y": "r"}, {"y": ["fraco"]})
        self.svc.files().update.assert_called_once_with(fileId="id-x", addParents="S", removeParents="Q", fields="id")
        self.assertEqual((t.ler("x")["status"], t.ler("y")["status"], t.ler("y")["aprovacao"]["comentario"]), ("aprovado", "rejeitado", "fraco"))

    def test_repetir_nao_move_de_novo_e_sem_pasta_nao_aprova(self):
        self.aplicar({"x": "a"}); self.aplicar({"x": "a"}); self.aplicar({"y": "a"}, quatro=())
        self.assertEqual(self.svc.files().update.call_count, 1)
        self.assertEqual(t.ler("y")["status"], "rascunho")

    def test_ajuste_tira_da_fila_e_vale_mais_que_o_toque(self):
        t.gravar("x", {**t.ler("x"), "status": "aprovado"})
        self.aplicar({"y": "a"}, {"x": ["cor"], "y": ["texto"]}, quatro=("y",), seis=("x",))
        self.svc.files().update.assert_called_once_with(fileId="id-x", addParents="Q", removeParents="S", fields="id")
        self.assertEqual([(t.ler(s)["status"], t.ler(s)["aprovacao"]["ajuste"]) for s in "xy"], [("rascunho", "cor"), ("rascunho", "texto")])
        self.aplicar({"y": "a"})  # aprovar com ajuste pendente não vale
        self.assertEqual(t.ler("y")["status"], "rascunho")

    def test_botao_ajustar_espera_o_texto_e_publicado_nao_ajusta(self):
        self.aplicar({"x": "j"}, {"y": ["tarde"]}, quatro=("x",))
        self.assertNotIn("ajuste", t.ler("x")["aprovacao"])
        self.assertNotIn("ajuste", t.ler("y")["aprovacao"])

    def test_concluir_libera_reenvio_e_guarda_historico(self):
        t.gravar("x", {**t.ler("x"), "aprovacao": {"mensagem": 10, "ajuste": "cor"}})
        with mock.patch.object(ajustes, "RAIZ", t.RAIZ):
            self.assertEqual(list(ajustes.pendentes()), ["x"])
            ajustes.concluir("x")
            self.assertEqual(ajustes.pendentes(), {})
            self.assertRaises(SystemExit, ajustes.concluir, "y")
        self.assertEqual(t.ler("x")["aprovacao"], {"pronto": True, "historico": ["cor"]})

    def test_devolver_tira_da_fila_e_pede_nova_aprovacao(self):
        t.gravar("x", {**t.ler("x"), "status": "aprovado"})
        with mock.patch.object(aprovar_drive, "pastas", return_value=({"04": "Q", "06": "S"}, {"04": {}, "06": {"x": "id-x"}})):
            self.assertRaises(SystemExit, aprovar_drive.devolver, self.svc, ["x", "y"])  # um inválido trava tudo
            self.svc.files().update.assert_not_called()
            aprovar_drive.devolver(self.svc, ["x"])
        self.svc.files().update.assert_called_once_with(fileId="id-x", addParents="Q", removeParents="S", fields="id")
        self.assertEqual((t.ler("x")["status"], "aprovacao" in t.ler("x")), ("rascunho", False))

    def test_processar_le_do_banco_e_so_apaga_no_confirmar(self):
        chamadas = []

        def banco(verbo, tabela, corpo=None, **f):
            chamadas.append((verbo, tabela, f.get("update_id")))
            return [{"dados": {**toque(7, "a:x"), "update_id": 5}}] if verbo == "GET" else None
        with mock.patch.object(t, "banco", banco), mock.patch.object(t, "api", return_value={}) as api, \
                mock.patch.object(t, "pastas", return_value=({"04": "Q", "06": "S"}, {"04": {"x": "id-x"}, "06": {}})), \
                mock.patch.object(t, "OFFSET", t.RAIZ / "offset"), mock.patch.object(t, "enviar"), \
                mock.patch.dict(os.environ, NEXT_PUBLIC_SUPABASE_URL="https://s"), mock.patch.dict(sys.modules, {"upload_drive": mock.MagicMock()}):
            t.processar()
            self.assertEqual([c[:2] for c in chamadas], [("POST", "config"), ("GET", "updates")])
            t.confirmar()
        self.assertEqual(chamadas[-1], ("DELETE", "updates", "lte.5"))
        self.assertEqual(api.call_args_list[0].args[0], "setWebhook")
        self.assertNotIn("segredo", api.call_args_list[0].kwargs["secret_token"])
        self.assertEqual(t.ler("x")["status"], "aprovado")

    def test_erro_de_rede_nao_mostra_o_token(self):
        with mock.patch.object(t.requests, "post", side_effect=t.requests.ConnectionError("https://api.telegram.org/botsegredo/x")):
            with self.assertRaises(RuntimeError) as e:
                t.api("getMe")
        self.assertNotIn("segredo", str(e.exception))

    def test_envia_so_rascunho_novo_do_estilo_post(self):
        base = {"tema": "T", "status": "rascunho", "template": "P1-P3", "slides": [1, 2]}
        for s, extra in (("novo", {}), ("refeito", {"aprovacao": {"pronto": True, "historico": ["cor"]}}), ("antigo", {"template": "T1-T4"}), ("recusado", {"status": "rejeitado"})):
            (t.RAIZ / s / "png").mkdir(parents=True)
            t.gravar(s, {**base, **extra})
        arq = {"slide-01.png": "1", "slide-02.png": "2", "metadata.json": "m"}

        class Leitor:
            def __init__(self, b, _): self.b = b
            def next_chunk(self): self.b.write(b'{"legenda": "L"}'); return None, True
        falso = mock.MagicMock(side_effect=lambda m, *a, **k: [{"message_id": 3}, {"message_id": 4}] if m == "sendMediaGroup" else {"message_id": 5})
        sincronizar = mock.MagicMock()
        with mock.patch.object(t, "api", falso), mock.patch.dict(sys.modules, {
                "upload_drive": mock.MagicMock(filhos=lambda *a: arq), "atualizar_cta_drive": mock.MagicMock(sincronizar=sincronizar), "googleapiclient": mock.MagicMock(),
                "googleapiclient.http": mock.MagicMock(MediaIoBaseDownload=Leitor)}):
            t.enviar(self.svc, {"04": {s: s for s in ("novo", "refeito", "antigo", "recusado", "x")}, "06": {}})
        self.assertEqual([c.args[0] for c in falso.call_args_list], ["sendMediaGroup", "sendMessage"] * 2)
        sincronizar.assert_called_once_with(self.svc, "refeito", "refeito")
        self.assertIn("Versão 2", falso.call_args.kwargs["text"])
        self.assertEqual(t.ler("novo")["aprovacao"], {"mensagem": 5, "fotos": [3, 4]})
        self.assertEqual(t.ler("refeito")["aprovacao"]["historico"], ["cor"])
        self.assertNotIn("aprovacao", t.ler("antigo"))


if __name__ == "__main__":
    unittest.main()
