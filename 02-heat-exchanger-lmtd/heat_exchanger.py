"""
Double-pipe heat exchanger sizing with the LMTD method (standard library only).

Given both streams' flow rates, specific heats and inlet/outlet temperatures on
the hot side, plus the overall coefficient U, the script finds:

    Q      = m_h * cp_h * (Th_in - Th_out)         heat duty, W
    Tc_out = Tc_in + Q / (m_c * cp_c)              cold outlet temperature, C
    LMTD   = (dT1 - dT2) / ln(dT1 / dT2)           log-mean temperature difference, K
    A      = Q / (U * LMTD)                        required area, m^2

Terminal temperature differences depend on the flow arrangement:

    counter-flow:  dT1 = Th_in  - Tc_out,   dT2 = Th_out - Tc_in
    parallel-flow: dT1 = Th_in  - Tc_in,    dT2 = Th_out - Tc_out

Usage:
    python heat_exchanger.py          # default case (counter-flow, hot oil / water)
    python heat_exchanger.py --test   # run the scenario table with PASS/FAIL checks
"""

import argparse
import math
import sys

# Below this, dT1 and dT2 are treated as equal and the LMTD limit is used.
EQUAL_DT_TOL = 1e-9


# ---------------------------------------------------------------------------
# 1. INPUT VALIDATION
# ---------------------------------------------------------------------------
def _check_positive(name, value):
    """Reject zero, negative, NaN and infinite values with a clear message."""
    if not (isinstance(value, (int, float)) and math.isfinite(value) and value > 0):
        raise ValueError(f"{name} must be a positive finite number, got {value!r}")


def validate_inputs(m_h, cp_h, th_in, th_out, m_c, cp_c, tc_in, u):
    """Check every input before any physics is done."""
    _check_positive("hot mass flow m_h (kg/s)", m_h)
    _check_positive("hot specific heat cp_h (J/kg.K)", cp_h)
    _check_positive("cold mass flow m_c (kg/s)", m_c)
    _check_positive("cold specific heat cp_c (J/kg.K)", cp_c)
    _check_positive("overall coefficient U (W/m^2.K)", u)
    for name, t in (("Th_in", th_in), ("Th_out", th_out), ("Tc_in", tc_in)):
        if not math.isfinite(t):
            raise ValueError(f"{name} must be a finite temperature, got {t!r}")
    if not th_in > th_out:
        raise ValueError(
            f"hot stream must cool down: Th_in ({th_in}) must be > Th_out ({th_out})"
        )
    if not th_in > tc_in:
        raise ValueError(
            f"hot inlet ({th_in}) must be hotter than cold inlet ({tc_in})"
        )


# ---------------------------------------------------------------------------
# 2. ENERGY BALANCE
# ---------------------------------------------------------------------------
def heat_duty(m_h, cp_h, th_in, th_out):
    """Q = m_h * cp_h * (Th_in - Th_out), in watts."""
    return m_h * cp_h * (th_in - th_out)


def cold_outlet_temp(q, m_c, cp_c, tc_in):
    """Tc_out = Tc_in + Q / (m_c * cp_c), assuming no heat loss to ambient."""
    return tc_in + q / (m_c * cp_c)


# ---------------------------------------------------------------------------
# 3. SECOND-LAW CROSSOVER CHECK
# ---------------------------------------------------------------------------
def check_no_crossover(th_in, th_out, tc_in, tc_out, flow="counter"):
    """
    Heat only flows from hot to cold, so the hot stream must stay hotter than
    the cold stream at both ends of the exchanger.

        counter-flow:  Th_in > Tc_out  and  Th_out > Tc_in
        parallel-flow: Th_in > Tc_in   and  Th_out > Tc_out

    Raises ValueError if the specified duty would need a temperature crossover.
    """
    if flow == "counter":
        pairs = (("Th_in", th_in, "Tc_out", tc_out),
                 ("Th_out", th_out, "Tc_in", tc_in))
    elif flow == "parallel":
        pairs = (("Th_in", th_in, "Tc_in", tc_in),
                 ("Th_out", th_out, "Tc_out", tc_out))
    else:
        raise ValueError(f"flow must be 'counter' or 'parallel', got {flow!r}")

    for hot_name, hot, cold_name, cold in pairs:
        if not hot > cold:
            raise ValueError(
                f"Second-Law violation (temperature crossover) in {flow}-flow: "
                f"{hot_name} = {hot:.2f} C is not above {cold_name} = {cold:.2f} C. "
                f"This duty is impossible with these flow rates; "
                f"increase the cold-side capacity rate m_c * cp_c."
            )


