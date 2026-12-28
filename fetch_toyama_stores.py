"""
とやま新店ナビ - 自動データ収集スクリプト (fetch_toyama_stores.py)

役割:
  富山県内の新店情報サイト（RSSフィードや公開情報）を1日1回チェックし、
  アプリが読み込むための `stores.json` を自動生成・更新します。

必要なライブラリ:
  pip install feedparser requests
"""

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List

try:
    import feedparser
except ImportError:
    feedparser = None
    print("[警告] feedparser が未インストールです。`pip install feedparser` を実行してください。")

# ---------------------------------------------------------
# 監視対象の情報源リスト
# ※ RSS URLはサイト側の変更に合わせて調整してください
# ---------------------------------------------------------
SOURCES = [
    {
        "name": "とやま速報",
        "rss_url": "https://toyama-sokuho.com/feed/",
        "keywords": ["オープン", "開店", "新店", "オープン予定", "プレオープン"],
    },
    {
        "name": "富山ウォッチ",
        "rss_url": "https://toyama-watch.com/feed/",
        "keywords": ["オープン", "開店", "新店", "リニューアル"],
    },
    {
        "name": "日刊オンラインタクト",
        "rss_url": "https://takt-toyama.net/feed/",
        "keywords": ["オープン", "新店", "開店", "NEW"],
    },
    {
        "name": "TOY LIFE",
        "rss_url": "https://toylife.jp/feed/",
        "keywords": ["オープン", "開店", "新店", "予定"],
    },
]

# 富山県の全10市（記事タイトルからエリアを自動判定するため）
TOYAMA_CITIES = [
    "富山市", "高岡市", "魚津市", "氷見市", "滑川市",
    "黒部市", "砺波市", "小矢部市", "南砺市", "射水市",
]

# ジャンル自動判定用キーワード
GENRE_RULES = {
    "スーパー・ドラッグ（食品・日用品）": ["スーパー", "ドラッグ", "薬局", "大阪屋", "アルビス", "バロー", "アオキ", "V・drug", "ウエルシア", "コスモス", "ローソン", "セブン", "ファミマ"],
    "お酒・リカー": ["リカー", "酒", "ワイン", "クラフトビール", "角打ち", "地酒"],
    "ファッション・雑貨": ["雑貨", "アパレル", "服", "ワークマン", "ユニクロ", "無印", "GU", "ファッション"],
    "グルメ・カフェ": ["カフェ", "コーヒー", "ラーメン", "定食", "居酒屋", "焼肉", "パン", "ベーカリー", "おにぎり", "寿司", "スイーツ", "ケーキ"],
}


def detect_area(text: str) -> str:
    """記事タイトル・本文から富山県の市区町村を判定"""
    for city in TOYAMA_CITIES:
        # 例: 「高岡市」または「高岡」にマッチ
        if city in text or city.replace("市", "") in text:
            return city
    return "富山市"  # 判定できない場合のデフォルト


def detect_genre(text: str) -> str:
    """記事タイトル・本文からジャンルを自動分類"""
    for genre, words in GENRE_RULES.items():
        if any(w in text for w in words):
            return genre
    return "その他"


def normalize_id(title: str) -> str:
    """タイトルから簡易的な重複排除用IDを生成"""
    cleaned = re.sub(r"[^a-zA-Z0-9\u3040-\u30ff\u4e00-\u9faf]+", "", title)
    return cleaned[:24].lower()


def fetch_from_rss() -> List[Dict]:
    """各RSSフィードから新店記事を取得して整形"""
    if feedparser is None:
        return []

    collected: Dict[str, Dict] = {}

    for src in SOURCES:
        try:
            feed = feedparser.parse(src["rss_url"])
            for entry in feed.entries:
                title = entry.get("title", "")
                summary = entry.get("summary", "")
                combined = f"{title} {summary}"

                # 新店キーワードを含まない記事はスキップ
                if not any(kw in combined for kw in src["keywords"]):
                    continue

                store_id = normalize_id(title)
                if store_id in collected:
                    # すでに別サイトで登録済みなら情報源バッジを追加
                    if src["name"] not in collected[store_id]["sources"]:
                        collected[store_id]["sources"].append(src["name"])
                    continue

                area = detect_area(combined)
                genre = detect_genre(combined)

                collected[store_id] = {
                    "id": store_id,
                    "name": title,
                    "area": area,
                    "subArea": "",
                    "genre": genre,
                    "sources": [src["name"]],
                    "openDate": entry.get("published", "要確認")[:16],
                    "status": "まもなく" if "予定" in title else "営業中",
                    "statusType": "soon" if "予定" in title else "open",
                    "memo": re.sub(r"<[^>]+>", "", summary)[:60] + "...",
                    "mapQuery": f"{title} {area}",
                    "url": entry.get("link", ""),
                }
        except Exception as e:
            print(f"[エラー] {src['name']} の取得に失敗しました: {e}")

    return list(collected.values())


def main():
    output_path = Path("stores.json")
    stores = fetch_from_rss()

    payload = {
        "updatedAt": datetime.now().strftime("%Y/%m/%d %H:%M"),
        "count": len(stores),
        "stores": stores,
    }

    output_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"[完了] {len(stores)}件の新店情報を {output_path} に保存しました。")


if __name__ == "__main__":
    main()
