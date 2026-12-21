"""
Pipe head loss using the Darcy-Weisbach equation.

    h_f = f * (L / D) * V^2 / (2 g)

The friction factor f comes from the "Moody step": the same physics as the
Moody chart, but computed from equations instead of read off a graph.

    Laminar   (Re < 2300):  f = 64 / Re
    Turbulent (Re > 4000):  Colebrook-White, solved by iteration
    Cross-check:            Swamee-Jain explicit formula (should be within ~1%)

Usage:
    python pipe_head_loss.py          # default case: water in commercial steel
    python pipe_head_loss.py --test   # run the scenario table (4 cases)
"""

import argparse
import math

# ---------------------------------------------------------------------------
# 1. DEFAULT INPUTS  (water at 20 C in commercial steel)
# ---------------------------------------------------------------------------
RHO = 998.0         # density, kg/m^3
MU = 1.002e-3       # dynamic viscosity, Pa.s
EPSILON = 0.045e-3  # absolute roughness, m (0.045 mm, commercial steel)
D = 0.100           # inside diameter, m
L = 200.0           # pipe length, m
Q = 0.010           # volumetric flow rate, m^3/s (10 L/s)
G = 9.81            # gravity, m/s^2

# Regime limits on Reynolds number
RE_LAMINAR_MAX = 2300
RE_TURBULENT_MIN = 4000


# ---------------------------------------------------------------------------
# 2. INPUT VALIDATION
# ---------------------------------------------------------------------------
def _check_positive(name, value):
    if not value > 0:  # also catches NaN
        raise ValueError(f"{name} must be > 0, got {value}")


def _check_friction_inputs(re, rel_rough):
    """Clear error messages instead of a cryptic math.log10 failure."""
    _check_positive("Reynolds number", re)
    if not rel_rough >= 0:
        raise ValueError(f"relative roughness must be >= 0, got {rel_rough}")


# ---------------------------------------------------------------------------
# 3. BASIC FLOW QUANTITIES
# ---------------------------------------------------------------------------
def velocity(q, d):
    """Mean velocity V = Q / A, with A = pi * D^2 / 4."""
    _check_positive("diameter", d)
    _check_positive("flow rate", q)
    return q / (math.pi * d**2 / 4.0)


def reynolds(rho, v, d, mu):
    """Reynolds number Re = rho * V * D / mu."""
    _check_positive("density", rho)
    _check_positive("viscosity", mu)
    return rho * v * d / mu


# ---------------------------------------------------------------------------
# 4. THE MOODY STEP: friction factor f
# ---------------------------------------------------------------------------
def swamee_jain(re, rel_rough):
    """Explicit approximation of Colebrook (valid roughly Re 5e3-1e8)."""
    _check_friction_inputs(re, rel_rough)
    return 0.25 / (math.log10(rel_rough / 3.7 + 5.74 / re**0.9)) ** 2


def colebrook(re, rel_rough, tol=1e-10, max_iter=100):
    """
    Solve Colebrook-White by fixed-point iteration:

        1/sqrt(f) = -2 log10( (eps/D)/3.7 + 2.51 / (Re * sqrt(f)) )

    f appears on both sides, so we guess f, plug it in, get a better f,
    and repeat until it stops changing. The starting guess comes from
    Swamee-Jain; a bad guess (0 or negative) would divide by zero or take
    the log of a negative number.
    """
    _check_friction_inputs(re, rel_rough)
    f = swamee_jain(re, rel_rough)  # good starting guess
    for _ in range(max_iter):
        rhs = -2.0 * math.log10(rel_rough / 3.7 + 2.51 / (re * math.sqrt(f)))
        if rhs == 0.0:
            # Only possible for absurd roughness (eps/D near 3.7 or more)
            raise ValueError("Colebrook has no solution for these inputs; "
                             "check that roughness is much smaller than diameter")
        f_new = 1.0 / rhs**2
        if abs(f_new - f) < tol:
            return f_new
        f = f_new
    raise RuntimeError("Colebrook iteration did not converge")


