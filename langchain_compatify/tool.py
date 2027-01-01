"""A tool that checks whether an accessory works with a device."""

from __future__ import annotations

import re
from typing import Any

import requests
from langchain_core.tools import BaseTool
from langchain_core.utils import secret_from_env
from pydantic import BaseModel, Field, SecretStr

API_URL = "https://api.compatify.io/v1/query"


def _read_note(notes: str | None) -> str | None:
    # Notes start with a label nobody needs here. The few that hold codes are left out.
    note = (notes or "").removeprefix("Compatify record:").strip()
    return note if note and not re.search(r"\w_\w", note) else None


class CompatifyCheckInput(BaseModel):
    """Input for CompatifyCheck."""

    accessory: str = Field(
        min_length=1,
        description="The accessory, part or refill. Use the exact name or model number.",
    )
    device: str = Field(
        min_length=1,
        description="The device or appliance. Use the exact name or model number.",
    )


class CompatifyCheck(BaseTool):
    """Checks whether an accessory, part or refill works with a device or appliance.

    Reads the API key from ``COMPATIFY_API_KEY`` unless ``api_key`` is given.
    """

    name: str = "check_compatibility"
    description: str = (
        "Checks whether an accessory, part or refill works with a device or "
        "appliance: chargers, cases, ink, filters, coffee pods, mounts and more. "
        "Returns yes, no or unknown, with the source. If there's a note, pass it "
        "on, because it can hold a limit. Unknown is not a no."
    )
    args_schema: type[BaseModel] = CompatifyCheckInput
    api_key: SecretStr = Field(
        default_factory=secret_from_env(
            "COMPATIFY_API_KEY",
            error_message=(
                "Set COMPATIFY_API_KEY or pass api_key. "
                "Get a key at https://compatify.io/signup"
            ),
        )
    )
    timeout: float = 30

    def _run(self, accessory: str, device: str, **_: Any) -> dict[str, Any]:
        response = requests.post(
            API_URL,
            headers={"Authorization": f"Bearer {self.api_key.get_secret_value()}"},
            json={"query": f"Does {accessory} work with {device}?"},
            timeout=self.timeout,
        )
        if response.status_code == 404:  # product not on file
            return {"answer": "unknown"}
        response.raise_for_status()
        data = response.json()
        compatible = data.get("compatible")
        sure = (data.get("confidence") or 0) >= 0.7 and not data.get("under_review")
        if not isinstance(compatible, bool) or not sure:
            return {"answer": "unknown"}
        return {
            "answer": "yes" if compatible else "no",
            "note": _read_note(data.get("notes")),
            "source": data.get("source_name"),
            "checked_recently": data.get("freshness_status") == "fresh",
        }
