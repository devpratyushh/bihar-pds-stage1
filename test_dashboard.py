"""Exercise the dashboard against the committed aggregates without a server."""
from streamlit.testing.v1 import AppTest


def check(app):
    app.run(timeout=45)
    assert not app.exception, [error.message for error in app.exception]
    assert not app.error
    if app.radio[0].value not in ("Overview", "Source data"):
        assert app.get("plotly_chart")


if __name__ == "__main__":
    app = AppTest.from_file("app.py")
    check(app)
    assert app.radio[0].value == "Overview"
    app.radio[0].set_value("Findings")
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
    from pathlib import Path
    import pandas as pd
    app.radio[0].set_value("Source data")
    check(app)
    assert len(app.selectbox[0].options) == 11
    files = list(Path("evidence").glob("*.csv")) + [Path("notes/nfsa.csv"), Path("evidence/stage_1_R.log")]
    for file in files:
        path = str(file)
        key = {"stage_1_R":"benchmarks","gag_household_mae_by_mpce_quintile_sector":"archived"}.get(file.stem,file.stem)
        target = AppTest.from_file("app.py")
        target.query_params["source"] = key
        check(target)
        assert target.selectbox[0].value == key
        if path.endswith(".csv"):
            expected = pd.read_csv(path, dtype=str, keep_default_na=False)
            pd.testing.assert_frame_equal(target.dataframe[0].value, expected)
            target.radio[1].set_value("Raw CSV")
            check(target)
        assert target.code[0].value.strip() == Path(path).read_bytes().decode().strip()
    print("Dashboard checks passed")
