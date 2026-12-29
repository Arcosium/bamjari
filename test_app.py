from datetime import date, datetime, timedelta
from http.client import BadStatusLine, HTTPMessage, IncompleteRead
from io import BytesIO
from pathlib import Path
import shutil
import subprocess
from urllib.error import HTTPError
from urllib.request import HTTPSHandler
from urllib.response import addinfourl
from unittest.mock import Mock

import pytest
import app


@pytest.fixture
def client(monkeypatch):
    app.cache.clear()
    monkeypatch.setattr(app, "forecast", lambda now, spot: ([], None, True))
    monkeypatch.delenv("GENRANK_API_KEY", raising=False)
    return app.app.test_client()


@pytest.fixture
def clock(monkeypatch):
    class Clock(datetime):
        at = datetime(2026, 12, 26, 23, 50, tzinfo=app.KST)

        @classmethod
        def now(cls, tz):
            return cls.at.astimezone(tz)

    monkeypatch.setattr(app, "datetime", Clock)
    monkeypatch.setattr(app, "monotonic", lambda: Clock.at.timestamp())
    return Clock


def test_views_and_invalid_requests(client):
    home = client.get("/").text
    assert "응봉산 팔각정" in home and "6위" in home and "API 미연결" in home
    reverse = client.get("/?from=spot&pick=wall").text
    assert "N서울타워" in reverse and "DDP" in reverse
    assert "서울 종로구 ·" not in reverse and "명소 · 7위" in reverse
    assert "서울 성동구 · 1위" not in client.get("/?from=spot&pick=eung").text
    assert "서울 성동구 · 6위" in home
    assert 'pick=wall&amp;previous=ddp' in client.get("/?pick=ddp").text
    assert 'pick=ddp&amp;previous=wall' in client.get("/?from=spot&pick=wall&previous=ddp").text
    assert 'pick=tower&amp;previous=wall' in client.get("/?from=spot&pick=wall&previous=bridge").text
    assert "광안리해수욕장" in client.get("/?pick=bridge").text
    assert client.get("/?pick=wrong").status_code == 404
    assert client.get("/?mode=stars&night=bad").status_code == 400
    assert client.get("/?mode=fire&pick=unknown").status_code == 404


def test_live_counts_and_cache(client, monkeypatch):
    calls = []
    def fake(url, headers):
        assert headers["Authorization"] == "Bearer demo-key"
        calls.append(url)
        return dict(question=dict(slug=app.QUESTION, status="active"), week_start="2026-12-20",
                    entities=[dict(id="1", name="N서울타워"), dict(id="2", name="서울 낙산공원 성곽길")],
                    responses=[dict(status="ok", week_start="2026-12-20", entities=[
                        dict(id=i, role="answer") for i in ("1", "2", "2", "unknown")]),dict(status="failed")])
    monkeypatch.setenv("GENRANK_API_KEY","demo-key")
    monkeypatch.setattr(app,"fetch",fake)
    page = client.get("/").text
    assert page.index("<h3>낙산공원 성곽길</h3>") < page.index("<h3>응봉산 팔각정</h3>")
    assert "2026-12-20 주간 답변 1건 중 N서울타워 언급 1건" in page
    assert "서울 낙산공원 성곽길 언급 1건 · 두 곳 동시 언급 1건" in page and "demo-key" not in page
    client.get("/")
    assert len(calls)==1
    monkeypatch.setattr(app,"fetch", lambda *a: (_ for _ in ()).throw(HTTPError("x",429,"quota",{},None)))
    app.cache.clear()
    monkeypatch.setattr(app, "forecast", lambda now, spot: ([], None, True))
    assert "API 갱신 실패" in client.get("/").text


def test_cloud_failure_and_time(client, monkeypatch):
    def offline():
        raise TimeoutError
    monkeypatch.setattr(app, "weather", offline)
    response = client.get("/?mode=stars")
    assert "추천 보류" in response.text and "비교 1순위" not in response.text
    now = datetime(2026,12,26,18,0,tzinfo=app.KST)
    rows = app.observe((36.83,129.27),date(2026,12,26),{"2026-12-26T19:00":0},now)
    assert rows[0]["at"].hour==19 and rows[0]["cost"]==0
    assert rows[-1]["at"].day==27 and rows[-1]["cost"] is None
    after = app.observe((36.83,129.27),now.date(),{},now+timedelta(minutes=61))
    assert after[0]["at"].hour==20


def test_fire_times(client, clock):
    event=app.EVENTS["jumunjin"]
    start=datetime(2027,1,1,tzinfo=app.KST)
    assert app.status(event, start-timedelta(seconds=1))[2]=="예정"
    assert app.status(event, start)[2]=="진행 시간대"
    assert app.status(event, start+timedelta(minutes=20))[2]=="종료"
    busan = client.get("/?mode=fire&pick=busan").text
    assert "광안리해수욕장 · 이기대 · 해운대 일대" in busan
    assert 'property="og:description" content="2026년 11월 07일 · 종료 · 행사 장소 광안리해수욕장' in busan
    assert 'property="og:description" content="2027년 01월 01일 · 예정 · 관람 장소 주문진 행사장' in client.get("/?mode=fire").text
    assert "동백섬" not in busan and "광안대교 앞 해상" not in busan


