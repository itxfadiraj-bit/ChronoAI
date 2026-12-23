from pathlib import Path
from streamlit.testing.v1 import AppTest
def test_streamlit_pages_and_actions():
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),default_timeout=20).run()
    assert not app.exception
    app.sidebar.button[0].click().run()
    assert app.metric[0].value=="6"
    for page,button in [("My timetable",None),("AI document import",None),("Schedule optimizer","Find conflict-free schedule"),("Repair schedule","Find conflict-free schedule"),("Evaluation","Run baseline comparison")]:
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception
        if button:
            next(b for b in app.button if b.label==button).click().run()
            assert not app.exception
            if page!="Evaluation":
                assert app.metric[0].value=="6/6"
                assert app.metric[1].value=="0"
