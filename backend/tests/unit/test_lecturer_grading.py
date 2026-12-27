from fastapi.testclient import TestClient
import pytest
from pydantic import ValidationError

from app.main import app
from app.modules.enrollment.lecturer.schemas import GradePatch

BASE = "/api/v1/lecturer"


@pytest.mark.parametrize("payload", [
    {}, {"letter_grade": "A"}, {"progress_score": -0.01}, {"final_score": 10.01},
    {"final_score": 4.555}, {"final_score": 9.499999999999}, {"progress_score": True}, {"progress_score": "8"},
    {"progress_score": 0, "lecturer_id": 4},
])
def test_invalid_grade(payload):
    with pytest.raises(ValidationError):
        GradePatch(**payload)


@pytest.mark.parametrize("score", [0, 0.01, 7.99, 10, None])
def test_sparse_patch(score):
    assert GradePatch(final_score=score).model_dump(exclude_unset=True) == {"final_score": score}


@pytest.mark.parametrize("method,path", [
    ("get", "/classes"), ("get", "/classes/{id}/students"),
    ("patch", "/enrollments/{id}/grade"), ("post", "/enrollments/{id}/complete"),
])
def test_lecturer_openapi_and_authentication(method, path):
    paths = app.openapi()["paths"]
    assert paths[BASE + path][method]["security"]
    assert not any(url.endswith("/lock") for url in paths)
    result = TestClient(app).request(method, BASE + path.format(id=1))
    assert result.status_code == 401
    assert result.json()["error"]["code"] == "UNAUTHENTICATED"
