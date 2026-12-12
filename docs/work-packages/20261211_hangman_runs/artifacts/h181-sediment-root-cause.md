# H181 negative sediment concentration

## First invalid value

The December AgFields Hybrid job failed on source row 3002. An isolated H181 hillslope replay using the distributed wepp_260803_hill reproduced the exact printed value on 2016-03-21 (Julian day 81). Inputs were the July retained 19-OFE Hybrid plan and residual width, December parent inputs, December sub-field managements and parent auxiliary files. The earlier July-input replay missed the event. Instrumenting the binary's published source revision identified the following steps.

| Step | March 21 trace |
| --- | --- |
| Forest enrich.for line 344, OFE 15 | The total nondimensional load at the bottom of the section, ldbot, was 9.68801941e-17. The minimum assigned to **each** of five particle-class loads was 1e-15. |
| Upper bounds, lines 358–367 | Four classes hit their upper bounds. The sum after capping was 4.22384033e-15. Class 1 alone could receive the redistribution, with a load of 1e-15. |
| Redistribution, lines 374–375 | The code applied an adjustment of −4.12696009e-15 to class 1. Its resulting load was −3.12696019e-15. There is no lower bound in this redistribution step. |
| Normalization, line 389 | The summed load was positive, so the code accepted it and divided each class load by the sum. The first-class fraction became −32.2765884 on OFE 15 and reached −32.2767334 on OFE 19. |
| Forest sloss.for lines 310–316 | At the outlet the sediment yield per unit width was 1.81804463e-41 kg/m, runoff depth 0.267749846 m and effective length 95.5499954 m. Yield divided by depth and length, multiplied by the negative fraction, gave −2.29308481e-41 kg/m³. |

The PASS writer printed that value as `-.22931E-40` along with the corresponding fraction `-.32277E+02`. The native AgFields combiner rejected the input before computing weights. Ignoring only the first negative concentration would leave an invalid particle fraction in the same record. The underlying producer defect is the oversubtraction from an available class during redistribution. Returning a concentration of zero for a subnormal input alone cannot repair that calculation.

[Forest redistribution source](https://github.com/wepp-in-the-woods/wepp-forest/blob/f24c957e3633898e0fd4cbbea5ae08c781f29dba/src/enrich.for#L337-L390) · [Forest outlet concentration](https://github.com/wepp-in-the-woods/wepp-forest/blob/f24c957e3633898e0fd4cbbea5ae08c781f29dba/src/sloss.for#L306-L316)

## NSERL source comparison and replay

After CRLF normalization, the entire enrich.for file has SHA-256 `884e50384fadd70fd66c92800a8ba5e463036981a95467e006b7b025d5da9234` in Forest f24c957e, the archived NSERL 2012.8 and 2014.2 trees (jimf-weppbuild d5a58da5), and DEP's verbatim September 2024 NSERL import 5e746b57. The concentration assignment is also present in each snapshot. Forest and the two older snapshots have identical sloss.for files after newline normalization.

To run the isolated check, execute `python3 replay_enrich.py /path/to/enrich.for` from this directory. The harness extracts the redistribution and normalization statements directly from the named source and supplies the measured Forest values at entry to label 50. Forest, NSERL 2012.8 and NSERL 2024 each produced a first-class fraction of −32.2765884 with default single precision and −32.2765681051 with default double precision.

The unmodified NSERL 2024 full executable built with its GNU Makefile. A full replay with the Forest run inputs stopped before simulation, first at an optional water-report format and, with optional reports disabled, at the NSERL soil input reader (input.for line 514). The NSERL behavioral evidence is a direct replay of the affected routine statements. The full 17-year H181 reproduction is from Forest.

[NSERL 2012.8 archive](https://github.com/rogerlew/jimf-weppbuild/blob/d5a58da50678fa34d7108f68a3c60bb90571fc4c/weppbuild/wepp2012.8-windows-release/enrich.for#L340-L390) · [Verbatim NSERL 2024 import](https://github.com/dailyerosion/dep/blob/5e746b578e8999044727fc6a4a50302ccf605bae/src/wepp20240930/enrich.for#L340-L390)
