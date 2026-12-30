"""预置宏观战略场景

比赛阶段用手工打磨的场景展示自动识别与推演能力。
"""
from __future__ import annotations

from ewa.platform.sandbox.schemas import PluginManifest


JAPAN_LOST_30_SCENARIO = {
    "sandbox_id": "japan_lost_30_demo",
    "version": 1,
    "plugin": PluginManifest(
        plugin_id="macro_strategy",
        version="1.0.0",
        name="宏观战略模拟",
    ).model_dump(),
    "title": "日本失去的三十年：如果你是央行行长",
    "description": "回到1985年，扮演日本央行行长，在广场协议、泡沫巅峰、泡沫破裂等关键节点做决策。",
    "role": "central_bank",
    "learning_objectives": [
        "理解汇率政策与资产泡沫的关系",
        "体验央行在增长与稳定之间的权衡",
    ],
    "initial_state": {
        "stage_index": 0,
        "year": 1985,
        "gdp_growth": 5.0,
        "inflation": 2.0,
        "unemployment": 2.6,
        "usd_jpy": 250,
        "reserves": 300,
        "debt_gdp_ratio": 50,
        "stock_index": 13000,
        "public_satisfaction": 70,
    },
    "stages": [
        {
            "stage_id": "plaza_accord",
            "title": "广场协议前夜",
            "source_video_ms": 185000,
            "event": {
                "text": "美国施压要求日元升值，出口企业利润将被压缩。",
                "year": 1985,
            },
            "decisions": [
                {
                    "id": "intervene",
                    "text": "主动升值日元，争取谈判主动权",
                    "effects": {"usd_jpy": -50, "reserves": -30, "public_satisfaction": -5},
                },
                {
                    "id": "resist",
                    "text": "拖延谈判，保护出口",
                    "effects": {"reserves": -50, "public_satisfaction": 5, "debt_gdp_ratio": 10},
                },
                {
                    "id": "accede",
                    "text": "接受广场协议，允许日元大幅升值",
                    "effects": {"usd_jpy": -80, "reserves": 20, "public_satisfaction": -10},
                },
            ],
            "historical_outcome": "accede",
        },
        {
            "stage_id": "bubble_peak",
            "title": "泡沫巅峰",
            "source_video_ms": 320000,
            "event": {
                "text": "股市和楼市已经狂热，投机情绪蔓延。",
                "year": 1989,
            },
            "decisions": [
                {
                    "id": "raise_rate",
                    "text": "快速加息，刺破泡沫",
                    "effects": {"gdp_growth": -2, "stock_index": -8000, "public_satisfaction": -15, "inflation": -1},
                },
                {
                    "id": "gradual",
                    "text": "温和紧缩，软着陆",
                    "effects": {"gdp_growth": -1, "stock_index": -4000, "public_satisfaction": -5, "inflation": -0.5},
                },
                {
                    "id": "do_nothing",
                    "text": "维持低利率，让市场自行调节",
                    "effects": {"stock_index": 10000, "inflation": 5, "public_satisfaction": 10, "debt_gdp_ratio": 30},
                },
            ],
            "historical_outcome": "raise_rate",
        },
        {
            "stage_id": "bubble_burst",
            "title": "泡沫破裂",
            "source_video_ms": 480000,
            "event": {
                "text": "银行坏账爆发，资产价格暴跌，经济陷入衰退。",
                "year": 1992,
            },
            "decisions": [
                {
                    "id": "bailout_banks",
                    "text": "政府注资救助银行",
                    "effects": {"debt_gdp_ratio": 40, "reserves": -50, "gdp_growth": 1, "public_satisfaction": -10},
                },
                {
                    "id": "let_fail",
                    "text": "让经营不善的银行破产",
                    "effects": {"gdp_growth": -3, "unemployment": 3, "public_satisfaction": -20},
                },
                {
                    "id": "zirp",
                    "text": "零利率 + 财政刺激",
                    "effects": {"debt_gdp_ratio": 60, "gdp_growth": 0.5, "inflation": 1, "public_satisfaction": 5},
                },
            ],
            "historical_outcome": "zirp",
        },
    ],
    "evaluation_config": {
        "dimensions": ["historical_fit", "stability", "resilience", "public_satisfaction"]
    },
    "artifact_config": {
        "template": "macro_strategy_report",
    },
    "status": "published",
}


DEFAULT_SCENARIOS = {
    "japan_lost_30_demo": JAPAN_LOST_30_SCENARIO,
}
