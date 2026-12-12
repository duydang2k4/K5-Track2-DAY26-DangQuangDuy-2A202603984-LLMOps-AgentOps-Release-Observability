from lab.canary import StickyRouter


def test_ramp_crosses_bucket_only_for_new_sessions():
    router = StickyRouter()
    sid = next(str(i) for i in range(1000) if 5 <= router.bucket(str(i)) < 25)
    router.set_percent(5)
    assert router.assign(sid) == "stable"
    for percent in (25, 50):
        router.set_percent(percent)
        assert router.assign(sid) == "stable"
    router.end_session(sid)
    assert router.assign(sid) == "canary"


def test_abort_drains_only_open_canaries_and_prevents_reentry():
    router = StickyRouter()
    assert router.assign("existing") == "stable"
    router.set_percent(100)
    for sid in ("z", "closed", "a"):
        assert router.assign(sid) == "canary"
    router.end_session("closed")
    assert router.abort() == ["a", "z"]
    assert router.canary_percent == 0
    assert router.assign("a") == "canary"
    router.end_session("a")
    router.set_percent(100)
    assert router.assign("a") == router.assign("new") == "stable"
    assert router.abort() == ["z"]
