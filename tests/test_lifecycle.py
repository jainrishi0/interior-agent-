import pytest

from ii import evidence, lifecycle


def test_task_transitions():
    lifecycle.check_task("pending", "running")
    lifecycle.check_task("review", "done")
    with pytest.raises(lifecycle.TransitionError):
        lifecycle.check_task("done", "running")
    with pytest.raises(lifecycle.TransitionError):
        lifecycle.check_task("pending", "done")


def test_project_transitions():
    lifecycle.check_project("planned", "running")
    lifecycle.check_project("running", "partial")
    with pytest.raises(lifecycle.TransitionError):
        lifecycle.check_project("complete", "running")


def test_evidence_client_safety():
    assert evidence.is_client_safe("calculated")
    assert not evidence.is_client_safe("requires_professional_validation")
    assert not evidence.is_client_safe("model_generated_suggestion")
    assert evidence.approve("requires_professional_validation", None) == "requires_professional_validation"
    assert evidence.approve("requires_professional_validation", "PE-1234") == "professionally_approved"
