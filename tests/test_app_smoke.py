from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def test_app_carrega_sem_erros():
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception


def test_carregar_exemplo_mostra_resultado():
    at = AppTest.from_file(APP, default_timeout=30).run()
    next(b for b in at.button if b.label == "Carregar exemplo").click().run()
    assert not at.exception
    assert any("Pontuação do currículo" in m.value for m in at.markdown)
