import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from analytical_model import calculate_analytical_table, get_lambda


def simulate_single_week_mc(
    K_floors: int,
    c_per_floor: int = 40,
    avg_parking_time: float = 2.0,
):
    total_capacity = K_floors * c_per_floor
    occupied_until = []

    total_arrivals = 0
    total_served = 0
    total_rejected = 0
    total_paid_hours = 0.0

    current_time = 0.0
    for hour_of_week in range(168):
        day = hour_of_week // 24
        hour_of_day = hour_of_week % 24
        lam = get_lambda(day, hour_of_day)

        if lam > 0:
            vehicles_count = np.random.poisson(lam)
            total_arrivals += vehicles_count
            arrival_offsets = np.sort(np.random.uniform(0.0, 1.0, size=vehicles_count))

            for offset in arrival_offsets:
                arr_time = current_time + offset
                occupied_until = [t for t in occupied_until if t > arr_time]

                if len(occupied_until) < total_capacity:
                    total_served += 1
                    stay_duration = np.random.exponential(avg_parking_time)
                    occupied_until.append(arr_time + stay_duration)
                    total_paid_hours += stay_duration
                else:
                    total_rejected += 1

        current_time += 1.0

    return total_arrivals, total_served, total_rejected, total_paid_hours


def run_mc_100(
    c_per_floor: int = 40,
    avg_parking_time: float = 2.0,
    hourly_rate: float = 40.0,
    floor_monthly_cost: float = 50000.0,
    weeks_per_month: float = 4.33,
    num_runs: int = 100,
    seed: int = 42,
) -> pd.DataFrame:
    np.random.seed(seed)
    rows = []
    for k in range(1, 11):
        arr_l, serv_l, rej_l, hrs_l, profit_l = [], [], [], [], []
        for _ in range(num_runs):
            a, s, rj, h = simulate_single_week_mc(k, c_per_floor, avg_parking_time)
            rev = h * hourly_rate * weeks_per_month
            exp = k * floor_monthly_cost
            arr_l.append(a)
            serv_l.append(s)
            rej_l.append(rj)
            hrs_l.append(h)
            profit_l.append(rev - exp)

        avg_arr = float(np.mean(arr_l))
        avg_serv = float(np.mean(serv_l))
        avg_rej = float(np.mean(rej_l))
        avg_hrs = float(np.mean(hrs_l))
        rej_pct = (avg_rej / avg_arr * 100.0) if avg_arr > 0 else 0.0
        monthly_rev = avg_hrs * hourly_rate * weeks_per_month
        monthly_exp = k * floor_monthly_cost
        monthly_profit = float(np.mean(profit_l))
        profit_std = float(np.std(profit_l, ddof=1))

        rows.append({
            "K_floors": k,
            "total_capacity": k * c_per_floor,
            "mc100_arrivals": round(avg_arr, 1),
            "mc100_served": round(avg_serv, 1),
            "mc100_rejected": round(avg_rej, 1),
            "mc100_reject_pct": round(rej_pct, 3),
            "mc100_monthly_revenue": round(monthly_rev, 2),
            "mc100_monthly_expenses": round(monthly_exp, 2),
            "mc100_monthly_profit": round(monthly_profit, 2),
            "mc100_profit_std": round(profit_std, 2),
        })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    df_ana = calculate_analytical_table()
    df_mc = run_mc_100(num_runs=100, seed=42)

    df_cmp = pd.merge(df_mc, df_ana, on=["K_floors", "total_capacity"])
    df_cmp["profit_diff_abs"] = (df_cmp["mc100_monthly_profit"] - df_cmp["monthly_net_profit"]).round(2)
    df_cmp["profit_diff_rel_pct"] = (
        (df_cmp["mc100_monthly_profit"] - df_cmp["monthly_net_profit"])
        / df_cmp["monthly_net_profit"].abs()
        * 100.0
    ).round(2)
    df_cmp["rej_diff_pp"] = (df_cmp["mc100_reject_pct"] - df_cmp["reject_percentage"]).round(3)

    cols = [
        "K_floors",
        "total_capacity",
        "mc100_reject_pct",
        "reject_percentage",
        "rej_diff_pp",
        "mc100_monthly_profit",
        "monthly_net_profit",
        "profit_diff_abs",
        "profit_diff_rel_pct",
    ]
    print(df_cmp[cols].to_string(index=False))
    df_cmp.to_csv("comparison_stage3.csv", index=False)

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    axes[0].plot(
        df_cmp["K_floors"],
        df_cmp["mc100_monthly_profit"] / 1000,
        marker="o",
        label="Монте-Карло (100 прогонів)",
    )
    axes[0].plot(
        df_cmp["K_floors"],
        df_cmp["monthly_net_profit"] / 1000,
        marker="s",
        linestyle="--",
        label="Аналітична (Ерланг-B)",
    )
    axes[0].set_title("Чистий прибуток: симуляція vs аналітика")
    axes[0].set_xlabel("Кількість поверхів K")
    axes[0].set_ylabel("Прибуток, тис. грн/міс")
    axes[0].set_xticks(df_cmp["K_floors"])
    axes[0].grid(True, alpha=0.3)
    axes[0].legend()

    axes[1].plot(
        df_cmp["K_floors"],
        df_cmp["mc100_reject_pct"],
        marker="o",
        label="Монте-Карло (100 прогонів)",
    )
    axes[1].plot(
        df_cmp["K_floors"],
        df_cmp["reject_percentage"],
        marker="s",
        linestyle="--",
        label="Аналітична (Ерланг-B)",
    )
    axes[1].set_title("Частка відмов: симуляція vs аналітика")
    axes[1].set_xlabel("Кількість поверхів K")
    axes[1].set_ylabel("Відмови, %")
    axes[1].set_xticks(df_cmp["K_floors"])
    axes[1].grid(True, alpha=0.3)
    axes[1].legend()

    plt.tight_layout()
    plt.savefig("comparison_mc_vs_analytical.png", dpi=200)
    plt.close()
    print("Сохранено comparison_stage3.csv и comparison_mc_vs_analytical.png")