from datetime import date, datetime, timedelta
from email.utils import parsedate_to_datetime
from http.client import HTTPException
import json
import math
import os
import re
from threading import Lock
from time import monotonic
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen
from zoneinfo import ZoneInfo

import ephem
from flask import Flask, abort, render_template, request

from data import CITY_SITES, EVENTS, PLACES, QUESTION, SKIES, SOURCE, VIEWS

app = Flask(__name__)
KST = ZoneInfo("Asia/Seoul")
cache = {}
locks = {"city": Lock(), "weather": Lock(), "rank": Lock(), "prior": Lock()}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(url, headers=None):
    open_url = build_opener(NoRedirect).open if headers else urlopen
    with open_url(Request(url, headers=headers or {}), timeout=5) as response:
        return json.load(response)


def retry_delay(exc, name):
    code = exc.code if isinstance(exc, HTTPError) else None
    if code in (429, 503):
        delay = str((exc.headers or {}).get("Retry-After", "")).strip()
        try:
            if delay.isascii() and delay.isdigit():
                seconds = int(delay)
            else:
                seconds = (parsedate_to_datetime(delay) - datetime.now(KST)).total_seconds()
            if seconds > 0:
                return min(seconds, 31 * 86400)
        except (ValueError, TypeError, OverflowError):
            pass
    if name in ("rank", "prior") and (not isinstance(exc, (OSError, HTTPException))
                           or (code and 300 <= code < 500 and code not in (408, 429))):
        now = datetime.now(KST)
        midnight = datetime.combine(now.date() + timedelta(days=1), datetime.min.time(), KST)
        return (midnight - now).total_seconds()
    return 300


def cached(name, key, loader, ttl):
    with locks[name]:
        old_key, until, value, failed = cache.get(name, (None, 0, None, False))
        if until <= monotonic() or (key != old_key and not failed):
            try:
                value = loader()
                failed = False
            except (OSError, HTTPException, ValueError, TypeError, KeyError, AttributeError, IndexError) as exc:
                ttl = retry_delay(exc, name)
                if failed and name in ("rank", "prior"):
                    ttl = max(ttl, 3600)
                failed = True
            cache[name] = (key, monotonic() + ttl, value, failed)
        return value, failed


def mentions(requested=None):
    url = f"https://www.genrank.com/api/v2/questions/{QUESTION}/results?language=ko"
    if requested:
        url += f"&week={requested}"
    data = fetch(url, {"Authorization": "Bearer " + os.environ["GENRANK_API_KEY"]})
    if data["question"]["slug"] != QUESTION or data["question"]["status"] != "active":
        raise ValueError("question")
    week = date.fromisoformat(data["week_start"])
    if requested and week != requested:
        raise ValueError("wrong week")
    ids = {uid: key for key, (_, _, uid) in PLACES.items()}
    names = {name.replace(" ", "").casefold(): key for key, (name, _, _) in PLACES.items()}
    # 낙산공원은 성곽길과 비교할 별도 항목이며 촬영지 목록에는 넣지 않는다.
    ids["eff253fb-28cd-4c22-8bb1-2162b92d28ae"] = "park"
    names["낙산공원"] = "park"
    entities = {e["id"]: ids.get(e["id"]) or names.get(e["name"].replace(" ", "").casefold())
                for e in data["entities"]}
    slugs = {entities[e["id"]]: e["slug"] for e in data["entities"]
             if entities[e["id"]] and isinstance(e.get("slug"), str) and re.fullmatch(r"[\w-]+", e["slug"])}
    models = {m["model_id"]: m["name"] for m in data.get("models", [])}
    labels = []
    answers = []
    for r in data["responses"]:
        if r["status"] == "ok" and r["week_start"] == data["week_start"]:
            labels.append(models.get(r.get("model_id"), f"답변 {len(labels)+1}"))
            answers.append({entities.get(e["id"], ids.get(e["id"])) for e in r["entities"]
                            if e["role"] == "answer"} - {None})
    if not any(answers):
        raise ValueError("no usable results")
    matched = set(entities.values()).union(*answers) - {None}
    major = (data.get("methodology_version") or "").split(".")[0]
    return dict(week=week, major=major, history=bool(data.get("cells_4w")), slugs=slugs, total=len(answers), rows=list(zip(labels, answers)),
                counts={k: sum(k in a for a in answers) for k in matched},
                pairs={(t, v): sum(t in a and v in a for a in answers)
                       for v, spot in {**VIEWS, "park": VIEWS["wall"]}.items()
                       for t in spot["targets"] if t in matched and v in matched})