def test_expired_link_and_weather_pairing(client, monkeypatch):
    def fake(url):
        assert "cloud_cover" in url
        return [dict(latitude=lat, longitude=lon, utc_offset_seconds=32400,
                     hourly=dict(time=["2026-12-26T20:00","2026-12-26T21:00"],cloud_cover=[n,None]))
                for (lat,lon),n in [((36.83,129.27),21),((37.62,128.74),92)]]
    monkeypatch.setattr(app,"fetch",fake)
    assert app.weather()=={"park":{"2026-12-26T20:00":21},"hill":{"2026-12-26T20:00":92}}
    assert "오늘 밤을 표시" in client.get("/?mode=stars&night=2001-01-01").text


def test_equal_visible_moon_phases(client, monkeypatch, clock):
    clock.at = datetime(2026, 12, 26, 3, 50, tzinfo=app.KST)
    clear = {f"2026-12-26T0{h}:00": 0 for h in (4, 5, 6)}
    monkeypatch.setattr(app, "weather", lambda: dict.fromkeys(app.SKIES, clear))
    page = client.get("/?mode=stars&night=2026-12-25").text
    assert page.count("12.26 04시 · 구름 0% · 달 밝은 면 95%") == 2
    assert "비교 1순위" not in page


@pytest.mark.parametrize("error", [IncompleteRead(b"partial"), BadStatusLine("invalid")])
def test_midnight_outage(client, monkeypatch, clock, error):
    monkeypatch.setenv("GENRANK_API_KEY", "test")
    rank = dict(week="2026-12-20", total=1, counts={"eung": 1}, pairs={})
    clouds = dict.fromkeys(app.SKIES, {"2026-12-27T04:00": 7})
    for name, data in [("mentions", rank), ("weather", clouds)]:
        monkeypatch.setattr(app, name, Mock(side_effect=[data, error, data]))
    assert "API 응답" in client.get("/").text
    assert "구름 7%" in client.get("/?mode=stars").text
    clock.at += timedelta(minutes=20)
    for _ in range(2):
        assert "마지막 저장본" in client.get("/").text
        page = client.get("/?mode=stars&night=2026-12-26").text
        assert "예보 갱신이 지연" in page and "구름 7%" in page
    assert app.mentions.call_count == app.weather.call_count == 2
    clock.at += timedelta(minutes=5)
    assert "API 응답" in client.get("/").text
    assert "예보 갱신이 지연" not in client.get("/?mode=stars&night=2026-12-26").text
    assert app.mentions.call_count == app.weather.call_count == 3


def test_no_auth_redirect(monkeypatch):
    headers = HTTPMessage()
    headers["Location"] = "https://other.example/"
    response = addinfourl(BytesIO(), headers, "https://api.example/", 302)
    response.msg = "Found"
    send = Mock(return_value=response)
    monkeypatch.setattr(HTTPSHandler, "https_open", send)
    with pytest.raises(HTTPError) as error:
        app.fetch("https://api.example/", {"Authorization": "Bearer demo"})
    assert error.value.code == 302 and send.call_count == 1


@pytest.mark.parametrize("code,delay,wait", [
    (429, "1200", 1200), (503, "23", 23), (503, "bad", 300),
    (429, "0", 300), (429, "9999999999", 31 * 86400),
    (503, "Sat, 26 Dec 2026 15:10:00 GMT", 1200),
    (401, "", 600), (404, "", 600), (302, "", 600),
])
def test_retry_after(client, monkeypatch, clock, code, delay, wait):
    monkeypatch.setenv("GENRANK_API_KEY", "test")
    fetch = Mock(side_effect=HTTPError("x", code, "busy", {"Retry-After": delay}, None))
    monkeypatch.setattr(app, "fetch", fetch)
    client.get("/")
    clock.at += timedelta(seconds=wait - 1)
    assert "API 갱신 실패" in client.get("/").text and fetch.call_count == 1
    clock.at += timedelta(seconds=1)
    client.get("/")
    assert fetch.call_count == 2
    clock.at += timedelta(seconds=3599)
    client.get("/")
    assert fetch.call_count == 2


def test_invalid_then_partial_rank(client, monkeypatch, clock):
    monkeypatch.setenv("GENRANK_API_KEY", "test")
    payload = dict(question=dict(slug=app.QUESTION, status="active"), week_start="2026-12-20",
                   entities=[dict(id=1, name="남산서울타워"), dict(id=2, name="응봉산")],
                   responses=[dict(status="ok", week_start="2026-12-20",
                                   entities=[dict(id=i, role="answer") for i in (1, 2)])])
    fetch = Mock(side_effect=[dict(payload, responses=[]), payload])
    monkeypatch.setattr(app, "fetch", fetch)
    assert "API 갱신 실패" in client.get("/").text
    clock.at += timedelta(minutes=9)
    assert "API 갱신 실패" in client.get("/").text and fetch.call_count == 1
    clock.at += timedelta(minutes=1)
    home = client.get("/").text
    assert "응봉산 언급 1건" in home and "N서울타워 집계 불가" in home
    page = client.get("/?from=spot&pick=eung").text
    assert "집계 불가" in page and "언급 0건" not in page and "동시 언급" not in page
    assert fetch.call_count == 2


