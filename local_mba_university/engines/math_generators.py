"""Parameterized quantitative & entrepreneurship problem generators."""

from __future__ import annotations

import math
import random
from typing import Any, Callable


def _build_unique_options(
    correct_val: float,
    raw_distractors: list[float],
    fmt: Callable[[float], str],
    fallback_offsets: tuple[float, ...] = (0.08, -0.08, 0.15, -0.15, 0.22, -0.22),
) -> tuple[list[str], str]:
    """Format 1 correct answer and 3 distinct distractors, then shuffle."""
    correct_str = fmt(correct_val)
    seen = {correct_str}
    options = [correct_str]

    for val in raw_distractors:
        cand = fmt(val)
        if cand not in seen:
            seen.add(cand)
            options.append(cand)
        if len(options) == 4:
            break

    base = abs(correct_val) if abs(correct_val) > 1e-6 else 10.0
    idx = 0
    while len(options) < 4:
        offset = fallback_offsets[idx % len(fallback_offsets)]
        mult = 1 + (idx // len(fallback_offsets))
        cand_val = correct_val + base * offset * mult
        cand = fmt(cand_val)
        if cand not in seen:
            seen.add(cand)
            options.append(cand)
        idx += 1

    random.shuffle(options)
    return options, correct_str


def gen_npv_irr() -> dict[str, Any]:
    """Generate a randomized Net Present Value (NPV) capital budgeting problem."""
    initial_outlay = random.randint(80, 250) * 1000
    years = random.choice([4, 5])
    wacc_pct = random.choice([8, 9, 10, 11, 12, 14])
    r = wacc_pct / 100.0
    cash_flows = [random.randint(25, 85) * 1000 for _ in range(years)]

    pv_inflows = sum(cf / ((1 + r) ** t) for t, cf in enumerate(cash_flows, start=1))
    npv = pv_inflows - initial_outlay

    # Realistic distractors:
    # 1. Undiscounted sum of cash flows minus initial outlay
    undiscounted = sum(cash_flows) - initial_outlay
    # 2. Forgetting Year 0 initial outlay (returning PV of inflows only)
    forgot_outlay = pv_inflows
    # 3. Failing to discount Year 1 cash flow
    no_disc_y1 = (
        cash_flows[0]
        + sum(cf / ((1 + r) ** t) for t, cf in enumerate(cash_flows[1:], start=2))
        - initial_outlay
    )

    fmt = lambda v: f"${v:,.0f}"
    options, correct_str = _build_unique_options(
        npv, [undiscounted, forgot_outlay, no_disc_y1], fmt
    )

    cf_list = ", ".join(f"Year {i}: ${cf:,}" for i, cf in enumerate(cash_flows, start=1))
    question_text = (
        f"A project requires an initial investment of ${initial_outlay:,} at Year 0 "
        f"and is expected to generate after-tax cash flows of {cf_list}. "
        f"If the firm's WACC is {wacc_pct}%, what is the project's Net Present Value (NPV)?"
    )
    explanation = (
        f"NPV = sum(CF_t / (1 + {wacc_pct}% )^t) - Initial Outlay. "
        f"PV of inflows = ${pv_inflows:,.2f}. "
        f"Subtracting the Year 0 outlay of ${initial_outlay:,} gives NPV = ${npv:,.0f}."
    )
    return {
        "question_text": question_text,
        "options": options,
        "correct_answer": correct_str,
        "explanation": explanation,
    }


def gen_wacc_capm() -> dict[str, Any]:
    """Generate a randomized CAPM + WACC cost of capital problem."""
    rf_pct = random.choice([3.0, 3.5, 4.0, 4.5, 5.0])
    rm_pct = random.choice([9.0, 10.0, 10.5, 11.0, 12.0])
    beta = random.choice([0.8, 1.0, 1.1, 1.2, 1.3, 1.5])
    equity_weight_pct = random.choice([50, 60, 65, 70, 75, 80])
    debt_weight_pct = 100 - equity_weight_pct
    kd_pct = random.choice([5.0, 6.0, 6.5, 7.0, 8.0])
    tax_pct = random.choice([20, 21, 25, 30])

    ke = rf_pct + beta * (rm_pct - rf_pct)
    we = equity_weight_pct / 100.0
    wd = debt_weight_pct / 100.0
    tax = tax_pct / 100.0
    wacc = we * ke + wd * kd_pct * (1 - tax)

    # Realistic distractors:
    # 1. Forgetting the tax shield on debt
    no_tax_shield = we * ke + wd * kd_pct
    # 2. Using market return directly instead of market risk premium (Rm - Rf)
    bad_capm_ke = rf_pct + beta * rm_pct
    bad_capm_wacc = we * bad_capm_ke + wd * kd_pct * (1 - tax)
    # 3. Swapping debt and equity weights
    swapped_weights = wd * ke + we * kd_pct * (1 - tax)

    fmt = lambda v: f"{v:.2f}%"
    options, correct_str = _build_unique_options(
        wacc, [no_tax_shield, bad_capm_wacc, swapped_weights], fmt
    )

    question_text = (
        f"A firm is financed with {equity_weight_pct}% equity and {debt_weight_pct}% debt. "
        f"The risk-free rate is {rf_pct:.1f}%, expected market return is {rm_pct:.1f}%, "
        f"and the firm's equity beta is {beta:.1f}. Its pre-tax cost of debt is {kd_pct:.1f}% "
        f"and the corporate tax rate is {tax_pct}%. What is the firm's WACC?"
    )
    explanation = (
        f"Cost of equity via CAPM: Ke = {rf_pct:.1f}% + {beta:.1f} * ({rm_pct:.1f}% - {rf_pct:.1f}%) = {ke:.2f}%. "
        f"After-tax cost of debt = {kd_pct:.1f}% * (1 - {tax:.2f}) = {kd_pct * (1 - tax):.2f}%. "
        f"WACC = ({we:.2f} * {ke:.2f}%) + ({wd:.2f} * {kd_pct * (1 - tax):.2f}%) = {wacc:.2f}%."
    )
    return {
        "question_text": question_text,
        "options": options,
        "correct_answer": correct_str,
        "explanation": explanation,
    }


def gen_breakeven_cvp() -> dict[str, Any]:
    """Generate a randomized Cost-Volume-Profit (CVP) break-even or target profit problem."""
    price = random.randint(40, 120)
    vc = random.randint(15, price - 15)
    cm = price - vc
    target_units = random.randint(800, 4000)
    fixed_costs = cm * target_units

    ask_target_profit = random.choice([False, True])
    if ask_target_profit:
        profit_units = random.randint(300, 1500)
        target_profit = cm * profit_units
        correct_units = (fixed_costs + target_profit) / cm
        # Distractors:
        # 1. Break-even only (ignoring target profit)
        d1 = fixed_costs / cm
        # 2. Dividing by selling price instead of contribution margin
        d2 = (fixed_costs + target_profit) / price
        # 3. Dividing by variable cost instead of contribution margin
        d3 = (fixed_costs + target_profit) / vc
        question_text = (
            f"A company sells a product for ${price} per unit with variable costs of ${vc} per unit "
            f"and total fixed costs of ${fixed_costs:,}. How many units must be sold to achieve "
            f"a target operating profit of ${target_profit:,}?"
        )
        explanation = (
            f"Contribution margin per unit = ${price} - ${vc} = ${cm}. "
            f"Required volume = (Fixed Costs + Target Profit) / CM = "
            f"(${fixed_costs:,} + ${target_profit:,}) / ${cm} = {correct_units:,.0f} units."
        )
    else:
        correct_units = fixed_costs / cm
        # Distractors:
        # 1. Dividing fixed costs by selling price
        d1 = fixed_costs / price
        # 2. Dividing fixed costs by variable cost
        d2 = fixed_costs / vc
        # 3. Adding price + vc in denominator or off by 20%
        d3 = fixed_costs / (cm * 0.8)
        question_text = (
            f"A product has a selling price of ${price} per unit, variable cost of ${vc} per unit, "
            f"and fixed costs of ${fixed_costs:,}. What is the break-even point in units?"
        )
        explanation = (
            f"Contribution margin per unit = ${price} - ${vc} = ${cm}. "
            f"Break-even units = Fixed Costs / Contribution Margin = "
            f"${fixed_costs:,} / ${cm} = {correct_units:,.0f} units."
        )

    fmt = lambda v: f"{math.ceil(v):,} units"
    options, correct_str = _build_unique_options(correct_units, [d1, d2, d3], fmt)
    return {
        "question_text": question_text,
        "options": options,
        "correct_answer": correct_str,
        "explanation": explanation,
    }


def gen_littles_law() -> dict[str, Any]:
    """Generate a randomized Little's Law (L = lambda * W) operations problem."""
    throughput_per_hr = random.choice([12, 15, 18, 20, 24, 30, 36, 40, 45, 50])
    flow_time_hrs = random.choice([1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0])
    wip = throughput_per_hr * flow_time_hrs

    ask_for = random.choice(["WIP", "FLOW_TIME"])
    if ask_for == "WIP":
        d1 = throughput_per_hr / flow_time_hrs
        d2 = flow_time_hrs / throughput_per_hr
        d3 = wip * 1.5
        fmt = lambda v: f"{v:.1f} units"
        options, correct_str = _build_unique_options(wip, [d1, d2, d3], fmt)
        question_text = (
            f"A fulfillment center processes orders at a steady throughput rate of {throughput_per_hr} orders per hour. "
            f"Each order spends an average flow time of {flow_time_hrs:.1f} hours in the system. "
            f"Using Little's Law, what is the average Work-In-Process (WIP) inventory?"
        )
        explanation = (
            f"Little's Law states L = lambda * W, where lambda = {throughput_per_hr} orders/hr "
            f"and W = {flow_time_hrs:.1f} hrs. L = {throughput_per_hr} * {flow_time_hrs:.1f} = {wip:.1f} units."
        )
    else:
        d1 = throughput_per_hr * wip
        d2 = throughput_per_hr / wip
        d3 = flow_time_hrs * 0.5
        fmt = lambda v: f"{v:.2f} hours"
        options, correct_str = _build_unique_options(flow_time_hrs, [d1, d2, d3], fmt)
        question_text = (
            f"A manufacturing line holds an average Work-In-Process (WIP) of {wip:.0f} units "
            f"and has a bottleneck throughput rate of {throughput_per_hr} units per hour. "
            f"According to Little's Law, what is the average flow time (W) through the line?"
        )
        explanation = (
            f"By Little's Law, W = L / lambda = {wip:.0f} / {throughput_per_hr} = {flow_time_hrs:.2f} hours."
        )

    return {
        "question_text": question_text,
        "options": options,
        "correct_answer": correct_str,
        "explanation": explanation,
    }


def gen_eoq() -> dict[str, Any]:
    """Generate a randomized Economic Order Quantity (EOQ) inventory problem."""
    annual_demand = random.choice([1200, 2400, 3600, 5000, 7200, 10000, 12000])
    setup_cost = random.choice([40, 50, 75, 100, 120, 150, 200])
    holding_cost = random.choice([2, 3, 4, 5, 6, 8, 10])

    eoq = math.sqrt((2 * annual_demand * setup_cost) / holding_cost)
    # Distractors:
    # 1. Forgetting the factor of 2 in numerator
    d1 = math.sqrt((annual_demand * setup_cost) / holding_cost)
    # 2. Forgetting the square root
    d2 = (2 * annual_demand * setup_cost) / holding_cost
    # 3. Multiplying holding cost instead of dividing
    d3 = math.sqrt((2 * annual_demand * holding_cost) / setup_cost)

    fmt = lambda v: f"{round(v):,} units"
    options, correct_str = _build_unique_options(eoq, [d1, d2, d3], fmt)

    question_text = (
        f"A distributor faces steady annual demand of {annual_demand:,} units. "
        f"Each order incurs a fixed setup/ordering cost of ${setup_cost}, and the annual holding cost "
        f"is ${holding_cost} per unit per year. What is the Economic Order Quantity (EOQ)?"
    )
    explanation = (
        f"EOQ = sqrt((2 * D * S) / H) = sqrt((2 * {annual_demand:,} * {setup_cost}) / {holding_cost}) "
        f"= {eoq:,.1f}, or approximately {round(eoq):,} units."
    )
    return {
        "question_text": question_text,
        "options": options,
        "correct_answer": correct_str,
        "explanation": explanation,
    }


def gen_confidence_interval() -> dict[str, Any]:
    """Generate a randomized Z-based confidence interval for a sample mean."""
    mean = random.choice([45.0, 52.0, 64.0, 75.0, 82.0, 100.0, 120.0])
    sigma = random.choice([6.0, 8.0, 10.0, 12.0, 15.0, 18.0])
    n = random.choice([36, 49, 64, 81, 100, 144])
    conf_label, z_val = random.choice([("90%", 1.645), ("95%", 1.96), ("99%", 2.576)])

    se = sigma / math.sqrt(n)
    margin = z_val * se
    lower = mean - margin
    upper = mean + margin

    # Distractors:
    # 1. Forgetting to divide by sqrt(n)
    d1 = z_val * sigma
    # 2. Dividing by n instead of sqrt(n)
    d2 = z_val * (sigma / n)
    # 3. Using z = 1.0 (1 standard error)
    d3 = se

    fmt = lambda v: f"[{mean - v:.2f}, {mean + v:.2f}]"
    options, correct_str = _build_unique_options(margin, [d1, d2, d3], fmt)

    question_text = (
        f"A random sample of n = {n} customer transactions yields a sample mean of ${mean:.2f} "
        f"with a known population standard deviation of ${sigma:.2f}. "
        f"What is the {conf_label} confidence interval for the population mean (using z = {z_val})?"
    )
    explanation = (
        f"Standard error SE = sigma / sqrt(n) = {sigma:.2f} / sqrt({n}) = {se:.2f}. "
        f"Margin of error ME = z * SE = {z_val} * {se:.2f} = {margin:.2f}. "
        f"Confidence interval = {mean:.2f} +/- {margin:.2f} = [{lower:.2f}, {upper:.2f}]."
    )
    return {
        "question_text": question_text,
        "options": options,
        "correct_answer": correct_str,
        "explanation": explanation,
    }


def gen_ltv_cac() -> dict[str, Any]:
    """Generate a randomized SaaS/startup unit economics problem (LTV, LTV:CAC, or CAC payback)."""
    arpu = random.choice([40, 50, 75, 100, 120, 150, 200])
    gm_pct = random.choice([60, 70, 75, 80, 85])
    churn_pct = random.choice([2.0, 2.5, 4.0, 5.0, 8.0, 10.0])
    new_customers = random.choice([20, 25, 40, 50, 80, 100])
    cac = random.choice([250, 300, 400, 500, 600, 800, 1000])
    marketing_spend = new_customers * cac

    gm = gm_pct / 100.0
    churn = churn_pct / 100.0
    gross_profit_per_mo = arpu * gm
    ltv = gross_profit_per_mo / churn
    ltv_cac_ratio = ltv / cac
    payback_months = cac / gross_profit_per_mo

    mode = random.choice(["LTV", "RATIO", "PAYBACK"])
    if mode == "LTV":
        # Distractors: forgetting gross margin, dividing by 1-churn, or multiplying by 12
        d1 = arpu / churn
        d2 = (arpu * gm) * 12
        d3 = (arpu * gm) / (1 - churn)
        fmt = lambda v: f"${v:,.0f}"
        options, correct_str = _build_unique_options(ltv, [d1, d2, d3], fmt)
        question_text = (
            f"A B2B SaaS startup has a monthly ARPU of ${arpu}, a gross margin of {gm_pct}%, "
            f"and a monthly customer churn rate of {churn_pct:.1f}%. "
            f"What is the gross-margin-adjusted Customer Lifetime Value (LTV)?"
        )
        explanation = (
            f"LTV = (ARPU * Gross Margin) / Monthly Churn = "
            f"(${arpu} * {gm:.2f}) / {churn:.3f} = ${ltv:,.0f}."
        )
    elif mode == "RATIO":
        d1 = (arpu / churn) / cac  # forgot gross margin
        d2 = ltv / (cac * 1.5)
        d3 = cac / ltv
        fmt = lambda v: f"{v:.2f}x"
        options, correct_str = _build_unique_options(ltv_cac_ratio, [d1, d2, d3], fmt)
        question_text = (
            f"A startup spent ${marketing_spend:,} on paid acquisition last quarter to acquire "
            f"{new_customers} new customers. Its monthly ARPU is ${arpu}, gross margin is {gm_pct}%, "
            f"and monthly churn is {churn_pct:.1f}%. What is its LTV:CAC ratio?"
        )
        explanation = (
            f"CAC = ${marketing_spend:,} / {new_customers} = ${cac:,}. "
            f"LTV = (${arpu} * {gm:.2f}) / {churn:.3f} = ${ltv:,.0f}. "
            f"LTV:CAC = ${ltv:,.0f} / ${cac:,} = {ltv_cac_ratio:.2f}x."
        )
    else:
        d1 = cac / arpu  # forgot gross margin
        d2 = cac / (arpu * gm * 0.5)
        d3 = ltv / gross_profit_per_mo
        fmt = lambda v: f"{v:.1f} months"
        options, correct_str = _build_unique_options(payback_months, [d1, d2, d3], fmt)
        question_text = (
            f"A startup spent ${marketing_spend:,} to acquire {new_customers} new customers. "
            f"Each customer pays ${arpu}/month with a {gm_pct}% gross margin. "
            f"What is the CAC payback period in months?"
        )
        explanation = (
            f"CAC = ${marketing_spend:,} / {new_customers} = ${cac:,}. "
            f"Monthly gross profit per customer = ${arpu} * {gm:.2f} = ${gross_profit_per_mo:.2f}. "
            f"CAC payback = ${cac:,} / ${gross_profit_per_mo:.2f} = {payback_months:.1f} months."
        )

    return {
        "question_text": question_text,
        "options": options,
        "correct_answer": correct_str,
        "explanation": explanation,
    }


def gen_burn_runway() -> dict[str, Any]:
    """Generate a randomized startup burn rate & cash runway problem with MRR growth."""
    cash = random.choice([300, 450, 600, 750, 900, 1200]) * 1000
    gross_burn = random.choice([45, 60, 75, 90, 110, 125]) * 1000
    mrr_start = random.choice([10, 15, 20, 25, 30]) * 1000
    mrr_growth_pct = random.choice([5, 8, 10, 12, 15])
    g = mrr_growth_pct / 100.0

    # Simulate exact month-by-month cash balance until cash <= 0 (cap at 60 months)
    balance = float(cash)
    mrr = float(mrr_start)
    months = 0
    while balance > 0 and months < 60:
        mrr = mrr * (1 + g) if months > 0 else mrr
        net_burn = max(0.0, gross_burn - mrr)
        if net_burn == 0.0:
            months = 60
            break
        balance -= net_burn
        months += 1

    # Ensure finite runway < 60 for clear numeric questions
    if months >= 60:
        cash = 360_000
        gross_burn = 80_000
        mrr_start = 10_000
        mrr_growth_pct = 5
        g = 0.05
        balance = float(cash)
        mrr = float(mrr_start)
        months = 0
        while balance > 0 and months < 60:
            mrr = mrr * (1 + g) if months > 0 else mrr
            net_burn = max(0.0, gross_burn - mrr)
            balance -= net_burn
            months += 1

    # Distractors:
    # 1. Ignoring MRR completely (cash / gross_burn)
    d1 = cash / gross_burn
    # 2. Ignoring MRR growth (static net burn = gross_burn - mrr_start)
    d2 = cash / max(1.0, gross_burn - mrr_start)
    # 3. Overestimating runway by +4 months
    d3 = months + 4

    fmt = lambda v: f"{round(v)} months"
    options, correct_str = _build_unique_options(float(months), [d1, d2, d3], fmt)

    question_text = (
        f"A seed-stage startup has ${cash:,} cash in the bank, a constant monthly gross burn of ${gross_burn:,}, "
        f"and Month 1 MRR of ${mrr_start:,} growing at {mrr_growth_pct}% per month. "
        f"In how many months will the startup run out of cash (reach $0 or below)?"
    )
    explanation = (
        f"Each month, Net Burn = Gross Burn (${gross_burn:,}) - MRR_t, where MRR grows {mrr_growth_pct}% monthly "
        f"from ${mrr_start:,}. Simulating monthly net burn against ${cash:,} cash exhausts the balance in Month {months}."
    )
    return {
        "question_text": question_text,
        "options": options,
        "correct_answer": correct_str,
        "explanation": explanation,
    }


def gen_cap_table_dilution() -> dict[str, Any]:
    """Generate a randomized Series A cap table & option pool dilution problem."""
    founder_shares = random.choice([4_000_000, 5_000_000, 8_000_000, 10_000_000])
    pre_money_m = random.choice([8, 10, 12, 15, 16, 20])
    investment_m = random.choice([2, 3, 4, 5, 6])
    pool_pct = random.choice([10, 12, 15, 20])

    post_money_m = pre_money_m + investment_m
    investor_frac = investment_m / post_money_m
    pool_frac = pool_pct / 100.0
    founder_pct = (1.0 - investor_frac - pool_frac) * 100.0

    # Distractors:
    # 1. Ignoring the post-money option pool expansion
    d1 = (1.0 - investor_frac) * 100.0
    # 2. Using investment / pre-money instead of investment / post-money
    d2 = (1.0 - (investment_m / pre_money_m) - pool_frac) * 100.0
    # 3. Diluting Series A investor pro-rata with the option pool
    d3 = (1.0 - investor_frac) * (1.0 - pool_frac) * 100.0

    fmt = lambda v: f"{v:.2f}%"
    options, correct_str = _build_unique_options(founder_pct, [d1, d2, d3], fmt)

    question_text = (
        f"Founders currently own 100% of a startup ({founder_shares:,} shares) with no existing option pool. "
        f"They raise a ${investment_m}M Series A at a ${pre_money_m}M pre-money valuation, and the term sheet "
        f"requires creating a {pool_pct}% post-money unallocated option pool (carved out of pre-money). "
        f"What is the founders' exact post-round ownership percentage?"
    )
    explanation = (
        f"Post-money valuation = ${pre_money_m}M + ${investment_m}M = ${post_money_m}M. "
        f"Series A investor ownership = ${investment_m}M / ${post_money_m}M = {investor_frac * 100:.2f}%. "
        f"With a {pool_pct}% post-money option pool, founders retain "
        f"100% - {investor_frac * 100:.2f}% - {pool_pct}% = {founder_pct:.2f}%."
    )
    return {
        "question_text": question_text,
        "options": options,
        "correct_answer": correct_str,
        "explanation": explanation,
    }


def gen_liquidation_waterfall() -> dict[str, Any]:
    """Generate a randomized M&A exit liquidation waterfall problem."""
    investment_m = random.choice([4.0, 5.0, 6.0, 8.0, 10.0])
    investor_pct = random.choice([20, 25, 30, 35])
    investor_frac = investor_pct / 100.0
    founder_frac = 1.0 - investor_frac
    exit_m = random.choice([12.0, 15.0, 20.0, 25.0, 30.0, 40.0, 50.0])
    pref_type = random.choice(["non-participating", "participating"])

    if pref_type == "non-participating":
        as_converted = investor_frac * exit_m
        investor_payout = max(min(exit_m, investment_m), as_converted)
        founder_payout = exit_m - investor_payout
        # Distractors:
        # 1. Treating as participating preferred
        rem = max(0.0, exit_m - investment_m)
        d1 = founder_frac * rem
        # 2. Pure pro-rata ignoring liquidation preference
        d2 = founder_frac * exit_m
        # 3. Subtracting 2x preference
        d3 = max(0.0, exit_m - 2 * investment_m)
        explanation = (
            f"With 1x non-participating preferred, the Series A investor takes the greater of their "
            f"${investment_m:.1f}M preference or {investor_pct}% as-converted (${as_converted:.2f}M) = ${investor_payout:.2f}M. "
            f"Common founders receive the remainder: ${exit_m:.1f}M - ${investor_payout:.2f}M = ${founder_payout:.2f}M."
        )
    else:
        pref_paid = min(exit_m, investment_m)
        remaining = max(0.0, exit_m - pref_paid)
        founder_payout = founder_frac * remaining
        # Distractors:
        # 1. Treating as non-participating preferred
        as_conv = investor_frac * exit_m
        d1 = exit_m - max(pref_paid, as_conv)
        # 2. Pure pro-rata ignoring 1x preference
        d2 = founder_frac * exit_m
        # 3. Giving founders remaining minus full preference again
        d3 = max(0.0, remaining - pref_paid)
        explanation = (
            f"With 1x participating preferred, the investor first receives ${pref_paid:.1f}M preference, "
            f"leaving ${remaining:.1f}M to be split pro-rata ({100 - investor_pct}% founders / {investor_pct}% investor). "
            f"Founders receive {100 - investor_pct}% * ${remaining:.1f}M = ${founder_payout:.2f}M."
        )

    fmt = lambda v: f"${v:.2f}M"
    options, correct_str = _build_unique_options(founder_payout, [d1, d2, d3], fmt)

    question_text = (
        f"A startup raised a ${investment_m:.1f}M Series A for {investor_pct}% ownership with a "
        f"1x {pref_type} liquidation preference (common founders hold {100 - investor_pct}%). "
        f"The company is acquired for ${exit_m:.1f}M. How much do the common founders receive?"
    )
    return {
        "question_text": question_text,
        "options": options,
        "correct_answer": correct_str,
        "explanation": explanation,
    }


GENERATOR_REGISTRY: dict[str, Callable[[], dict[str, Any]]] = {
    "gen_npv_irr": gen_npv_irr,
    "gen_wacc_capm": gen_wacc_capm,
    "gen_breakeven_cvp": gen_breakeven_cvp,
    "gen_littles_law": gen_littles_law,
    "gen_eoq": gen_eoq,
    "gen_confidence_interval": gen_confidence_interval,
    "gen_ltv_cac": gen_ltv_cac,
    "gen_burn_runway": gen_burn_runway,
    "gen_cap_table_dilution": gen_cap_table_dilution,
    "gen_liquidation_waterfall": gen_liquidation_waterfall,
}


def generate_by_key(generator_key: str) -> dict[str, Any]:
    """Dispatch a parameterized math generator by its registry key."""
    fn = GENERATOR_REGISTRY.get(generator_key)
    if fn is None:
        raise KeyError(f"Unknown math generator key: {generator_key}")
    return fn()
