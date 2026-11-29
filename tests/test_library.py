import io

import pytest
from PIL import Image

from modules import library


def _image(fmt="PNG", flip=False):
    img = Image.linear_gradient("L").rotate(90 if flip else -90).convert("RGB")
    out = io.BytesIO()
    img.save(out, fmt)
    return out.getvalue()


@pytest.fixture
def db(tmp_path):
    return tmp_path / "test.db"


def test_create_and_list_case(db):
    library.create_case("Case A", "note", db_path=db)
    assert [c["name"] for c in library.list_cases(db_path=db)] == ["Case A"]


def test_empty_and_duplicate_names_rejected(db):
    library.create_case("Case A", db_path=db)
    for name in ("  ", "Case A"):
        with pytest.raises(ValueError):
            library.create_case(name, db_path=db)


def test_same_file_added_once(db):
    case = library.create_case("A", db_path=db)
    assert library.add_item(case, "a.png", _image(), db_path=db) is True
    assert library.add_item(case, "b.png", _image(), db_path=db) is False
    assert len(library.list_items(case, db_path=db)) == 1


def test_matches_exact_similar_and_different(db):
    case = library.create_case("A", db_path=db)
    library.add_item(case, "a.png", _image(), db_path=db)
    assert library.find_matches(_image(), db_path=db)[0]["match"] == "same file"
    assert library.find_matches(_image("JPEG"), db_path=db)[0]["match"] == "looks similar"
    assert library.find_matches(_image(flip=True), db_path=db) == []


def test_delete_case_removes_items(db):
    case = library.create_case("A", db_path=db)
    library.add_item(case, "a.png", _image(), db_path=db)
    library.delete_case(case, db_path=db)
    assert library.list_cases(db_path=db) == []
    assert library.find_matches(_image(), db_path=db) == []
