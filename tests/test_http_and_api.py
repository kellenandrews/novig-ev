"""Tests for HTTP error handling, the comparer wiring and the web API."""

from unittest.mock import MagicMock

import pytest
import requests
from fastapi.testclient import TestClient

from src.api.http_client import UpstreamError, get_json
from src.core.config import Settings
from src.core.prop_comparer import PropComparer
from src.core.prop_creator import DFSProp, SportsbookProp
from src.utils.league_mapper import get_league
from src.utils.novig_calc import calculate_true_probability
from src.web import api as web_api


def fake_response(status=200, body=None, json_error=False):
    response = MagicMock()
    response.status_code = status
    response.ok = 200 <= status < 300
    if json_error:
        response.json.side_effect = ValueError("no json")
    else:
        response.json.return_value = body
    return response


def test_get_json_success():
    session = MagicMock()
    session.get.return_value = fake_response(body={"a": 1})
    assert get_json("https://example.com/x", session=session, timeout=3) == {"a": 1}
    assert session.get.call_args.kwargs["timeout"] == 3


def test_get_json_http_error_hides_query_string():
    session = MagicMock()
    session.get.return_value = fake_response(401, {"message": "Invalid key"})
    with pytest.raises(UpstreamError) as info:
        get_json("https://example.com/v4/sports", params={"apiKey": "SECRET"}, session=session)
    assert "401" in str(info.value) and "Invalid key" in str(info.value)
    assert "SECRET" not in str(info.value)


def test_get_json_network_error_and_bad_body():
    session = MagicMock()
    session.get.side_effect = requests.Timeout("https://example.com/?apiKey=SECRET")
    with pytest.raises(UpstreamError) as info:
        get_json("https://example.com/", session=session)
    assert "SECRET" not in str(info.value)

    session = MagicMock()
    session.get.return_value = fake_response(json_error=True)
    with pytest.raises(UpstreamError):
        get_json("https://example.com/", session=session)


def test_get_json_cache(tmp_path):
    session = MagicMock()
    session.get.return_value = fake_response(body=[1, 2])
    first = get_json("https://example.com/c", session=session, cache_dir=tmp_path, cache_ttl=60)
    second = get_json("https://example.com/c", session=session, cache_dir=tmp_path, cache_ttl=60)
    assert first == second == [1, 2]
    assert session.get.call_count == 1


class StubFinder:
    def get_fair_props_by_league(self, league_key, max_games=None):
        over, under = calculate_true_probability(-160, 130)
        return [SportsbookProp("A Player", "points", 20.5, -160, 130, over, under)]


class StubDFS:
    def __init__(self, platform, fail=False):
        self.platform = platform
        self.fail = fail

    def get_props_by_league(self, code):
        if self.fail:
            raise UpstreamError("down")
        return [DFSProp(self.platform, "A Player", "points", 20.5, "standard", code)]


def make_comparer(fail_underdog=False):
    return PropComparer(
        settings=Settings(odds_api_key="test"),
        finder=StubFinder(),
        prizepicks=StubDFS("prizepicks"),
        underdog=StubDFS("underdog", fail=fail_underdog),
    )


def test_comparer_scan_and_partial_failure():
    result = make_comparer(fail_underdog=True).scan(get_league("basketball_nba"))
    assert [o.platform for o in result.opportunities] == ["prizepicks"]
    assert result.errors == {"underdog": "down"}
    assert result.dfs_counts == {"prizepicks": 1}


def test_api_endpoints(monkeypatch):
    monkeypatch.setattr(web_api, "PropComparer", lambda: make_comparer())
    client = TestClient(web_api.app)

    assert client.get("/api/health").json() == {"status": "ok"}
    keys = [league["key"] for league in client.get("/api/leagues").json()]
    assert "basketball_nba" in keys

    assert client.get("/api/opportunities", params={"league": "nope"}).status_code == 404
    assert client.get("/api/opportunities", params={"league": "basketball_nba", "variation": -1}).status_code == 422

    body = client.get("/api/opportunities", params={"league": "basketball_nba"}).json()
    assert len(body["opportunities"]) == 2
    assert body["opportunities"][0]["side"] == "over"
    assert 0 < body["opportunities"][0]["fair_prob"] < 1


def test_api_returns_502_on_sportsbook_failure(monkeypatch):
    class FailingComparer:
        leg_decimal_odds = 3 ** 0.5

        def scan(self, *args, **kwargs):
            raise UpstreamError("api.the-odds-api.com/v4/sports returned HTTP 401")

    monkeypatch.setattr(web_api, "PropComparer", FailingComparer)
    response = TestClient(web_api.app).get("/api/opportunities", params={"league": "basketball_nba"})
    assert response.status_code == 502
