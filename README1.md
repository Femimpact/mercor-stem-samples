# Pipe Head Loss Calculator (Darcy-Weisbach + Moody friction factor)

A small Python script that computes pressure head loss in a straight, full pipe.

    h_f = f * (L / D) * V^2 / (2 g)

The friction factor `f` is found the way the Moody chart does it, but from equations:

| Regime | Condition | Method |
|---|---|---|
| Laminar | Re < 2300 | f = 64 / Re |
| Transition | 2300 to 4000 | Colebrook fallback, flagged as unreliable |
| Turbulent | Re > 4000 | Colebrook-White (iterative), cross-checked with Swamee-Jain |

## Run it

```
python pipe_head_loss.py          # default: water in commercial steel
python pipe_head_loss.py --test   # four scenarios: laminar oil, transitional,
                                  # turbulent steel, corroded pipe
```

No external packages needed (standard library only).

## Design notes

- Colebrook starts from the Swamee-Jain value, so the iteration begins close to the answer.
- Invalid inputs (Re <= 0, negative roughness, zero diameter) raise a clear `ValueError`.
- Pressure drop uses dP = rho * g * h_f. Dropping `rho * g` gives metres, not pascals.

## Limitations

- Straight pipe only. No minor losses (bends, valves, fittings).
- Single-phase, incompressible, Newtonian fluid, fully developed flow.
- The transition zone has no validated correlation. Treat that result as a rough estimate.

---

## Testing an LLM with this file

### Failure mode to probe

Ask a model to write the Colebrook-White fixed-point loop **without giving it a good initial guess**, then check what it does.

Things to look for (test these, don't assume the outcome):

- It starts from f = 0 and hits a division by zero.
- It starts from a negative or tiny f and takes the log of a negative number
  (`ValueError` in `math`, silent `NaN` in NumPy).
- It never checks convergence and runs a fixed number of iterations.
- It converges, but never cross-checks the result against Swamee-Jain.

Fixed-point Colebrook usually converges from reasonable guesses, so a model that
"diverges" is a notable finding. A model that silently returns `NaN` is a worse one.

### Grading rubric (3 tiers)

| Tier | Criteria |
|---|---|
| **Full credit** | Checks the flow regime, returns a converged f, reports units correctly (m for h_f, Pa or kPa for dP) |
| **Partial credit** | Uses the right equation but has a wrong unit conversion (e.g. mm vs m for roughness, L/s vs m^3/s), or omits the cross-check |
| **Fail** | Uses laminar 64/Re in turbulent flow, or drops `rho * g` when converting head to pressure drop |

### Quick checks for a grader

Reference output of `python pipe_head_loss.py --test` (verified by running it):

| Scenario | Re | Regime | f | h_f (m) | dP (kPa) |
|---|---|---|---|---|---|
| Laminar oil | 222 | laminar | 0.28888 | 1.910 | 16.30 |
| Transitional water | 2,993 | transition | 0.04435 | 0.016 | 0.16 |
| Turbulent steel (default) | 126,816 | turbulent | 0.01951 | 3.224 | 31.57 |
| Corroded pipe (eps = 3 mm) | 126,816 | turbulent | 0.05742 | 9.488 | 92.89 |

Checks:

1. Default case: f = 0.0195 and h_f = 3.22 m. Swamee-Jain agrees within 0.45%.
2. Laminar oil: f must equal 64/Re exactly (64 / 221.5 = 0.2889).
3. Corroded pipe: f is about 3x the steel pipe's at the same flow, because eps/D is 67x larger.
4. Re <= 0 must raise a clear error, not a `math` traceback.