# ---------------------------------------------------------------------------
# 4. LMTD WITH EQUAL-dT GUARD
# ---------------------------------------------------------------------------
def lmtd(dt1, dt2):
    """
    Log-mean temperature difference.

    When dT1 == dT2 the formula is 0/0, but its limit is simply dT1. So if
    |dT1 - dT2| < 1e-9 we return the mean of the two instead of dividing.
    """
    if not (dt1 > 0 and dt2 > 0):
        raise ValueError(
            f"both terminal temperature differences must be > 0 K, "
            f"got dT1 = {dt1}, dT2 = {dt2}"
        )
    if abs(dt1 - dt2) < EQUAL_DT_TOL:
        return 0.5 * (dt1 + dt2)
    return (dt1 - dt2) / math.log(dt1 / dt2)


# ---------------------------------------------------------------------------
# 5. FULL DESIGN CALCULATION
# ---------------------------------------------------------------------------
def design(m_h, cp_h, th_in, th_out, m_c, cp_c, tc_in, u, flow="counter"):
    """Run the whole chain and return every intermediate result in a dict."""
    validate_inputs(m_h, cp_h, th_in, th_out, m_c, cp_c, tc_in, u)

    q = heat_duty(m_h, cp_h, th_in, th_out)
    tc_out = cold_outlet_temp(q, m_c, cp_c, tc_in)
    check_no_crossover(th_in, th_out, tc_in, tc_out, flow)

    if flow == "counter":
        dt1, dt2 = th_in - tc_out, th_out - tc_in
    else:  # parallel (already validated by check_no_crossover)
        dt1, dt2 = th_in - tc_in, th_out - tc_out

    dt_lm = lmtd(dt1, dt2)
    return {
        "Q": q, "Tc_out": tc_out, "dT1": dt1, "dT2": dt2,
        "LMTD": dt_lm, "A": q / (u * dt_lm),
    }


def report(title, flow="counter", **kw):
    r = design(flow=flow, **kw)
    print(f"--- {title} ({flow}-flow) ---")
    print(f"Duty Q     : {r['Q'] / 1000:.2f} kW")
    print(f"Tc_out     : {r['Tc_out']:.2f} C")
    print(f"dT1 / dT2  : {r['dT1']:.2f} K / {r['dT2']:.2f} K")
    print(f"LMTD       : {r['LMTD']:.2f} K")
    print(f"Area A     : {r['A']:.3f} m^2")
    return r


# ---------------------------------------------------------------------------
# 6. DEFAULT CASE AND SCENARIO TABLE
# ---------------------------------------------------------------------------
# Hot thermal oil cooled by water.
BASE = dict(m_h=0.8, cp_h=2100.0, th_in=140.0, th_out=90.0,
            m_c=0.5, cp_c=4184.0, tc_in=25.0, u=350.0)

# Each row: (title, flow, input overrides, expected A in m^2 or None, expect error?)
SCENARIOS = [
    ("Normal counter-flow", "counter", {}, 3.44, False),
    # m_c * cp_c = 0.4 * 4200 = 1680 = m_h * cp_h, so dT1 == dT2 == 65 K
    ("Equal capacity rates (dT1 = dT2)", "counter",
     dict(m_c=0.4, cp_c=4200.0), 84000 / (350 * 65), False),
    ("Parallel-flow, same duty", "parallel", {}, 4.08, False),
    # Cold flow so small that Tc_out would be about 226 C, above Th_in
    ("Invalid: temperature crossover", "counter", dict(m_c=0.1), None, True),
]


def run_scenarios():
    print("=== Scenario table ===\n")
    failures = 0
    for title, flow, overrides, expected_a, expect_error in SCENARIOS:
        kw = {**BASE, **overrides}
        try:
            r = report(title, flow=flow, **kw)
            if expect_error:
                status = "FAIL (expected a ValueError)"
            elif abs(r["A"] - expected_a) / expected_a < 0.005:
                status = f"PASS (expected about {expected_a:.2f} m^2)"
            else:
                status = f"FAIL (expected about {expected_a:.2f} m^2)"
        except ValueError as err:
            print(f"--- {title} ({flow}-flow) ---")
            print(f"ValueError : {err}")
            status = "PASS (error raised as expected)" if expect_error else "FAIL (unexpected error)"
        print(f"Check      : {status}\n")
        failures += status.startswith("FAIL")
    print(f"{len(SCENARIOS) - failures}/{len(SCENARIOS)} scenarios passed")
    return failures


def main():
    parser = argparse.ArgumentParser(description="LMTD heat exchanger sizing")
    parser.add_argument("--test", action="store_true",
                        help="run the four-scenario table with PASS/FAIL checks")
    args = parser.parse_args()

    if args.test:
        sys.exit(1 if run_scenarios() else 0)
    report("Default: thermal oil cooled by water", **BASE)


if __name__ == "__main__":
    main()