def test_separate_park_and_wall(client, monkeypatch):
    monkeypatch.setenv("GENRANK_API_KEY", "test")
    tower, wall = app.PLACES["tower"][2], app.PLACES["wall"][2]
    payload = dict(question=dict(slug=app.QUESTION, status="active"), week_start="2026-12-20",
                   entities=[dict(id=tower, name="새 이름", slug="tower-v2"),
                             dict(id=wall, name="서울 낙산공원 성곽길", slug="wall-v2"),
                             dict(id="park", name="낙산공원")],
                   responses=[dict(status="ok", week_start="2026-12-20",
                                   entities=[dict(id=i, role="answer") for i in (tower, "park")])])
    monkeypatch.setattr(app, "fetch", Mock(return_value=payload))
    page = client.get("/").text
    assert "/e/tower-v2" in page and "/e/wall-v2" in page
    assert "N서울타워 언급 1건" in page and "성곽길 언급 0건 · 두 곳 동시 언급 0건" in page
    assert "4주간" in page and "한 주 동안" in page and "낙산공원(2위)" in page


def test_pair_order_and_shared_pages(client, monkeypatch):
    monkeypatch.setenv("GENRANK_API_KEY", "test")
    monkeypatch.setattr(app, "mentions", lambda: dict(
        week="2026-12-20", total=6, counts=dict(tower=3, eung=3, wall=2, ddp=2),
        pairs={("tower","eung"):0, ("tower","wall"):1, ("ddp","wall"):2}))
    city = client.get("/").text
    assert city.index("<h3>낙산공원 성곽길</h3>") < city.index("<h3>응봉산 팔각정</h3>")
    assert "두 곳 동시 언급 0건" in city
    reverse = client.get("/?from=spot&pick=wall").text
    assert "낙산공원 성곽길에서 보이는 곳 · 밤자리" in reverse
    assert reverse.index("<h3>DDP</h3>") < reverse.index("<h3>N서울타워</h3>")
    assert "해변에 서세요" in client.get("/?pick=bridge").text
    monkeypatch.setattr(app, "weather", lambda: {})
    for mode in ("city", "stars", "fire"):
        page = client.get("/?mode=" + mode, base_url="https://example.org").text
        assert f'property="og:image" content="https://example.org/static/{mode}.jpg"' in page
        assert client.get(f"/static/{mode}.jpg").mimetype == "image/jpeg"


def test_plan_and_place_links(client, monkeypatch):
    monkeypatch.setenv("GENRANK_API_KEY", "test")
    rows = [("A", {"tower", "eung"}), ("B", {"wall"})]
    data = dict(week=date(2026, 12, 20), total=2, rows=rows,
                counts=dict(tower=1, eung=1, wall=1),
                pairs={("tower", "eung"): 1, ("tower", "wall"): 0})
    monkeypatch.setattr(app, "mentions", lambda: data)
    page = client.get("/place/tower").text
    assert "성곽길은 0건이고 낙산공원은 집계할 수 없어요" in page and "낙산공원 성곽길 주변" in page
    assert "AI 답변 2건 대조하기" in page and '<td class="found">언급</td>' in page
    assert 'data-url="/place/tower?view=wall"' in page
    assert "/place/tower?view=eung#plan" in page and "genrank.com/ko-kr/e/" in page
    other = client.get("/place/tower?view=eung").text
    assert "응봉산 팔각정 주변" in other and "두 장소를 함께 꼽은 답변은 0건" not in other
    assert 'rel="canonical" href="http://localhost/place/tower"' in other
    assert client.get("/place/tower?view=beach").status_code == 404
    assert client.get("/place/missing").status_code == 404
    for key in app.PLACES:
        assert f'rel="canonical" href="http://localhost/place/{key}"' in client.get("/place/" + key).text
    monkeypatch.setattr(app, "weather", lambda: {})
    assert "관측 조건 비교" in client.get("/stars").text
    assert "불꽃축제 일정" in client.get("/fireworks").text
    data["counts"]["wall"] = 0
    assert "성곽길은 0건" not in client.get("/").text
    data["counts"].update(wall=1, tower=0)
    assert "성곽길은 0건" not in client.get("/").text


def test_city_forecast_midnight_and_failure(monkeypatch, clock):
    app.cache.clear()
    mock = Mock(side_effect=[{"wall": {"2026-12-26T21:00": 1, "2026-12-26T23:00": 9,
                                       "2026-12-27T20:00": 0}}, OSError()])
    monkeypatch.setattr(app, "weather", mock)
    days, updated, failed = app.forecast(clock.at, "wall")
    assert not failed and updated == clock.at
    assert days[0][1] == [None]*5 and days[0][2] is None and days[1][2] == 0
    clock.at += timedelta(minutes=20)
    days, original, failed = app.forecast(clock.at, "wall")
    assert failed and original == updated and days[0][2] == 0 and days[1][2] is None


