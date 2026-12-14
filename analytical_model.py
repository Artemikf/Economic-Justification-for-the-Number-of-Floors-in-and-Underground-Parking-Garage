import math
import pandas as pd


def get_lambda(day_of_week: int, hour: int) -> float:
    """Расписание интенсивности потока lambda(t) [машин/час] (Вариант 6)."""
    if hour < 7 or hour >= 23:
        return 0.0
    if day_of_week < 5:  # Пн-Пт
        if 8 <= hour < 11:
            return 40.0
        elif 11 <= hour < 17:
            return 20.0
        elif 17 <= hour < 20:
            return 35.0
        else:
            return 8.0
    else:  # Сб-Вс
        if 12 <= hour < 19:
            return 30.0
        else:
            return 12.0


def erlang_b_metrics(lam: float, mu: float, c: int) -> dict:
    """
    Аналитический расчёт многоканальной СМО с отказами (M/M/c/0, формула Эрланга-B).
    Вычисления ведутся в логарифмическом масштабе для устойчивости при больших c.
    """
    if lam <= 0.0 or c <= 0:
        return {
            "r": 0.0,
            "rho": 0.0,
            "q0": 1.0,
            "p_reject": 0.0,
            "Q": 1.0,
            "A": 0.0,
            "k_busy": 0.0,
        }

    r = lam / mu
    log_terms = [0.0] * (c + 1)
    for k in range(1, c + 1):
        log_terms[k] = log_terms[k - 1] + math.log(r) - math.log(k)

    max_lt = max(log_terms)
    sum_all = math.exp(max_lt) * sum(math.exp(lt - max_lt) for lt in log_terms)
    q0 = 1.0 / sum_all
    p_reject = math.exp(log_terms[c] - math.log(sum_all))
    Q = 1.0 - p_reject
    A = lam * Q
    k_busy = r * Q
    rho = lam / (c * mu)

    return {
        "r": r,
        "rho": rho,
        "q0": q0,
        "p_reject": p_reject,
        "Q": Q,
        "A": A,
        "k_busy": k_busy,
    }


def calculate_analytical_table(
    c_per_floor: int = 40,
    avg_parking_time: float = 2.0,
    hourly_rate: float = 40.0,
    floor_monthly_cost: float = 50000.0,
    weeks_per_month: float = 4.33,
) -> pd.DataFrame:
    """Формирует аналитическую таблицу для K = 1..10 этажей."""
    mu = 1.0 / avg_parking_time
    weekly_lambda_sum = sum(get_lambda(d, h) for d in range(7) for h in range(24))
    lam_eff = weekly_lambda_sum / 168.0

    rows = []
    for k in range(1, 11):
        c = k * c_per_floor
        m = erlang_b_metrics(lam_eff, mu, c)

        weekly_arrivals = lam_eff * 168.0
        weekly_served = m["A"] * 168.0
        weekly_rejected = (lam_eff - m["A"]) * 168.0
        paid_hours_week = weekly_served * avg_parking_time

        monthly_revenue = paid_hours_week * hourly_rate * weeks_per_month
        monthly_expenses = k * floor_monthly_cost
        monthly_net_profit = monthly_revenue - monthly_expenses

        rows.append({
            "K_floors": k,
            "total_capacity": c,
            "lam_eff": round(lam_eff, 4),
            "mu": round(mu, 4),
            "r": round(m["r"], 4),
            "rho": round(m["rho"], 4),
            "q0": round(m["q0"], 6),
            "p_reject": round(m["p_reject"], 6),
            "reject_percentage": round(m["p_reject"] * 100.0, 3),
            "Q": round(m["Q"], 6),
            "A": round(m["A"], 4),
            "k_busy": round(m["k_busy"], 4),
            "weekly_arrivals": round(weekly_arrivals, 1),
            "weekly_served": round(weekly_served, 1),
            "weekly_rejected": round(weekly_rejected, 1),
            "monthly_revenue": round(monthly_revenue, 2),
            "monthly_expenses": round(monthly_expenses, 2),
            "monthly_net_profit": round(monthly_net_profit, 2),
        })

    return pd.DataFrame(rows)


if __name__ == "__main__":
    df_ana = calculate_analytical_table()
    print(
        df_ana[
            [
                "K_floors",
                "total_capacity",
                "rho",
                "reject_percentage",
                "A",
                "k_busy",
                "monthly_revenue",
                "monthly_expenses",
                "monthly_net_profit",
            ]
        ].to_string(index=False)
    )
    df_ana.to_csv("analytical_results.csv", index=False)
    print("\nСохранено в analytical_results.csv")