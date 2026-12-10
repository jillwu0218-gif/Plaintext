import requests
from bs4 import BeautifulSoup

# ================= 已幫你填入設定 =================
BOT_TOKEN = "8509411442:AAFPD_9FpYIQJ-qYbeUmMfcn4-zRgPP-vvY"
CHAT_ID = "8918620221"

# 預設地點：新北板橋（想改其他縣市可以再告訴我）
LATITUDE = 25.0143
LONGITUDE = 121.4672
LOCATION_NAME = "新北板橋"

# 降雨機率超過 60% 才通知帶傘
RAIN_THRESHOLD = 60
# =================================================

DGPA_URL = "https://www.dgpa.gov.tw/typh/daily/nds.html"


def get_max_rain_probability():
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "daily": "precipitation_probability_max",
        "timezone": "Asia/Taipei",
        "forecast_days": 1,
    }
    resp = requests.get(url, params=params, timeout=15)
    resp.raise_for_status()
    probs = resp.json().get("daily", {}).get("precipitation_probability_max", [])
    return float(probs[0]) if probs and probs[0] is not None else 0.0


def get_taiwan_work_school_status():
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        resp = requests.get(DGPA_URL, headers=headers, timeout=15)
        resp.encoding = "utf-8"
        soup = BeautifulSoup(resp.text, "html.parser")
        raw_text = "\n".join(
            line.strip() for line in soup.get_text("\n").splitlines() if line.strip()
        )
        if "目前無停班停課訊息" in raw_text or "無停班停課" in raw_text:
            return f"目前無停班停課訊息\n官方頁面：{DGPA_URL}"

        matched = [
            line
            for line in raw_text.splitlines()
            if any(k in line for k in ["停止上班", "停止上課", "停班", "停課", "正常上班", "正常上課"])
            and len(line) <= 80
            and "天然災害停止上班及上課情形" not in line
        ]
        deduped = list(dict.fromkeys(matched))[:12]
        if deduped:
            return "\n".join(f"• {item}" for item in deduped)
        return f"請至人事總處查看最新公告：{DGPA_URL}"
    except Exception as e:
        return f"查詢失敗（{e}），請直接查看：{DGPA_URL}"


def send_telegram_message(text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    resp = requests.post(url, json={"chat_id": CHAT_ID, "text": text}, timeout=15)
    resp.raise_for_status()


def main():
    messages = []

    # 1. 判斷降雨機率是否超過 60%
    rain_prob = get_max_rain_probability()
    if rain_prob > RAIN_THRESHOLD:
        messages.append(
            f"☔【帶傘通知】{LOCATION_NAME}今日最高降雨機率 {rain_prob:.0f}%（超過 60%），出門記得帶傘！"
        )

    # 2. 台灣停班停課訊息
    status_info = get_taiwan_work_school_status()
    messages.append(f"📢【台灣停班停課訊息】\n{status_info}")

    send_telegram_message("\n\n".join(messages))


if __name__ == "__main__":
    main()
