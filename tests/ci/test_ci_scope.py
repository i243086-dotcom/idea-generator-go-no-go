"""Regression checks for CI omissions found in the independent PR #6 review."""

from pathlib import Path

from scripts.ci_scope import job_images, python_sources, runtime_services


def test_new_services_and_root_tests_are_not_omitted():
    files = [
        Path(p)
        for p in [
            "schemas/models.py",
            "services/common/http.py",
            "services/gateway/app.py",
            "services/profile/app.py",
            "services/ui/package.json",
            "services/verdict/app.py",
            "services/orchestrator/app.py",
            "services/agentops/app.py",
            "tests/test_verdict.py",
            "services/future_module/main.py",
            "services/future_module/tests/test_api.py",
            "jobs/future_job/main.py",
            "eval/future/test_behavior.py",
        ]
    ]
    assert runtime_services(files) == [
        "agentops",
        "future_module",
        "gateway",
        "orchestrator",
        "profile",
        "ui",
        "verdict",
    ]
    lint = python_sources(files, production=False)
    types = python_sources(files, production=True)
    assert "tests/test_verdict.py" in lint
    assert "services/future_module/tests/test_api.py" in lint
    assert "services/future_module/main.py" in types
    assert "jobs/future_job/main.py" in types
    assert "services/agentops/app.py" in types


def test_readme_only_modules_are_not_invented_runtime_services():
    assert runtime_services([Path("services/scorer/README.md")]) == []
    # An incomplete introduction must enter inventory, not disappear for lacking Dockerfile.
    assert runtime_services([Path("services/scorer/app.py")]) == ["scorer"]
    assert runtime_services([Path("services/scorer/tests/test_api.py")]) == ["scorer"]


def test_new_offline_jobs_cannot_disappear_from_image_inventory():
    assert job_images([Path("jobs/later/README.md")]) == []
    assert job_images([Path("jobs/ingestion/__main__.py"), Path("jobs/ingestion/pipeline.py")]) == [
        "ingestion"
    ]
    assert job_images([Path("jobs/future_job/task.py")]) == ["future_job"]
