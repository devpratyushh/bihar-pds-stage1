"""Exercise the dashboard against the committed aggregates without a server."""
from streamlit.testing.v1 import AppTest


def check(app):
    app.run(timeout=45)
    assert not app.exception, [error.message for error in app.exception]
    assert not app.error
    assert app.get("plotly_chart")


if __name__ == "__main__":
    app = AppTest.from_file("app.py")
    check(app)
    assert len(app.get("plotly_chart")) == 2
    for round_number in range(1,6):
        app.radio[1].set_value(round_number)
        check(app)
    for page in ("Households","Districts","Survey checks","States & PDS"):
        app.radio[0].set_value(page)
        check(app)
        if page in ("Households", "Districts"):
            for option in app.radio[1].options:
                app.radio[1].set_value(option)
                check(app)
        if page == "States & PDS":
            assert len(app.selectbox[0].options) == 36
            for code in [*range(1,26), *range(27,38)]:
                app.selectbox[0].set_value(code)
                check(app)
            for measure in app.radio[1].options:
                app.radio[1].set_value(measure)
                app.checkbox[0].check()
                check(app)
    print("Dashboard checks passed")