def friction_factor(re, rel_rough):
    """Pick the right equation for the flow regime. Returns (f, regime)."""
    _check_friction_inputs(re, rel_rough)
    if re < RE_LAMINAR_MAX:
        return 64.0 / re, "laminar"
    if re <= RE_TURBULENT_MIN:
        # Transition zone: flow is unstable and no correlation is validated
        # here. Colebrook is used only as a fallback estimate, not as a
        # validated result, so the regime is flagged as unreliable.
        return colebrook(re, rel_rough), "transition (unreliable)"
    return colebrook(re, rel_rough), "turbulent"


# ---------------------------------------------------------------------------
# 5. DARCY-WEISBACH
# ---------------------------------------------------------------------------
def head_loss(f, length, d, v, g):
    """h_f = f * (L/D) * V^2 / (2g), in metres of fluid."""
    return f * (length / d) * v**2 / (2.0 * g)


# ---------------------------------------------------------------------------
# 6. FULL CALCULATION
# ---------------------------------------------------------------------------
def solve(rho, mu, epsilon, d, length, q, g=G):
    """Run the whole chain and return every intermediate result."""
    _check_positive("pipe length", length)
    _check_positive("gravity", g)
    if not epsilon >= 0:
        raise ValueError(f"roughness must be >= 0, got {epsilon}")

    v = velocity(q, d)
    re = reynolds(rho, v, d, mu)
    rel_rough = epsilon / d
    f, regime = friction_factor(re, rel_rough)
    hf = head_loss(f, length, d, v, g)
    return {
        "V": v,
        "Re": re,
        "rel_rough": rel_rough,
        "f": f,
        "regime": regime,
        "hf": hf,
        "dP": rho * g * hf,  # pressure drop, Pa (note: rho * g * h_f)
    }


def report(title, rho, mu, epsilon, d, length, q):
    r = solve(rho, mu, epsilon, d, length, q)
    print(f"--- {title} ---")
    print(f"Inputs   : D={d:.4f} m, L={length:.1f} m, Q={q * 1000:.3f} L/s, "
          f"eps={epsilon * 1000:.4f} mm")
    print(f"Flow     : V={r['V']:.3f} m/s, Re={r['Re']:,.0f}, "
          f"eps/D={r['rel_rough']:.5f}, regime={r['regime']}")
    print(f"Friction : f={r['f']:.5f}", end="")

    # Cross-check against Swamee-Jain (only meaningful for turbulent flow)
    if r["Re"] > RE_TURBULENT_MIN:
        f_sj = swamee_jain(r["Re"], r["rel_rough"])
        diff = abs(r["f"] - f_sj) / r["f"] * 100
        print(f"  (Swamee-Jain {f_sj:.5f}, diff {diff:.2f}%)")
        if diff > 1.0:
            print("WARNING: methods differ by more than 1%, check inputs.")
    else:
        print("  (no Swamee-Jain cross-check outside turbulent flow)")

    print(f"Result   : h_f={r['hf']:.3f} m of fluid, dP={r['dP'] / 1000:.2f} kPa")
    if r["regime"].startswith("transition"):
        print("NOTE: Re is in the transition zone; treat f with caution.")
    print()
    return r


# ---------------------------------------------------------------------------
# 7. SCENARIO TABLE  (run with --test)
# ---------------------------------------------------------------------------
# Each row: title, rho, mu, epsilon, D, L, Q
SCENARIOS = [
    ("Laminar oil",
     870.0, 0.050, 0.045e-3, 0.050, 100.0, 0.0005),
    ("Transitional water",
     998.0, 1.002e-3, 0.045e-3, 0.050, 100.0, 1.18e-4),
    ("Turbulent water, commercial steel",
     998.0, 1.002e-3, 0.045e-3, 0.100, 200.0, 0.010),
    ("High-roughness corroded pipe (eps = 3 mm)",
     998.0, 1.002e-3, 3.0e-3, 0.100, 200.0, 0.010),
]


def run_scenarios():
    print("=== Scenario table ===\n")
    for row in SCENARIOS:
        report(*row)


def main():
    parser = argparse.ArgumentParser(description="Darcy-Weisbach head loss")
    parser.add_argument("--test", action="store_true",
                        help="run the four-scenario table instead of the default case")
    args = parser.parse_args()

    if args.test:
        run_scenarios()
    else:
        report("Default: water in commercial steel", RHO, MU, EPSILON, D, L, Q)


if __name__ == "__main__":
    main()
