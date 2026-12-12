# Frequency of negative first-class sediment concentration

On December 11, 2026, a read-only survey examined 399 published H.pass.parquet files in standard run, batch and AgFields output directories on /wc1. It covered all 399 files in the enumerated inventory. Raw-only outputs, failed unpublished attempts, archives and nested scenario directories outside that inventory were outside the count.

A simulated date counts once per output if any hillslope has sedcon_1 strictly below zero. Negative zero is excluded. The denominator counts distinct valid year and Julian-day pairs per output, independent of the number of hillslopes. Invalid calendar padding is excluded. The scan used Parquet statistics to exclude row groups with a verified nonnegative minimum and read candidate groups to identify the affected dates. It counted physical dates from the date columns, using row-group bounds only after the entire bounded date range had already been observed.

Removing byte-identical files left 332 outputs. Excluding the four published Hangman outputs left 328 outputs, 4,670,145 simulated dates and 85 affected output-dates (86 hillslope-day records) across eight outputs. This is one affected day per 54,943 simulated days. Related scenarios and forks reduce statistical independence. Two validation files have different file digests but identical hillslope IDs, dates and entire sedcon_1 series. They each contribute one affected date. The historical failed Hangman H181 event is documented separately from the published-file census.

| Scenario in the mofe-0918 family | Affected dates out of 8,035 |
| --- | ---: |
| baseline | 0 |
| high | 13 |
| low | 9 |
| moderate | 18 |
| prescribed | 27 |
| sbs | 15 |
| thin30 | 0 |
| thin50 | 0 |

The eight variants account for 82 affected scenario-dates on 50 distinct calendar dates. In the sbs variant, the raw H170.pass.dat file for October 20, 2003 contains sedcon_1 of −7.2559e−23 kg/m³ and a negative first particle fraction. The survey establishes frequency of signed output values. It does not independently establish the arithmetic cause of each event.

Local inventory, per-output CSV, affected dates and scan code are retained in /home/workdir/hangman-wc1-frequency.

## Frequency conditional on sediment delivery

Across the same 328 non-Hangman outputs, a hillslope delivery event is one valid hillslope-day with positive runoff volume and a strictly positive sum of the five archived sediment concentrations. This measures hillslope delivery before watershed routing. The scan examined the signed values without applying a mass threshold or clamping. Of 116,862,184 hillslope delivery events, 69 had negative sedcon_1, or 0.59 per million. Among the 86 negative concentration records, the archived class sum was positive in 69, negative in 16 and zero in one. All 86 had positive runoff.

Using one observation per simulation date instead, 85 of 608,921 dates with any hillslope sediment delivery had a negative sedcon_1 somewhere in that simulation. Of those 85 dates, 68 had a negative concentration on a hillslope that itself delivered positive net sediment. Across the eight mofe-0918 scenarios, 68 of 125,361 hillslope delivery events had a negative sedcon_1. The complete survey had no nonfinite runoff or concentration records on valid dates. Local counts and analysis are in sediment-delivery-by-output.csv and delivery.py under /home/workdir/hangman-wc1-frequency.
