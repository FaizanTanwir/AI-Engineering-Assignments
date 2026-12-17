from triage.tools import estimate_value, search_guidance


def test_value_arithmetic_is_exact():
    r = estimate_value(monthly_cases=1200, minutes_saved_per_case=6, hourly_cost_eur=40,
                       adoption_rate=0.5, implementation_cost_eur=12000, monthly_running_cost_eur=200)
    assert r["adoption_rate_used"] == 0.5
    assert r["monthly_hours_saved"] == 60.0                  # 1200 * 6 / 60 * 0.5
    assert r["annual_value_eur"] == 28800.0                  # 60 h * 40 EUR * 12
    assert r["payback_months"] == 5.5                        # 12000 / (2400 - 200) = 5.45


def test_no_payback_without_build_cost_and_no_negative_inputs():
    assert estimate_value(100, 5, 50)["payback_months"] is None
    assert "error" in estimate_value(-1, 5, 50)


def test_search_finds_the_right_rule():
    top = search_guidance("emotion recognition of call centre employees at work")[0]
    assert top["source"] == "eu_ai_act.md"
    assert search_guidance("fixed rule reminder automation instead of agent")[0]["source"] == "delivery_feasibility.md"
    assert search_guidance("prompt injection indirect")[0]["source"] == "owasp_llm_top10.md"
