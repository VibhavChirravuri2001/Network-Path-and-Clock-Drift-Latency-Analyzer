from src.models import ProbeResult
from src.storage.sqlite_writer import SQLiteWriter


def test_sqlite_writer_round_trips_probe_results(tmp_path) -> None:
    db = tmp_path / "probes.sqlite"
    writer = SQLiteWriter(db)
    writer.write_many(
        [
            ProbeResult(
                target_name="cloudflare",
                target_type="http",
                host="www.cloudflare.com",
                region="local",
                probe_ts_ns=123,
                dns_ms=1.2,
                http_total_ms=42.0,
                status_code=200,
            )
        ]
    )

    df = writer.read_frame()

    assert len(df) == 1
    assert df.iloc[0]["target_name"] == "cloudflare"
    assert df.iloc[0]["http_total_ms"] == 42.0

