from pathlib import Path

from cmc_community_engine.cli import main

FIX = Path(__file__).parent / "fixtures"


def test_cli_report_and_lint(tmp_path, capsys):
    rc = main(["report", str(FIX / "metrics_sample.jsonl"), "--json"])
    assert rc == 0
    assert '"posts": 4' in capsys.readouterr().out

    body = tmp_path / "draft.txt"
    body.write_text("too short")
    rc2 = main(["lint", str(body)])
    assert rc2 == 1
