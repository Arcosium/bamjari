"""조망 관계는 출처를 직접 확인한 조합만 등록한다."""
QUESTION = "travel-attractions-best-general-3"
SOURCE = "https://www.genrank.com/ko-kr/q/" + QUESTION
# 2026-12-20 공개판의 이름과 순위. API의 모델별 언급 수와 섞지 않는다.
PLACES = {
    "tower": ("N서울타워", 1, "aba69857-9d44-4e00-bfaf-ca7798e63a50"),
    "bridge": ("광안대교", 3, "6c6d988d-738b-437a-b6c9-d101e40d35ee"),
    "ddp": ("DDP", 7, "a286d3b1-6462-4e1b-bc50-c878b3a99508"),
    "eung": ("응봉산", 6, "697b61fc-eb2f-40fa-92b3-01ccc623f2eb"),
    "wall": ("서울 낙산공원 성곽길", 8, "fe4c88b8-0811-4911-9e49-7512788aad33"),
    "beach": ("광안리 해수욕장", 10, "d8eb599f-0c96-4782-8f5c-ad489b1ace8b"),
}
VIEWS = {
    "eung": dict(name="응봉산 팔각정", region="서울 성동구", targets=["tower"],
                 text="팔각정에서 남산 쪽을 보세요. 강 쪽으로 시선을 돌리면 동호대교와 성수대교가 이어집니다.",
                 via="응봉역에서 걸어서 약 20분", source="https://love.seoul.go.kr/articles/10246"),
    "wall": dict(name="낙산공원 성곽길", region="서울 종로구", targets=["tower", "ddp"],
                 text="흥인지문에서 낙산으로 오르며 성곽 너머를 보세요. 낮은 지붕 사이로 DDP와 남산이 보입니다.",
                 via="흥인지문에서 낙산 정상 방향", source="https://mediahub.seoul.go.kr/archives/2000412"),
    "beach": dict(name="광안리해수욕장", region="부산 수영구", targets=["bridge"],
                  text="백사장에서 바다 쪽을 바라보세요. 광안대교의 양쪽 주탑과 수면에 비친 불빛을 함께 볼 수 있습니다.",
                  via="광안리 해변 산책로", source="https://www.visitbusan.net/archive/dataSearch/view.nm?dataSid=METADATA000928&menuCd=36"),
}
SKIES = {
    "park": dict(name="영양 반딧불이생태공원", coords=(36.83,129.27),
                 light="국제밤하늘보호공원 지정 지역입니다. 관측 시설 이용 시간은 별도로 확인하세요.",
                 source="https://darksky.org/app/uploads/2015/10/Yeongyang-IDSP-2017-Annual-Report.pdf"),
    "hill": dict(name="강릉 안반데기", coords=(37.62,128.74),
                 light="주변 조명이 적은 고랭지 마을입니다. 농지 출입과 차량 불빛에 주의하세요.",
                 source="https://korean.visitkorea.or.kr/detail/rem_detail.do?cotid=fd7da9d5-47f1-4275-b876-b264afcfa032"),
}
EVENTS = {
    "jumunjin": dict(name="주문진 도깨비 불꽃 축제", start="2027-01-01T00:00", minutes=20,
        launch="주문진 도깨비 방파제", areas=["주문진 행사장"],
        note="12월 31일 밤 카운트다운 뒤 약 20분간 진행할 예정입니다. 방파제는 연출 지점입니다. 관람구역은 현장 안내를 따르세요.",
        source="https://www.mcst.go.kr/site/s_culture/festival/festivalView.jsp?pRo=9&pSeq=13573"),
    "busan": dict(name="부산불꽃축제", start="2026-11-07T19:00", minutes=60,
        launch=None, areas=["광안리해수욕장","이기대","해운대 일대"],
        note="부산시 공지에는 세부 발사 지점이 나와 있지 않습니다. 다음 행사 일정과 관람 구역은 새 공지를 확인하세요.",
        source="https://www.busan.go.kr/eng/bsevents/1752782"),
    "seoul": dict(name="서울세계불꽃축제", start="2026-09-05T20:00", minutes=70,
        launch="마포대교와 한강대교 사이 한강 일대", areas=["여의도한강공원","이촌한강공원"],
        note="여의도와 이촌 양쪽에서 열린 행사입니다. 다음 행사 일정과 관람 구역은 새 공지를 확인하세요.",
        source="https://hangang.seoul.go.kr/www/eventMng/detail.do?evntSn=454&mid=538&srchType=list"),
}

# 도심 예보는 관람지 주변의 대표 좌표로 조회한다.
CITY_SITES = {
    "eung": dict(coords=(37.548, 127.029)),
    "wall": dict(coords=(37.580, 127.007)),
    "beach": dict(coords=(35.153, 129.119)),
}
