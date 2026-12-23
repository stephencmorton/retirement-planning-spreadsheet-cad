# Macro-less operation: plan and status

## Summary

The workbook currently needs VBA for two jobs:

1. **Tax lookup.** The `interpolate()` user-defined function (VBA `Module1`) is called about 800 times to evaluate progressive tax from a bracket table.
2. **Gross-up iteration.** The `CopyTaxRate1` macro repeatedly copies tax and RRSP estimates back into input columns until they settle. The tax depends on withdrawals, and withdrawals depend on tax, so the model is circular and the macro breaks the cycle.

The proposed replacement has three parts:

- **Lookup:** a plain `SUMPRODUCT` formula over the bracket table, using marginal-rate differences:
  `tax(x) = SUMPRODUCT((x > T) * (x - T) * dR)`, where `T` are thresholds starting at 0 and `dR` is the change in marginal rate at each threshold. This is exact for any number of brackets and needs no VBA.
- **Gross-up:** solve the other way round. Net income `G - tax(G)` is piecewise linear and increasing. Precompute net income at each breakpoint, locate the target with `MATCH`, and interpolate. This removes the loop, so there is no circular reference and no macro.
- **Tax data:** keep the existing single base-year table, extrapolated by CPI (`HQ26` is the base year, `B15` the inflation rate, `B7` the start year). Annual maintenance is unchanged.

If all three parts work, the workbook can be saved as `.xlsx` and the Iterate Tax Rates button is no longer needed.

## Details

### 1. Lookup formula

- Replaces `interpolate($CE7/$AX7, HQ7:HQ13, HS7:HS13, 7)` (federal) and the nine-point provincial equivalent.
- Needs one helper column of thresholds and one of marginal-rate differences per table, or can use the existing table cells with a `dR` helper row.
- Handles incomes below the first threshold, exactly at thresholds, and above the last threshold (the final slope continues).
- Ontario is already expressed as effective marginal rates (surtax folded in), so no special case is needed.

### 2. Gross-up solve

- Input: after-tax target `N` for the year.
- Breakpoints: all thresholds for federal and provincial tax, plus any points where credits make tax cross zero (the workbook floors tax at zero, which adds a kink).
- Output: gross income `G` with `G - tax(G) = N`.
- Non-circular: `N` and the table are inputs; `G` is a formula.

### 3. Known complications

- **Withdrawals.** Account withdrawals depend on required gross income. Caps and minimums (RRIF and LIF minimums, maximums, account balances, zero weights) add further kinks, so the relationship is piecewise linear with more breakpoints than tax alone. A single-stream solve is not enough.
- **Other income.** CPP, OAS, DB pension and dividend credits enter taxable income. OAS clawback uses the previous year's income (lagged), so it does not create a circular reference.
- **Options for the withdrawal interaction:**
  - (a) Closed form including the withdrawal breakpoints. Exact, but the most complex to build and maintain.
  - (b) A fixed number of refinement passes (three to five) in helper columns. Exact in practice, with more columns.
  - (c) Excel iterative calculation with a circular reference. No macro, but convergence is not guaranteed and errors can persist.

### 4. Consequences

- VBA is removed, so the `.xlsm` requirement in the maintenance brief no longer applies. That needs an explicit decision.
- The Iterate Tax Rates button and its instructions are removed.
- Results change slightly, because the solve is exact rather than stopping at the $500 aggregate tolerance. This must be documented and compared.

## What has been proven

Evidence gathered with Python and headless LibreOffice. LibreOffice is a cross-check, not Excel.

- **Tax lookup matches the workbook (federal and New Brunswick).** At six incomes from $0 to $2,000,000 (including the bracket thresholds and above $1,000,000), the prototype's progressive tax equals the workbook's `IE8`, `IE10`, `IE12`, `IE14` and `IE16` to four decimal places, after a full recalculation.
- **Reverse solve is exact in Python.** For 200 random after-tax targets, the gross income found by bisection gives `G - tax(G)` equal to the target to within 1e-6. The net function is monotone on the tested grid.
- **Structure.** The tax-table rows in both person sheets match in value and formula (test added). Padding rows above each schedule repeat the schedule's top rate (test added). Cached values of simple reference formulas match their targets (test added).
- **Stale cached values were found and corrected.** The federal basic personal amount summary and PEI padding rates showed out-of-date cached values. These were corrected to what Excel would compute. This also shows that any check reading cached values must recalculate first.

## What has not been proven

- **Excel formulas.** No version of the `SUMPRODUCT` lookup or the reverse solve has been written into a spreadsheet and recalculated. The prototype is Python only.
- **Other jurisdictions.** Only federal and New Brunswick were compared. Twelve jurisdictions remain, including the Newfoundland and Labrador nine-point case.
- **Ontario surtax.** The effective-rate table is consistent with a direct surtax calculation with the basic personal credit only (within $0.09 for $0 to $300,000). The age credit effect on the breakpoints is not quantified.
- **Withdrawal interaction and full forecast.** Not tested. This includes RRIF and LIF minimums and maximums, account depletion, zero weights, OAS clawback and CPP timing, DB pensions and pension splitting, survivor benefits, and the estate calculation.
- **Equivalence with the macro.** The new solve has not been compared against `CopyTaxRate1` on full retirement scenarios, so the size and direction of the result changes are unknown.
- **Performance and robustness.** Recalculation time, behaviour with extreme inputs (zero income, negative net, very large balances), and error propagation are untested.
- **User experience.** Nothing has been checked against the Instructions sheet, buttons, or charts.

## What is needed to prove it as a solution

1. **Build the formulas.** Implement the `SUMPRODUCT` lookup and the breakpoint solve in a small macro-free workbook. Recalculate in Excel if available, otherwise LibreOffice, and compare with the Python prototype for all 14 jurisdictions at boundaries and at random incomes.
2. **Ontario and other special cases.** Compare the Ontario surtax table, including the age credit, with a direct surtax calculation. Check Newfoundland and Labrador's nine-point schedule.
3. **Choose the withdrawal approach.** Pick option (a), (b) or (c) above, and document why. Build it into a copy of the person sheets.
4. **Scenario regression.** Using a fixed set of scenarios (for example: employment only, retirement with CPP and OAS, RRSP and LIRA withdrawals with minimums, depletion, survivor, estate), run the current workbook with `Iterate Tax Rates` in Excel and record the outputs. Run the macro-less version and compare annual tax, withdrawals, balances and net income. Set and justify tolerances.
5. **Explain differences.** Quantify the difference from the $500 tolerance. Confirm that any change is an improvement, not a regression.
6. **Edge cases.** Test zero and negative net targets, zero withdrawal weights, depletion, RRIF minimums above desired income, and very high incomes.
7. **Tests.** Add unit tests for the formulas and scenario regression tests to the repository, and update `AGENTS.md`, `CONTRIBUTING.md` and the Instructions sheet.
8. **Decide the packaging.** If VBA is removed, confirm that saving as `.xlsx` is acceptable, and update the maintenance brief's preservation requirement.
9. **Excel verification.** Open in Excel, check for repair prompts, recalculate, and confirm the results from step 4 hold in Excel itself. LibreOffice results alone are not sufficient.

## Status

Feasibility of the tax-lookup and single-stream solve is supported for two jurisdictions. The withdrawal interaction, the full forecast and Excel verification remain open. The next step is step 1 above, followed by a decision on how to handle withdrawals (step 3) before building anything into the production workbook.