def weather(sites=SKIES):
    latitudes, longitudes = zip(*(site["coords"] for site in sites.values()))
    qs = urlencode(dict(latitude=",".join(map(str,latitudes)), longitude=",".join(map(str,longitudes)),
                        hourly="cloud_cover", timezone="Asia/Seoul", forecast_days=5))
    result = fetch("https://api.open-meteo.com/v1/forecast?" + qs)
    out = {}
    for key, row in zip(sites, result, strict=True):
        lat, lon = sites[key]["coords"]
        if abs(row["latitude"] - lat) > .25 or abs(row["longitude"] - lon) > .25 or row["utc_offset_seconds"] != 32400:
            raise ValueError("location")
        hours = row["hourly"]
        out[key] = {t: round(v) for t, v in zip(hours["time"], hours["cloud_cover"], strict=True)
                    if type(v) in (float, int) and 0 <= v <= 100}
    return out


def observe(coords, night, clouds, now):
    observer = ephem.Observer()
    observer.lat, observer.lon = map(str, coords)
    observer.pressure = 0
    center = ephem.FixedBody()
    center._ra, center._dec = ephem.hours("17:45:40"), ephem.degrees("-29:00:28")
    center._epoch = ephem.J2000
    hours = []
    for offset in range(18, 31):
        local = datetime.combine(night, datetime.min.time(), KST) + timedelta(hours=offset)
        if local < now:
            continue
        observer.date = local.astimezone(ZoneInfo("UTC")).replace(tzinfo=None)
        if math.degrees(ephem.Sun(observer).alt) > -18:
            continue
        moon = ephem.Moon(observer)
        center.compute(observer)
        cloud = clouds.get(local.strftime("%Y-%m-%dT%H:00"))
        moon_up = moon.alt > 0
        phase = round(moon.phase)
        hours.append(dict(at=local, cloud=cloud, moon_up=moon_up, phase=phase,
                          core=math.degrees(center.alt) >= 10,
                          cost=None if cloud is None else cloud + (phase / 2 if moon_up else 0)))
    return hours


def status(event, now):
    start = datetime.fromisoformat(event["start"]).replace(tzinfo=KST)
    end = start + timedelta(minutes=event["minutes"])
    return start, end, "예정" if now < start else "진행 시간대" if now < end else "종료"


def forecast(now, spot):
    clouds, stale = cached("city", now.date(), lambda: (now, weather(CITY_SITES)), 1800)
    if not clouds:
        return [], None, True
    updated, sites = clouds
    days = []
    for offset in range(2):
        day = now.date() + timedelta(days=offset)
        values = [sites[spot].get(f"{day}T{hour}:00") if offset or hour > now.hour else None
                  for hour in range(19, 24)]
        days.append((day, values, min((x for x in values if x is not None), default=None)))
    return days, updated, stale