def test_park_comparison(client, monkeypatch):
    monkeypatch.setenv("GENRANK_API_KEY", "test")
    park = "eff253fb-28cd-4c22-8bb1-2162b92d28ae"
    tower, wall, ddp = (app.PLACES[k][2] for k in ("tower", "wall", "ddp"))
    rows = [(tower, park, ddp), (tower, park), (wall,)]
    payload = dict(question=dict(slug=app.QUESTION, status="active"), week_start="2026-12-20",
                   entities=[dict(id=park, name="새 공원명"), dict(id=tower, name="타워", slug="../bad")],
                   responses=[dict(status="ok", week_start="2026-12-20",
                                   entities=[dict(id=i, role="answer") for i in row]) for row in rows])
    monkeypatch.setattr(app, "fetch", Mock(return_value=payload))
    for path in ("/", "/place/wall?view=tower", "/place/tower"):
        page = client.get(path).text
        assert "N서울타워 언급 2건" in page and "../bad" not in page
        assert "타워나 DDP를 꼽은 답변 2건" in page and "낙산공원은 2건, <strong>성곽길은 0건" in page
        assert "낙산공원은 2건, 별도 항목인 성곽길은 0건" in page
        assert "<th>N서울타워</th><th>DDP</th><th>낙산공원</th><th>성곽길</th>" in page.replace("<wbr>", "")
        assert '<td class="found">언급</td><td class="found">언급</td><td>없음</td>' in page
        assert '<td>없음</td><td>없음</td><td class="found">언급</td>' in page
    for path in ("/place/ddp", "/place/wall?view=ddp"):
        assert "낙산공원은 1건, 별도 항목인 성곽길은 0건" in client.get(path).text


    payload["responses"][0]["entities"].append(dict(id=wall, role="answer"))
    app.cache.clear()
    assert "낙산공원은 2건, <strong>성곽길은 1건" in client.get("/place/tower?view=wall").text
    assert "타워나 DDP" not in client.get("/place/tower?view=eung").text
    payload["responses"][0]["entities"].pop()
    payload["responses"].pop()
    payload["entities"].append(dict(id=wall, name="성곽길"))
    app.cache.clear()
    assert "타워나 DDP" not in client.get("/place/tower?view=wall").text


def test_forecast_display(clock, monkeypatch):
    app.cache.clear()
    monkeypatch.delenv("GENRANK_API_KEY", raising=False)
    client = app.app.test_client()
    mock = Mock(side_effect=[{"eung": {"2026-12-26T23:00": 9, "2026-12-27T19:00": 80,
                                       "2026-12-27T20:00": 0}}, OSError(), OSError()])
    monkeypatch.setattr(app, "weather", mock)
    page = client.get("/").text
    assert '오늘</th>\n' + '<td>·</td>' * 5 in page
    assert '내일</th>\n<td>80%</td><td class="least">0%</td>' in page
    assert "12.26 23:50 조회" in page
    clock.at += timedelta(minutes=20)
    page = client.get("/").text
    assert "12.26 23:50 조회" in page and "구름 예보 갱신 실패 · 마지막 저장본" in page
    app.cache.clear()
    page = client.get("/").text
    assert "구름 예보 갱신 실패 · 비교 보류" in page
    assert "<h2>지금은 시간을 고를 수 없어요</h2>" in page and 'href="">다시 조회</a>' in page


def test_previous_week_independent_cache(client, monkeypatch, clock):
    monkeypatch.setenv("GENRANK_API_KEY", "test")
    def week(start, together):
        items = [dict(id=app.PLACES[k][2], role="answer") for k in ("tower", "wall")]
        return dict(question=dict(slug=app.QUESTION, status="active"), week_start=start,
                    methodology_version="7.1", entities=[], cells_4w={"from_week":"2026-11-29"},
                    responses=[dict(status="ok",week_start=start,entities=row)
                               for row in ([items] if together else [[e] for e in items])])
    live, old = week("2026-12-20", False), week("2026-12-13", True)
    live["responses"][0]["entities"].append(dict(id="eff253fb-28cd-4c22-8bb1-2162b92d28ae", role="answer"))
    fetch = Mock(side_effect=[live, old, live, TimeoutError(), TimeoutError(),
                              live, live, live, OSError(), live, dict(old, methodology_version="6.9")])
    monkeypatch.setattr(app, "fetch", fetch)
    for path in ("/", "/place/wall?view=tower"):
        page = client.get(path).text
        chart = page.split('class="weekly"')[1].split("</section>")[0]
        assert "지난주 같은 기준으로 고른 곳" not in page
        assert chart.index("12.13 주간 1건") < chart.index("12.20 주간 2건")
        assert 'width:100.0%"></i><i style="width:0.0%' in chart
        assert "1건 → 0건" in chart and "낙산공원 동시 언급" in chart and "N서울타워 1건" in chart
    assert fetch.call_count == 2 and fetch.call_args.args[0].endswith("&week=2026-12-13")
    for calls in (4, 5):
        clock.at += timedelta(days=1)
        page = client.get("/").text
        assert "1건 → 0건" in page and "주간 자료 갱신 실패 · 마지막 저장본" in page
        assert ("2026-12-20 주간 · AI 답변 2건 · 마지막 저장본" in page) == (calls == 5)
        assert "지난주 동시 언급은 1건 중 1건이에요. (마지막 저장본)" in page
        assert fetch.call_count == calls
    for _ in range(3):
        app.cache.clear()
        page = client.get("/").text
        assert "지난주 비교 보류" in page and "AI 답변 2건 대조하기" in page


