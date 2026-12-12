from lab.canary import StickyRouter


def test_existing_assignment_survives_ramped_percentage():
    router = StickyRouter()
    session = next(f"ticket-{n}" for n in range(1000) if 5 <= router.bucket(f"ticket-{n}") < 25)
    router.set_percent(5)
    assert router.assign(session) == "stable"
    router.set_percent(25)
    assert router.assign(session) == "stable"
    router.end_session(session)
    assert router.assign(session) == "canary"


def test_abort_drains_existing_canaries_and_sends_new_sessions_to_stable():
    router = StickyRouter()
    router.set_percent(100)
    assert router.assign("B") == router.assign("A") == "canary"
    assert router.abort() == ["A", "B"]
    assert router.canary_percent == 0
    router.set_percent(100)
    assert router.assign("new") == "stable"
    assert router.assign("A") == "canary"
    router.end_session("A")
    assert router.abort() == ["B"]
