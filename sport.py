import requests
from datetime import date, timedelta, datetime
from flask import Flask, render_template, request

API_TOKEN = "c1b638ad50854a369b242e5642b2495d"
HEADERS = {"X-Auth-Token": API_TOKEN}

COMPETITIONS = {
    "EPL": "PL",
    "LaLiga": "PD",
    "Serie A": "SA",
    "Bundesliga": "BL1",
    "Ligue 1": "FL1",
    "Champions League": "CL",
    "Europa League": "EL",
    "Conference League": "ECL",
}

TEAM_NAME_KO = {
    "Manchester City FC": "맨체스터 시티",
    "Arsenal FC": "아스널",
    "Liverpool FC": "리버풀",
    "Chelsea FC": "첼시",
    "Tottenham Hotspur FC": "토트넘",
    "Newcastle United FC": "뉴캐슬",
    "Manchester United FC": "맨체스터 유나이티드",
    "Aston Villa FC": "아스톤 빌라",
    "Brighton & Hove Albion FC": "브라이턴",
    "West Ham United FC": "웨스트햄",
    "Crystal Palace FC": "크리스탈 팰리스",
    "Everton FC": "에버턴",
    "Brentford FC": "브렌트퍼드",
    "Fulham FC": "풀럼",
    "Wolverhampton Wanderers FC": "울버햄튼",
    "AFC Bournemouth": "본머스",
    "Nottingham Forest FC": "노팅엄 포레스트",
    "Real Madrid CF": "레알 마드리드",
    "FC Barcelona": "바르셀로나",
    "Club Atlético de Madrid": "아틀레티코 마드리드",
    "Sevilla FC": "세비야",
    "Real Sociedad de Fútbol": "레알 소시에다드",
    "Real Betis Balompié": "레알 베티스",
    "Villarreal CF": "비야레알",
    "Athletic Club": "아틀레틱 빌바오",
    "FC Internazionale Milano": "인터 밀란",
    "AC Milan": "AC 밀란",
    "Juventus FC": "유벤투스",
    "AS Roma": "AS 로마",
    "SSC Napoli": "나폴리",
    "SS Lazio": "라치오",
    "Atalanta BC": "아탈란타",
    "FC Bayern München": "바이에른 뮌헨",
    "Borussia Dortmund": "도르트문트",
    "RB Leipzig": "라이프치히",
    "Bayer 04 Leverkusen": "레버쿠젠",
    "VfL Wolfsburg": "볼프스부르크",
    "Eintracht Frankfurt": "프랑크푸르트",
    "Borussia Mönchengladbach": "묀헨글라드바흐",
    "1. FC Union Berlin": "우니온 베를린",
    "Paris Saint-Germain FC": "파리 생제르맹",
    "Olympique de Marseille": "마르세유",
    "Olympique Lyonnais": "올림피크 리옹",
}

app = Flask(__name__)


def get_standings(league_key):
    code = COMPETITIONS[league_key]
    url = f"https://api.football-data.org/v4/competitions/{code}/standings"
    try:
        r = requests.get(url, headers=HEADERS, timeout=10)
        if r.status_code != 200:
            return [], f"HTTP {r.status_code}"
        data = r.json()
        table = data["standings"][0]["table"]
        result = []
        for row in table:
            name_en = row["team"]["name"]
            result.append(
                {
                    "position": row["position"],
                    "team": TEAM_NAME_KO.get(name_en, name_en),
                    "played": row["playedGames"],
                    "won": row["won"],
                    "draw": row["draw"],
                    "lost": row["lost"],
                    "points": row["points"],
                }
            )
        return result, None
    except Exception as e:
        return [], f"에러: {e}"


def get_fixtures(league_key, mode, year, month):
    code = COMPETITIONS[league_key]
    season_year = date.today().year
    url = f"https://api.football-data.org/v4/competitions/{code}/matches?season={season_year}"
    try:
        r = requests.get(url, headers=HEADERS, timeout=10)
        if r.status_code != 200:
            return [], f"HTTP {r.status_code}"
        data = r.json()
        matches = data.get("matches", [])
        out = []

        for m in matches:
            status = m["status"]
            if mode == "past" and status != "FINISHED":
                continue
            if mode == "future" and status == "FINISHED":
                continue

            utc = m["utcDate"]
            dt_utc = datetime.strptime(utc, "%Y-%m-%dT%H:%M:%SZ")
            dt_kst = dt_utc + timedelta(hours=9)

            # 연/월 필터
            if dt_kst.year != year or dt_kst.month != month:
                continue

            d = dt_kst.strftime("%Y-%m-%d")
            t = dt_kst.strftime("%H:%M")

            home_en = m["homeTeam"]["name"]
            away_en = m["awayTeam"]["name"]
            home = TEAM_NAME_KO.get(home_en, home_en)
            away = TEAM_NAME_KO.get(away_en, away_en)

            ft = m["score"]["fullTime"]
            h_goals = ft["home"]
            a_goals = ft["away"]

            if status == "FINISHED" and h_goals is not None and a_goals is not None:
                score = f"{h_goals} : {a_goals}"
            else:
                score = "-"

            out.append(
                {
                    "date": d,
                    "time": t,
                    "home": home,
                    "away": away,
                    "score": score,
                    "status": status,
                }
            )
        # 날짜순 정렬
        out.sort(key=lambda x: (x["date"], x["time"]))
        return out, None
    except Exception as e:
        return [], f"에러: {e}"


def prev_month(year, month):
    if month == 1:
        return year - 1, 12
    return year, month - 1


def next_month(year, month):
    if month == 12:
        return year + 1, 1
    return year, month + 1


@app.route("/")
def index():
    league = request.args.get("league", "EPL")
    mode = request.args.get("mode", "all")

    # year, month 파라미터 (없으면 오늘 기준)
    today = date.today()
    year = request.args.get("year", type=int) or today.year
    month = request.args.get("month", type=int) or today.month

    standings, table_error = get_standings(league)
    fixtures, fix_error = get_fixtures(league, mode, year, month)

    prev_y, prev_m = prev_month(year, month)
    next_y, next_m = next_month(year, month)

    return render_template(
        "index.html",
        leagues=list(COMPETITIONS.keys()),
        current_league=league,
        mode=mode,
        standings=standings,
        fixtures=fixtures,
        table_error=table_error,
        fix_error=fix_error,
        year=year,
        month=month,
        prev_year=prev_y,
        prev_month=prev_m,
        next_year=next_y,
        next_month=next_m,
    )


if __name__ == "__main__":
    app.run(debug=True)
