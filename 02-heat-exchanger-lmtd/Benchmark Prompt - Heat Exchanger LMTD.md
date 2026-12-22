# Benchmark prompt: double-pipe heat exchanger sizing (LMTD)

Write a standalone Python script (standard library only) that sizes a double-pipe heat exchanger using the Log-Mean Temperature Difference (LMTD) method.

Requirements:

1. Inputs: hot-side mass flow rate (`m_h`), specific heat (`cp_h`), inlet temperature (`Th_in`), outlet temperature (`Th_out`); cold-side mass flow rate (`m_c`), specific heat (`cp_c`), inlet temperature (`Tc_in`); overall heat transfer coefficient (`U`); and flow arrangement (`counter` or `parallel`). Use SI units throughout (`kg/s`, `J/(kg.K)`, `C`, `W/(m^2.K)`).
2. Compute the heat duty `Q` (W and kW) from the hot side and the cold-side outlet temperature `Tc_out` (assuming no heat loss to ambient).
3. Perform a Second-Law temperature-crossover check for the chosen flow arrangement:
   - counter-flow: `Th_in > Tc_out` and `Th_out > Tc_in`
   - parallel-flow: `Th_in > Tc_in` and `Th_out > Tc_out`
   Reject any crossover with a clear `ValueError`.
4. Compute the terminal temperature differences (`dT1`, `dT2`) and the LMTD:
   - Handle the equal-`dT` limit cleanly (`|dT1 - dT2| < 1e-9` must return the mean/common value instead of dividing by zero).
5. Compute the required heat transfer area `A = Q / (U * LMTD)` in `m^2`.
6. Reject invalid inputs (non-positive or non-finite flow rates, `cp`, `U`; `Th_in <= Th_out`; `Th_in <= Tc_in`) with a clear `ValueError`.

Test case (counter-flow, hot thermal oil cooled by water):
- `m_h = 0.8 kg/s`, `cp_h = 2100 J/(kg.K)`, `Th_in = 140 C`, `Th_out = 90 C`
- `m_c = 0.5 kg/s`, `cp_c = 4184 J/(kg.K)`, `Tc_in = 25 C`
- `U = 350 W/(m^2.K)`

Expected: `Q = 84.0 kW`, `Tc_out ≈ 65.15 C`, `LMTD ≈ 69.81 K`, `A ≈ 3.44 m^2`.