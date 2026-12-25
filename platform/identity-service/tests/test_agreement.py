import re
from pathlib import Path

import pytest

from app.components.agreement import interface as agreement
from app.errors import DomainError

WEB = Path(__file__).resolve().parents[2] / "forkhatri-web/lib/policy.ts"


def test_website_and_service_mean_the_same_policy() -> None:
    assert re.search(r'POLICY_VERSION = "([^"]+)"', WEB.read_text(encoding="utf-8"))[1] == agreement.POLICY_VERSION


@pytest.mark.parametrize(
    ("version", "adult", "code"),
    [(agreement.POLICY_VERSION, False, "adult_required"), (None, True, "agreement_required"), ("2020-01-01", True, "agreement_required")],
)
def test_both_boxes_are_needed(version, adult, code) -> None:
    with pytest.raises(DomainError) as caught:
        agreement.require(version, adult)
    assert caught.value.code == code


def test_a_full_agreement_passes() -> None:
    agreement.require(agreement.POLICY_VERSION, True)
