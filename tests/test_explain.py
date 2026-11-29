from modules.explain import QUESTIONS, STATUS_TEXT, explain_finding, explain_result


def test_each_finding_is_explained():
    result = {"findings": [{"module": "Metadata", "status": "unavailable"},
                           {"module": "AI-image detector", "status": "ok"}]}
    rows = explain_result(result)
    assert [name for name, _ in rows] == ["Metadata", "AI-image detector"]
    assert "Metadata is information" in rows[0][1]
    assert "indicator" in rows[1][1]


def test_unknown_module_and_status():
    assert explain_finding({"module": "Other", "status": "??"}) == "The status of this check is unknown."


def test_no_verdict_wording():
    text = " ".join(list(STATUS_TEXT.values()) + list(QUESTIONS.values())).lower()
    for phrase in ("this image is real", "this image is fake"):
        assert phrase not in text
