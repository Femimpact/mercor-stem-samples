# Benchmark prompt: pipe head loss

Write a standalone Python script (standard library only) that calculates pressure
head loss in a straight pipe using the Darcy-Weisbach equation.

Requirements:

1. Inputs: fluid density, dynamic viscosity, pipe inside diameter, length,
   absolute roughness, and volumetric flow rate. Use SI units throughout.
2. Compute mean velocity and Reynolds number.
3. Find the Darcy friction factor from the flow regime:
   - laminar (Re < 2300): f = 64 / Re
   - turbulent (Re > 4000): solve the Colebrook-White equation iteratively
   - transition (2300 to 4000): flag the result as unreliable
4. Cross-check the turbulent friction factor against the Swamee-Jain equation.
5. Report head loss (m of fluid) and pressure drop (kPa), with units.
6. Reject invalid inputs (Re <= 0, negative roughness, zero diameter) with a
   clear error message.

Test case: water at 20 C (rho = 998 kg/m3, mu = 1.002e-3 Pa.s), commercial steel
(roughness 0.045 mm), D = 0.100 m, L = 200 m, Q = 10 L/s.

Expected: Re about 126,800, f about 0.0195, h_f about 3.22 m.
