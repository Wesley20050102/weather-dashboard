
TAIWAN_CITIES = {
    "臺北市":  (25.04, 121.56),
    "新北市":  (25.02, 121.46),
    "桃園市":  (24.99, 121.30),
    "臺中市":  (24.15, 120.67),
    "臺南市":  (22.99, 120.21),
    "高雄市":  (22.63, 120.30),
    "基隆市":  (25.13, 121.74),
    "新竹市":  (24.80, 120.97),
    "嘉義市":  (23.48, 120.44),
}

import streamlit as st
import requests
import pandas as pd
from datetime import datetime
@st.cache_data(ttl=600)
def fetch_openmeteo_hourly(lat, lon):
    """
    從 Open-Meteo 抓某座標的逐小時預報
    這裡示範抓:
      - temperature_2m：2公尺高度氣溫
      - precipitation_probability：降雨機率（如果有）
    """
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={lat}&longitude={lon}"
        "&hourly=temperature_2m,precipitation_probability"
        "&timezone=Asia%2FTaipei"
    )
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    return resp.json()

def parse_hourly_to_df(data: dict) -> pd.DataFrame:
    """
    把 Open-Meteo 的 hourly JSON 轉成 pandas DataFrame
    結構大致是：
    {
      "hourly": {
        "time": [...],
        "temperature_2m": [...],
        "precipitation_probability": [...]
      }
    }
    """
    hourly = data.get("hourly", {})
    times = hourly.get("time", [])
    temps = hourly.get("temperature_2m", [])
    pops = hourly.get("precipitation_probability", [])

    if not times:
        return pd.DataFrame()

    df = pd.DataFrame({
        "time": pd.to_datetime(times),
        "temperature_2m": temps,
    })

    # 如果有降雨機率就加上去
    if pops:
        df["precipitation_probability"] = pops

    return df

# ----------------- Streamlit UI -----------------

st.set_page_config(page_title="台灣天氣 Dashboard - Open-Meteo", layout="wide")

st.title("🌦 台灣逐小時天氣 Dashboard (Open-Meteo)")
st.caption("資料來源：Open-Meteo 免費天氣 API（免註冊免金鑰）")

# 側邊欄選城市
city = st.sidebar.selectbox("選擇縣市", list(TAIWAN_CITIES.keys()))
lat, lon = TAIWAN_CITIES[city]
st.sidebar.write(f"座標：lat={lat}, lon={lon}")

try:
    raw = fetch_openmeteo_hourly(lat, lon)
    df = parse_hourly_to_df(raw)

    if df.empty:
        st.warning("沒有解析到任何資料，請檢查 API 或參數。")
        st.json(raw)  # debug 用
    else:
        st.subheader(f"{city} 未來逐小時氣溫 / 降雨機率")

        st.dataframe(df)

        # 氣溫折線圖
        st.subheader("🌡 氣溫變化（℃）")
        temp_df = df.set_index("time")[["temperature_2m"]]
        st.line_chart(temp_df)

        # 降雨機率
        if "precipitation_probability" in df.columns:
            st.subheader("☔️ 降雨機率（%）")
            pop_df = df.set_index("time")[["precipitation_probability"]]
            st.bar_chart(pop_df)
        else:
            st.info("此 API 回傳中沒有降雨機率欄位，或目前無此資料。")

        # 顯示最近幾小時摘要
        latest = df.iloc[0]
        st.markdown(
            f"**最近一筆預報時間：** {latest['time']}  \n"
            f"- 氣溫：約 {latest['temperature_2m']} °C  \n"
            + (
                f"- 降雨機率：約 {latest['precipitation_probability']} %"
                if "precipitation_probability" in df.columns
                else ""
            )
        )

except Exception as e:
    st.error(f"抓取或解析資料時發生錯誤：{e}")