from pokeldn import events


def test_events_are_quiet_unless_asked_for(monkeypatch, capsys):
    monkeypatch.delenv("POKELDN_EVENTS", raising=False)
    events.emit("joined", game="sv")
    assert capsys.readouterr().out == ""


def test_an_event_is_one_json_line(monkeypatch, capsys):
    monkeypatch.setenv("POKELDN_EVENTS", "1")
    events.emit("joined", game="sv", ip="169.254.1.2")
    line = capsys.readouterr().out
    assert line == '[event] {"event": "joined", "game": "sv", "ip": "169.254.1.2"}\n'
    assert events.parse(line.strip()) == {"event": "joined", "game": "sv", "ip": "169.254.1.2"}
    assert events.parse("[sv] something else") is None


def test_a_completed_trade_is_an_event(monkeypatch, capsys):
    import pokeldn.ldn
    monkeypatch.setenv("POKELDN_EVENTS", "1")
    monkeypatch.delenv("POKELDN_RADIO", raising=False)
    pokeldn.ldn.show_done("test-event")
    out = capsys.readouterr().out.splitlines()
    assert out[0] == "[done] test-event 1 complete"
    assert events.parse(out[1]) == {"event": "done", "kind": "test-event", "count": 1}