def test_future_plan_slots(monkeypatch, clock):
    app.cache.clear()
    monkeypatch.delenv("GENRANK_API_KEY", raising=False)
    client = app.app.test_client()
    clouds = {"2026-12-26T23:00": 0, "2026-12-27T20:00": 7, "2026-12-27T21:00": 2,
              "2026-12-27T22:00": 2, "2026-12-27T23:00": 8}
    monkeypatch.setattr(app, "weather", Mock(side_effect=[{"eung": clouds}, OSError()]))
    page = client.get("/").text
    assert 'value="2026-12-27T21" data-cloud="2" selected>내일 21시' in page
    clock.at -= timedelta(hours=1)
    assert 'value="2026-12-26T23" data-cloud="0" selected>오늘 23시' in client.get("/").text
    assert 'value="2026-12-26T23"' not in page and 'value="2026-12-27T19"' not in page
    clock.at += timedelta(minutes=91)
    assert 'id="slot"' not in client.get("/").text
    assert "공유한 시각의 예보를 확인할 수 없어요" in client.get("/?at=2026-12-27T20").text


def test_prior_backoff(client, clock):
    load = Mock(side_effect=[HTTPError("", 404, "", {}, None), TimeoutError()])
    for elapsed, calls in [(0, 1), (599, 1), (1, 2), (3599, 2)]:
        clock.at += timedelta(seconds=elapsed)
        assert app.cached("prior", "week", load, 86400) == (None, True)
        assert load.call_count == calls


def test_forecast_at_half_past(clock, monkeypatch):
    app.cache.clear()
    clock.at = clock.at.replace(hour=20, minute=30)
    monkeypatch.delenv("GENRANK_API_KEY", raising=False)
    monkeypatch.setattr(app, "weather", lambda sites: {"wall": {
        f"2026-12-26T{hour}:00": cloud for hour, cloud in enumerate([21, 32, 46, 73], 20)
    }})
    page = app.app.test_client().get("/place/tower?view=wall").text
    assert '오늘</th>\n<td>·</td><td>·</td><td class="least">32%</td>' in page
    assert 'value="2026-12-26T20"' not in page and 'value="2026-12-26T21" data-cloud="32" selected' in page


def test_night_js_syntax():
    if not shutil.which("acorn"):
        pytest.skip("Install Acorn CLI to check ES2017 syntax")
    subprocess.run(["acorn", "--ecma2017", "--silent", Path(__file__).parent / "static/night.js"], check=True)


@pytest.fixture
def serve(client):
    from urllib.parse import urlsplit

    def serve(route):
        url = urlsplit(route.request.url)
        response = client.get(url.path + "?" + url.query)
        route.fulfill(status=response.status_code, content_type=response.content_type, body=response.data)

    return serve


