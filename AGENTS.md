# AI Contributor Guide: Workbook Structure

This document is an implementation map for AI coding agents. The human tax-data update instructions are in `CONTRIBUTING.md`.

## Workbook package

`Retirement-Forecaster.xlsm` is a macro-enabled Excel workbook. It contains five worksheets and six chart sheets (ten chart objects). Preserve the `.xlsm` format, VBA project, worksheet relationships, chart sheets, charts, buttons, controls, styles, and names when editing.

| Sheet | Role |
| --- | --- |
| `Instructions` | Workbook usage, inputs, feature descriptions, and compromises. |
| `Inputs_Summary` | Main user interface, assumptions/controls, summary results, and charts. Yellow cells are user inputs. |
| `Person1` | Annual forecast, income tax, account contribution and withdrawal calculations for Person 1. |
| `Person2` | Mirrored annual forecast for Person 2. Keep matching logic aligned with `Person1`. |
| `Both` | Combined forecast/results for the household. |
| `Both_Inc`, `Both_Accts`, `P1_Inc`, `P1_Accts`, `P2_Inc`, `P2_Accts` | Chart sheets for combined, Person 1, and Person 2 income/account views. |

## Calculation flow

1. User inputs and assumption controls live on `Inputs_Summary` and are linked into `Person1` and `Person2`.
2. Each person sheet calculates an annual forecast in rows 7:86. Columns represent life stage, income, expenses, tax, contributions, account withdrawals, balances, and checks.
3. The person sheets produce income, tax, RRSP/TFSA room, withdrawals, and account-balance schedules. `Both` combines the two person forecasts.
4. Summary cells and chart sheets display these results. Charts are not a separate calculation engine.

Do not treat cached formula values as a recalculation result. The workbook requests a full recalc on open, but only Excel can validate this workbook's VBA UDF and macros.

The tool is for forward planning only, not retrospective analysis. It stores one tax table for a base year and extrapolates all other years from it. Do not add per-year tax tables.

## Tax tables and calculations

Tax source tables are in both `Person1` and `Person2`, mainly columns HR:IE and rows 29:64. In the jurisdiction columns, the table order is federal (HR), Newfoundland and Labrador (HS), Prince Edward Island (HT), Nova Scotia (HU), New Brunswick (HV), Quebec (HW), Ontario (HX), Manitoba (HY), Saskatchewan (HZ), Alberta (IA), British Columbia (IB), Yukon (IC), Northwest Territories (ID), and Nunavut (IE). The wider `HR:IH` region also contains adjacent helper/support columns.

Important rows include:

- 29:38: bracket thresholds.
- 42:50: rates associated with the threshold schedule (some schedules use fewer than all rows).
- 55: non-refundable tax-credit rates.
- 57: basic personal amounts.
- 58: age amounts.
- 60: federal age-amount clawback threshold; provincial use of the federal threshold is a documented compromise.
- 61: age-amount clawback rate.

The main annual tax formulas are on the person sheets. Federal tax uses `Interpolate` with the helper ranges `HQ7:HQ13` and `HS7:HS13` (seven points). Provincial tax uses the nine-point helper ranges `HQ150:HQ158` and `HS150:HS158`. That helper selects the jurisdiction's source threshold/rate data and builds cumulative tax values, allowing the complete Newfoundland and Labrador schedule to fit. Do not extend ranges into occupied cells or change the number of points without checking formulas in both person sheets.

`CE` is taxable income. `CH` calculates federal tax; `CI` calculates provincial tax. These formulas subtract represented non-refundable credits and dividend credits. Interest, grossed-up eligible dividends, non-eligible dividend amounts/credits, and taxable capital gains are represented in the existing formulas. Documented omissions include pension income credits, Ontario health premium and certain territorial amounts, and federal/Yukon employment credits. Do not silently add or remove a tax feature.

Tax-table base year is `HQ26` (currently 2025). Do not infer 2026 tax rates from the repository README's statement that an update was made in 2026.

The workbook holds one tax table. Thresholds and credit amounts for other years are CPI-extrapolated from the base year, using the inflation input `$B$15` and the start year `$B$7`. Tax rates are held at the table values. An annual update replaces the single table and changes `HQ26`; do not add a table for each year.

Deriving the table rates and breakpoints:

- Non-refundable credit rate (row 55) follows the jurisdiction's applicable lowest credit rate. Alberta's 2025 rate is 8%; `IA55` is 8% in the current maintained build.
- Most provinces: the table holds official thresholds and rates. Check against the official schedule, including any tax-reduction or surtax notes.
- Ontario: the table holds effective marginal rates, not official ones. Ontario surtax is 20% of basic provincial tax above $5,710 plus 36% above $7,307, where basic tax is after the non-refundable credits (basic personal amount x 5.05%). Between the surtax thresholds the rate is the base rate x 1.2; above $7,307 it is base rate x 1.56.
- The Ontario breakpoints `HX31` (93,132) and `HX33` (109,727) are where basic tax reaches $5,710 and $7,307 after the basic personal credit. They are not official brackets. Do not replace them with the official thresholds (105,775, 150,000); the table would then be wrong.
- Check: with only the basic personal credit, the workbook's Ontario table matches a direct surtax calculation within $0.09 for incomes from $0 to $300,000. Recompute breakpoints with the same method when the basic personal amount or surtax thresholds change. The surtax thresholds are not CPI-indexed, but the table breakpoints are. During extrapolation the breakpoints therefore drift away from the fixed surtax thresholds.
- The age credit also changes basic tax and so the breakpoints; this effect is not quantified.
- Age amount clawback: `CF` scales the provincial age amount by the Federal fraction, `1 - 0.15 x (income - HS60) / HX9`, with the Federal threshold and amount. Official provincial thresholds differ (see README Compromises). Changing this needs per-province thresholds in the `CI` formula on both person sheets.

## RRSP contribution limit and room

The year/maximum table is `HK7:HL87` on both person sheets. The current maintained workbook has published RRSP maximums for 2025–2028 in rows 22–25: $32,490, $33,810, $35,390, and $36,390. Rows 26 onward are CPI projections from 2028 using the workbook's CPI assumption. This table is separate from the tax table and does not use `HQ26` as its base year.

The room calculation uses the existing 18% earned-income cap, annual dollar maximum, pension adjustment, and unused-room carry-forward formulas. The maximum annual limit is not the same as a person's actual deduction limit. Avoid changing this logic without reproducing a defect and testing it separately.

## VBA and named ranges

The VBA project contains:

- `Interpolate` and `Interpolate2`: variable-count lookup/interpolation functions.
- `CopyTaxRate1`: copies calculated tax/RRSP values back into forecast estimates through repeated iterations.
- `CopyTaxRate2`: one-pass copy routine.

Workbook names used by the iteration macros include `Flag1`, `Relax1`, `RelaxAuto1`, `P1_ActTR`, `P1_EstTR`, `P1_ActRRSP`, `P1_EstRRSP`, and equivalent `P2_...` names. These named ranges connect macro updates to annual person-sheet rows 7:86.

`CopyTaxRate1` currently decides convergence using aggregate tax and RRSP differences with a $500 threshold. Annual errors can cancel. No proposed VBA repair is included or tested. Do not claim macro repair or button testing without opening, compiling, recalculating, and running it in Excel. If the iteration is replaced, document the replacement in this section and in the Calculation flow.

## Preservation and verification workflow

- Work on a separate copy and keep the root workbook unchanged unless the maintainer explicitly authorizes replacing it.
- Do not save an `.xlsm` with `openpyxl`; it is used read-only in this project. Use a package-preserving method and compare all changed OOXML parts against the original.
- Keep Person1 and Person2 aligned. Review formulas and inputs on both sheets after every change.
- Preserve charts, chart sheets, controls, names, VBA, formatting, and workbook relationships.
- Run all automated reference and package checks from the root:

```sh
python3 -m pip install -r tests/requirements.txt
python3 -m unittest discover -s tests -v
```

These Python checks cover reference values, formula structure, and package preservation. They do not calculate Excel formulas, compile VBA, invoke buttons, or test retirement scenarios in Excel. Report those limits plainly.

Lessons from verifying the maintenance build:

- Do not re-serialize workbook XML with `xml.etree.ElementTree`. It can rename namespace prefixes and drop declarations still referenced by `mc:Ignorable` or `mc:Requires`. Edit OOXML as text or preserve the original root start tags, and confirm every listed prefix is declared on that same element. `tests/test_workbook_integrity.py` checks namespace declarations for changed workbook XML parts.
- Do not run `python3 -I` for scripts that need `openpyxl` or `oletools`. `-I` drops the user site-packages where they are installed. Use `-I` only for untrusted files.
- LibreOffice can recalculate the workbook headless as a cross-check. Scripts can run inside `soffice` through the `vnd.sun.star.script:...?language=Python` URL with a private `-env:UserInstallation` profile, because a bundled Python interpreter may not run directly. A full-workbook recalculation after each input change takes many minutes, so keep LibreOffice checks to a few cells or a few scenarios. LibreOffice results are a cross-check only, not Excel results.
