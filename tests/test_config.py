from pathlib import Path

from src.config import load_targets


def test_load_targets_normalizes_required_fields(tmp_path: Path) -> None:
    config = tmp_path / "targets.yaml"
    config.write_text(
        """
targets:
  - name: example
    type: HTTP
    url: https://example.com/api
    region: us-west-2
""",
        encoding="utf-8",
    )

    targets = load_targets(config)

    assert len(targets) == 1
    assert targets[0].name == "example"
    assert targets[0].type == "http"
    assert targets[0].region == "us-west-2"
    assert targets[0].timeout_s == 10.0