def test_saved_plan_browser(serve, monkeypatch, clock):
    playwright = pytest.importorskip("playwright.sync_api")
    tomorrow = clock.at.date() + timedelta(days=1)
    values = [1, 8, 11, 50, 90]
    days = [(clock.at.date(), [None]*5, None), (tomorrow, values, 1)]
    monkeypatch.setattr(app, "forecast", lambda *args: (days, clock.at, False))

    with playwright.sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": 390, "height": 844})
            page.set_default_timeout(3000)
            page.route("**/*", serve)
            page.clock.set_fixed_time(clock.at)
            url = "https://example.test/place/tower?view=wall"
            page.add_init_script("""
                Object.defineProperty(navigator,'share',{value:data=>window.shared=data.url});
                delete window.ResizeObserver;
                // Chrome 55 returns an empty href for links in a template document.
                const proto = HTMLAnchorElement.prototype;
                const href = Object.getOwnPropertyDescriptor(proto, "href");
                Object.defineProperty(proto, "href", {
                    ...href, get() { return this.ownerDocument.defaultView ? href.get.call(this) : ""; }
                });
            """)
            page.goto(url)
            page.evaluate("""localStorage.setItem("bamjari.plan",JSON.stringify({id:"tower-eung",time:"2026-12-27T21",cloud:11}))""")
            assert page.inner_text("h1") == "낙산공원 성곽길"
            assert page.locator(".weather button").count() == 5
            assert page.locator(".weather td").all_text_contents() == ["·"]*5 + [f"{v}%" for v in values]
            page.get_by_role("button", name="내일 20시 구름 8%").click()
            assert page.input_value("#slot") == "2026-12-27T20"
            assert page.locator('.weather button[aria-pressed="true"]').inner_text() == "8%"
            page.click("#save")
            assert page.locator("#book a:visible").count() == 2
            link = page.locator("#book a:visible").first
            assert link.get_attribute("data-plan") == "tower-wall"
            assert link.get_attribute("href") == "/place/tower?view=wall&at=2026-12-27T20#time"
            link.click()
            page.wait_for_url(url + "&at=2026-12-27T20#time")
            assert not page.is_visible("#book")
            page.click("#saved")
            page.locator("#book a").first.click()
            assert not page.is_visible("#book")
            values[1] = 33
            page.reload()
            assert page.input_value("#slot") == "2026-12-27T20"
            assert "구름 8% → 현재 예보 33%" in page.inner_text("#change")
            assert "내일 19시(1%)" in page.inner_text("#time")
            page.click("#better")
            assert page.locator('.weather button[aria-pressed="true"]').inner_text() == "1%"
            assert page.input_value("#slot") == "2026-12-27T19"
            page.click("#invite")
            shared = page.evaluate("window.shared")
            assert shared == url + "&at=2026-12-27T19"
            page.goto(shared)
            assert page.input_value("#slot") == "2026-12-27T19"
            assert "링크에서 연 약속" in page.inner_text("#change")
            page.click("#save")
            assert page.locator("#plans section").count() == 3
            page.locator("#plans button").first.click()
            assert page.locator("#plans section").count() == 2
            page.click("#book form button")
            page.goto(url + "&at=bad")
            assert "다른 시간" in page.inner_text("#change")
            page.select_option("#slot", "2026-12-27T22")
            page.select_option("#slot", "2026-12-27T19")
            assert not page.inner_text("#change")
            page.reload()
            page.click("#save")
            assert "저장한 내일 19시" in page.inner_text("#change")
            page.reload()
            assert "저장한 내일 19시" in page.inner_text("#change")
            page.click("#saved")
            page.locator("#plans button").first.click()
            page.goto(url)
            assert page.input_value("#slot") == "2026-12-27T20"
            page.select_option("#slot", "2026-12-27T22")
            assert page.inner_text("#save") == "시간 저장" and not page.inner_text("#change")
            page.goto("https://example.test/stars")
            page.go_back()
            assert page.input_value("#slot") == "2026-12-27T22"
            assert page.inner_text("#save") == "시간 저장" and not page.inner_text("#change")
            page.evaluate("""() => {
                const plans = JSON.parse(localStorage.getItem("bamjari.plan"));
                plans.unshift({...plans[0],time:"2026-12-26T19"});
                localStorage.setItem("bamjari.plan", JSON.stringify(plans));
                dispatchEvent(new StorageEvent("storage", {key:"bamjari.plan"}));
            }""")
            assert page.locator("#plans section").count() == 3
            page.goto(url)
            assert page.input_value("#slot") == "2026-12-27T20"
            page.clock.set_fixed_time(clock.at + timedelta(hours=20))
            page.select_option("#slot", "2026-12-27T21")
            assert page.is_hidden("#better")
            page.clock.set_fixed_time(clock.at + timedelta(days=1))
            page.click("#save")
            assert "지난 시각" in page.inner_text("#change")
            assert page.evaluate("JSON.parse(localStorage.getItem('bamjari.plan'))[0].cloud") == 8
            page.evaluate("""localStorage.setItem("bamjari.plan", JSON.stringify(
                [JSON.parse(localStorage.getItem("bamjari.plan"))[0]]))""")
            page.reload()
            assert "다른 시간" in page.inner_text("#change")
            page.click("#saved")
            page.click("#plans button")
            assert not page.inner_text("#change")
        finally:
            browser.close()


def test_two_photographers(serve, monkeypatch, clock):
    playwright = pytest.importorskip("playwright.sync_api")
    tomorrow = clock.at.date() + timedelta(days=1)
    days = [(clock.at.date(), [None]*5, None), (tomorrow, [0, 30, 5, 5, None], 0)]
    monkeypatch.setattr(app, "forecast", lambda *args: (days, clock.at, False))

    url = "https://example.test/place/tower?view=wall"
    with playwright.sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            a, b = browser.new_page(), browser.new_page()
            for page in (a, b):
                page.set_default_timeout(3000)
                page.route("**/*", serve)
                page.clock.set_fixed_time(clock.at)
                page.add_init_script("Object.defineProperty(navigator,'share',{value:data=>window.shared=data.url})")
            a.goto(url)
            a.click("#together")
            assert a.is_disabled("#send")
            for h in [22, 20, 21]:
                a.click(f'.hours button[value$="T{h}"]')
            a.click("#send")
            invite = a.evaluate("window.shared")
            assert invite == url + "#free=2026-12-27T20,2026-12-27T21,2026-12-27T22"
            b.goto(invite)
            assert b.locator(".hours .friend").count() == 3 and b.is_hidden("#single")
            b.click('.hours button[value$="T19"]')
            assert "겹치는 시간이 없어요" in b.inner_text("#match") and b.is_hidden("#keep")
            assert b.inner_text("#send") == "내 시간 제안하기"
            b.click("#send")
            assert b.evaluate("window.shared") == url + "#free=2026-12-27T19"
            for h in [20, 22, 21]:
                b.click(f'.hours button[value$="T{h}"]')
            assert "3개 중 추천 · 내일 21시 · 구름 5%" in b.inner_text("#match")
            b.click("#send")
            reply = b.evaluate("window.shared")
            assert reply == url + "&at=2026-12-27T21"
            a.goto(reply)
            assert a.input_value("#slot") == "2026-12-27T21"
            b.click("#keep")
            assert b.is_visible("#book") and "2026-12-27 21시" in b.inner_text("#plans")
            assert not a.evaluate("localStorage.getItem('bamjari.plan')")
            b.goto(url + "#free=bad,2026-12-26T19,2026-12-27T23")
            b.wait_for_selector("#pair")
            assert b.is_hidden("#book") and b.is_disabled("#send") and "지났거나" in b.inner_text("#match")
            b.goto(invite)
            b.click('.hours button[value$="T20"]')
            b.clock.set_fixed_time(clock.at + timedelta(hours=21))
            b.click("#send")
            assert b.is_disabled("#send") and b.is_hidden("#keep")
        finally:
            browser.close()


