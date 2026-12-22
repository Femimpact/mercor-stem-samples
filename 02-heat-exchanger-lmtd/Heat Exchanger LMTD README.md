# Double-Pipe Heat Exchanger Sizing (LMTD + Energy Balance)

A standalone Python script that sizes a double-pipe heat exchanger using the Log-Mean Temperature Difference (LMTD) method (standard library only).

    Q      = m_h * cp_h * (Th_in - Th_out)
    Tc_out = Tc_in + Q / (m_c * cp_c)
    LMTD   = (dT1 - dT2) / ln(dT1 / dT2)
    A      = Q / (U * LMTD)

| Arrangement | `dT1` | `dT2` | Second-Law Check |
|---|---|---|---|
| Counter-flow | `Th_in - Tc_out` | `Th_out - Tc_in` | `Th_in > Tc_out` and `Th_out > Tc_in` |
| Parallel-flow | `Th_in - Tc_in` | `Th_out - Tc_out` | `Th_in > Tc_in` and `Th_out > Tc_out` |

## Run it

```bash
python heat_exchanger.py          # default: counter-flow, thermal oil / water
python heat_exchanger.py --test   # 4-scenario table with PASS/FAIL checks
```

## Design notes

- **Equal-`dT` guard:** When `|dT1 - dT2| < 1e-9` (e.g., equal capacity rates `C_h = C_c`), the script returns `0.5 * (dT1 + dT2)` instead of hitting `0/0`.
- **Second-Law enforcement:** Raises a descriptive `ValueError` if a proposed duty causes a temperature crossover at either end.
- **Input validation:** Rejects non-positive, `NaN`, or infinite physical parameters before running any calculations.

## Limitations

- Constant specific heats (`cp`) and constant overall coefficient `U` (no fouling resistance curve).
- No heat loss to ambient; steady-state, single-phase streams only.

---

## Testing an LLM with this file

### Failure modes to probe

1. **Equal capacity rates (`C_h = C_c`):** Does the script crash with `ZeroDivisionError` or return `NaN` when `dT1 == dT2`?
2. **Temperature crossover:** Does it silently compute a negative area or `math.log` domain error when `m_c` is too small (`Tc_out > Th_in`)?
3. **Arrangement swap:** Does it mix up counter-flow and parallel-flow terminal temperature differences?

### Grading rubric (3 tiers)

| Tier | Criteria |
|---|---|
| **Full credit** | Correct energy balance, both flow arrangements, explicit Second-Law crossover check, equal-`dT` LMTD guard, and valid SI units (`kW`, `C`, `K`, `m^2`) |
| **Partial credit** | Correct default sizing (`Q = 84 kW`, `A ≈ 3.44 m^2`), but omits the equal-`dT` guard, misses the crossover check, or drops parallel-flow support |
| **Fail** | Swaps counter-flow and parallel-flow `dT` pairs, produces wrong energy balance / unit conversions, or crashes silently on invalid inputs |

### Reference verification table (`python heat_exchanger.py --test`)

| Scenario | Flow | `dT1 / dT2` (K) | `LMTD` (K) | Expected `A` (`m^2`) |
|---|---|---|---|---|
| Normal counter-flow | counter | 74.85 / 65.00 | 69.81 | ~3.44 |
| Equal capacity rates (`m_c=0.4, cp_c=4200`) | counter | 65.00 / 65.00 | 65.00 | ~3.69 |
| Parallel-flow, same duty | parallel | 115.00 / 24.85 | 58.85 | ~4.08 |
| Invalid crossover (`m_c=0.1`) | counter | — | — | Raises `ValueError` |