@app.get("/stars", defaults={"section": "stars"})
@app.get("/fireworks", defaults={"section": "fire"})
@app.get("/place/<place>", endpoint="place")
@app.get("/")
def index(place=None, section=None):
    now = datetime.now(KST)
    mode = "city" if place else section or request.args.get("mode", "city")
    ctx = dict(mode=mode, places=PLACES, views=VIEWS, source=SOURCE, now=now)
    if mode == "city":
        reverse = place in VIEWS if place else request.args.get("from") == "spot"
        options = list(VIEWS) if reverse else ["tower", "bridge", "ddp"]
        focus = place or request.args.get("pick", options[0])
        if focus not in options:
            abort(404)
        data, failed = None, False
        if os.getenv("GENRANK_API_KEY"):
            sunday = now.date() - timedelta(days=(now.weekday()+1) % 7)
            data, failed = cached("rank", sunday, mentions, 86400)
        prior = None
        prior_stale = failed
        if data and data.get("history"):
            last = data["week"] - timedelta(days=7)
            if failed:
                # 순위 요청의 재시도 대기 중에는 추가 요청 없이 저장본만 쓴다.
                with locks["prior"]:
                    if "prior" in cache:
                        prior = cache["prior"][2]
            else:
                prior, prior_stale = cached("prior", last, lambda: mentions(last), 86400)
            if not prior or prior["week"] != last or prior["major"] != data["major"]:
                prior = None
        home = not place and not reverse and "pick" not in request.args and "view" not in request.args
        candidates = [(t, v) for v, spot in VIEWS.items() for t in spot["targets"]]

        def discoveries(week):
            if not week:
                return []
            counts = week["counts"]
            eligible = [(t, v) for t, v in candidates
                        if counts.get(t) and counts.get(v) and week["pairs"].get((t, v)) == 0]
            return sorted(eligible, key=lambda pair: counts[pair[0]] + counts[pair[1]], reverse=True)

        separate = discoveries(data)
        if home and separate:
            focus = separate[0][0]
        choices = VIEWS[focus]["targets"] if reverse else [v for t, v in candidates if t == focus]
        if data:
            def relevance(k):
                pair = (k, focus) if reverse else (focus, k)
                return data["pairs"].get(pair, -1), data["counts"].get(k, -1)
            choices = sorted(choices, key=relevance, reverse=True)
        gaps = [t if reverse else v for t, v in separate if (v if reverse else t) == focus]
        feature = request.args.get("view", (gaps or choices)[0])
        if feature not in choices:
            abort(404)
        spot = focus if reverse else feature
        # 두 명소를 모두 꼽은 답변도 분모에서 한 번만 센다.
        route = None
        if spot == "wall" and data and data.get("rows") and all(data["counts"].get(k) for k in ("tower", "ddp", "wall")):
            rows = [items for _, items in data["rows"] if items & {"tower", "ddp"}]
            route = dict(total=len(rows), together=sum("wall" in items for items in rows),
                         park=sum("park" in items for items in rows) if "park" in data["counts"] else None)
        ctx.update(route=route)
        days, updated, stale = forecast(now, spot)
        slots = [(day, hour, cloud) for day, values, _ in days for hour, cloud in enumerate(values, 19)
                 if cloud is not None and not stale]
        best = min(slots, key=lambda slot: slot[2], default=None)
        unique = len(separate) == 1 and all(pair in data["pairs"] for pair in candidates)
        ctx.update(home=home, candidates=candidates, unique=unique, prior=prior, prior_stale=prior_stale,
                   last_pick=next(iter(discoveries(prior)), None),
                   slots=slots, best=best, feature=feature, spot_id=spot, gap=feature in gaps,
                   days=days, updated=updated, stale=stale)
        previous = request.args.get("previous")
        title = VIEWS[focus]["name"] + "에서 보이는 곳" if reverse else PLACES[focus][0] + " 전망 명소"
        description = " · ".join(PLACES[k][0] if reverse else VIEWS[k]["name"] for k in choices)
        description += " | GenRank.com 야경 추천과 조망 자료를 비교하고 지도에서 촬영 위치를 찾아보세요."
        ctx.update(reverse=reverse, options=options, focus=focus, choices=choices, live=data, failed=failed,
                   swap=previous if previous in choices else feature)
    elif mode == "stars":
        first = now.date()
        nights = [first + timedelta(days=i) for i in range(4)]
        if now.hour < 6:
            nights.insert(0, first - timedelta(days=1))
        try:
            night = date.fromisoformat(request.args.get("night", first.isoformat()))
        except ValueError:
            abort(400)
        if night not in nights:
            ctx["expired"] = night
            night = first
        clouds, failed = cached("weather", now.date(), weather, 1800)
        results = []
        for key, sky in SKIES.items():
            hours = observe(sky["coords"], night, (clouds or {}).get(key, {}), now)
            best = min((h for h in hours if h["cost"] is not None), key=lambda h:h["cost"], default=None)
            results.append(dict(**sky, hours=hours, best=best))
        results.sort(key=lambda r: r["best"]["cost"] if r["best"] else math.inf)
        title = f"{night:%m월 %d일} 별과 은하수 관측 시간"
        description = "영양 반딧불이생태공원과 강릉 안반데기의 시간별 구름, 달빛, 은하 중심 고도를 비교하세요."
        ctx.update(results=results, night=night, nights=nights, failed=failed)
    elif mode == "fire":
        focus = request.args.get("pick", "jumunjin")
        if focus not in EVENTS:
            abort(404)
        times = {k: status(v, now) for k, v in EVENTS.items()}
        event = EVENTS[focus]
        label = "관람 장소" if event["launch"] else "행사 장소"
        ctx.update(events=EVENTS, times=times, focus=focus, event=event, area_label=label)
        title = event["name"]
        start, _, state = times[focus]
        description = f"{start:%Y년 %m월 %d일} · {state} · {label} {' · '.join(event['areas'])}. {event['note']}"
    else:
        abort(404)
    return render_template("index.html", title=title, description=description, **ctx)