@pytest.fixture
def offer_page(serve, clock, monkeypatch):
    playwright = pytest.importorskip("playwright.sync_api")
    clock.at = clock.at.replace(hour=18)
    days = [(clock.at.date() + timedelta(days=i), [1, 8, 11, 50, 90], 1) for i in (0, 1)]
    monkeypatch.setattr(app, "forecast", lambda *args: (days, clock.at, False))

    with playwright.sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            page = browser.new_page()
            page.set_default_timeout(3000)
            page.route("**/*", serve)
            page.clock.set_fixed_time(clock.at.replace(year=2024))
            page.add_init_script("Object.defineProperty(navigator,'share',{value:data=>window.shared=data.url})")
            yield page, "https://example.test/place/tower?view=wall"
        finally:
            browser.close()


def test_offer_navigation(offer_page):
    p, url = offer_page
    p.goto(url)
    assert p.inner_text("#together") == "둘이 시간 맞추기"
    p.click("#together")
    assert p.inner_text("#together") == "한 시간만 고르기"
    hours = p.locator(".hours button")
    for button in hours.all():
        button.click()
    p.focus(".skip")
    p.keyboard.press("Enter")
    p.wait_for_url(url + "#main")
    assert p.is_visible("#pair") and p.inner_text("#send") == "가능한 시간 보내기"
    assert "친구 가능" not in hours.first.get_attribute("aria-label")
    p.click("#share")
    invite = p.evaluate("window.shared")
    assert invite == url + "#free=" + ",".join(b.get_attribute("value") for b in hours.all())
    assert len(invite) - len(url) == 145
    p.goto(invite)
    p.wait_for_selector(".friend")
    assert p.locator(".hours .friend").count() == 10
    assert hours.first.get_attribute("aria-label") == "2026-12-26 19시 구름 1% 친구 가능"
    hours.first.click()
    for anchor in ("#plan", "#time", "#main"):
        p.goto(url + anchor)
        assert p.is_visible("#pair") and p.get_attribute("#keep", "value") == "2026-12-26T19"
    p.goto(invite)
    assert p.inner_text("#send") == "이 시간으로 답장"
    assert p.locator('.hours [aria-pressed="true"].friend').count() == 1
    p.click('.weather button[value="2026-12-26T21"]')
    assert p.is_hidden("#pair") and p.input_value("#slot") == "2026-12-26T21"
    p.click("#save")
    p.click("#book form button")
    p.click("#together")
    p.click("#saved")
    p.locator("#plans a").evaluate("a=>a.addEventListener('click',e=>e.preventDefault())")
    p.click("#plans a")
    assert p.is_hidden("#pair") and p.input_value("#slot") == "2026-12-26T21"


def test_offer_retry(offer_page, monkeypatch):
    p, url = offer_page
    invite = url + "#free=2026-12-26T19,2026-12-26T20"
    with monkeypatch.context() as offline:
        offline.setattr(app, "forecast", lambda *args: ([], None, True))
        p.goto(invite)
        assert "친구" in p.inner_text("#time")
        p.goto(url + "#main")
    with p.expect_navigation():
        p.click("text=다시 조회")
    assert p.url == invite and p.is_visible("#pair") and p.locator(".friend").count() == 2


@pytest.mark.parametrize("action", ["#send", "#keep"])
def test_offer_reconfirm(offer_page, clock, action):
    p, url = offer_page
    p.goto(url + "#free=2026-12-26T19,2026-12-26T20")
    for h in (19, 20):
        p.click(f'.hours button[value="2026-12-26T{h}"]')
    assert p.get_attribute("#keep", "value") == "2026-12-26T19"
    p.clock.set_fixed_time(clock.at.replace(year=2024, hour=19, minute=0))
    p.click(action)
    assert p.is_visible("#pair") and p.get_attribute("#keep", "value") == "2026-12-26T20"
    assert not p.evaluate("window.shared || localStorage.getItem('bamjari.plan')")
    p.click(action)
    if action == "#send":
        assert p.evaluate("window.shared") == url + "&at=2026-12-26T20"
    else:
        assert p.is_visible("#book") and "2026-12-26 20시" in p.inner_text("#plans")


def rank_week(*rows, day="2026-12-27", known=()):
    return dict(question=dict(slug=app.QUESTION, status="active"), week_start=day,
                entities=[dict(id=app.PLACES[k][2]) for k in known],
                responses=[dict(status="ok", week_start=day,
                                entities=[dict(id=app.PLACES[k][2], role="answer") for k in row.split()])
                           for row in rows])


