import main

def test_main_runs_loop(monkeypatch, capsys):
    sleeps = []
    monkeypatch.setattr(main.time, "sleep", lambda s: sleeps.append(s))
    main.main(max_loops=2)
    assert sleeps == [3600, 3600]
    assert "ingest placeholder running" in capsys.readouterr().out