def test_home_finds_separate_mentions_across_cities(client, monkeypatch):
    monkeypatch.setenv("GENRANK_API_KEY", "test")
    def show(*rows, path="/", known=()):
        app.cache.clear()
        monkeypatch.setattr(app, "fetch", Mock(return_value=rank_week(*rows, known=known)))
        return client.get(path).text

    rows = ("bridge tower", "beach beach", "tower bridge", "beach")
    home = show(*rows)
    assert 'data-url="/place/bridge?view=beach"' in home
    assert '광안대교, 어디서 찍을까요?' in home
    assert '함께 나온 답변은 0건' in home and '광안리 해수욕장 2건' in home
    assert home.index('AI 답변 4건 대조하기') < home.index('무엇을 찍을까요?')
    for path in ("/place/tower", "/?pick=tower", "/?view=wall"):
        page = show(*rows, path=path)
        assert 'data-scene="tower"' in page and '함께 나온 답변은 0건' not in page
    assert "이 조합만" not in home
    full = show("bridge tower", "beach", "tower wall eung ddp")
    assert "서울·부산 4쌍 중 이 조합만" in full
    assert 'data-spot="beach"' in show(*rows, "eung")
    assert 'data-spot="eung"' in show(*rows, "eung", "bridge beach")
    assert 'data-spot="wall"' in show("ddp", "wall")
    for page in (show("tower", "bridge"), show("bridge beach", "tower eung")):
        assert '함께 나온 답변은 0건' not in page and '따로 나온 조합을 찾지 못했어요' in page

    assert 'data-spot="eung"' in show(*rows, path="/?from=spot")
    assert "두 장소의 언급 수를 비교할 수 없어요" in show("tower")
    assert "응봉산 팔각정 언급은 0건이에요" in show("tower", known=["eung"])
    assert "N서울타워 언급은 0건이에요" in show("eung", known=["tower"])
    assert "두 곳 모두 답변에 없어요" in show("ddp", known=["tower", "eung"])

    # 언급 합계가 같으면 등록 순서, 다르면 촬영지 단독 건수가 아닌 합계로 고른다.
    tied = ("tower bridge", "tower beach", "beach", "eung", "wall ddp")
    assert 'data-spot="eung"' in show(*tied)
    assert "이 조합만" not in show(*tied)
    assert 'data-spot="eung"' in show(*tied, "tower wall")
    assert 'data-spot="beach"' in show("bridge eung", "bridge eung", "bridge", "tower beach wall ddp")
    other = show(*tied, path="/place/ddp?view=wall")
    assert "두 장소가 함께 나온 답변 1건" in other and "따로 나온 조합을 찾지 못했어요" not in other


def test_weekly_pick_follows_responses(client, monkeypatch):
    monkeypatch.setenv("GENRANK_API_KEY", "test")
    old = rank_week("tower bridge beach", "tower", "tower ddp", "wall", "wall", "eung", day="2026-12-20")
    new = rank_week("tower wall bridge", "beach", "tower wall eung beach", "ddp wall", "")
    new["cells_4w"] = True
    monkeypatch.setattr(app, "fetch", Mock(side_effect=[new, old]))
    page = client.get("/").text
    assert "<h1>광안리해수욕장</h1>" in page and "따로 3건, 함께 나온 답변은 0건" in page
    assert "지난주 동시 언급은 6건 중 1건이에요." in page
    assert "N서울타워 촬영지 · 낙산공원 성곽길" in page
    assert "2026-12-20 주간 답변 6건 중 N서울타워 3건, 성곽길 2건, 함께 언급 0건" in page


def test_invite_with_evidence(offer_page, monkeypatch):
    p, _ = offer_page
    url = "https://example.test/place/bridge?view=beach"
    monkeypatch.setenv("GENRANK_API_KEY", "test")
    monkeypatch.setattr(app, "fetch", Mock(return_value=rank_week(
        "tower wall bridge", "beach", "tower wall eung beach", "ddp wall", "")))
    p.set_viewport_size({"width": 360, "height": 560})
    p.goto(url)
    assert p.locator(".finding + .planner").count() == 1
    assert p.locator(".matrix .line span").all_text_contents() == ["●––––", "–●●––"]
    rows = p.locator(".compare tbody tr")
    assert rows.locator("td:last-child").all_text_contents() == ["1건", "2건", "1건", "0건"]
    assert [a.get_attribute("href") for a in rows.locator("a").all()] == [
        "/place/tower?view=eung#plan", "/place/tower?view=wall#plan",
        "/place/ddp?view=wall#plan", "/place/bridge?view=beach#plan"]
    assert p.locator(".compare .selected a").all_text_contents() == ["광안리 해수욕장 2건 ↗"]
    invite = url + "#free=2026-12-26T19,2026-12-26T20"
    p.goto(invite)
    p.wait_for_selector(".friend")
    assert p.locator(".planner + .finding").count() == 1
    assert p.locator(".hours .friend").count() == 2
    assert p.evaluate("document.querySelector('#time').getBoundingClientRect().top >= 0")
    assert p.evaluate("document.querySelector('#send').getBoundingClientRect().bottom <= innerHeight + 1")
    p.reload()
    assert p.locator(".planner + .finding").count() == 1
    p.goto(url + "&at=2026-12-26T20")
    assert p.locator(".planner + .finding").count() == 1
    assert p.input_value("#slot") == "2026-12-26T20"

    app.cache.clear()
    monkeypatch.setattr(app, "fetch", Mock(return_value=rank_week("bridge", "")))
    monkeypatch.setattr(app, "forecast", lambda *args: ([], None, True))
    p.goto(url)
    assert p.locator(".matrix .line span").all_text_contents() == ["●–", "??"]
    p.goto(invite)
    p.wait_for_function("document.querySelector('#retry-hint').textContent.includes('친구')")
    assert p.locator(".planner + .finding").count() == 1
