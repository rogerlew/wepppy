# Choose a climate generator for a new project

In Config Builder, choose **CLIGEN generator** and **Observed weather input**.
Review both before you create the project. Anyone who can create a project
with Builder can make these choices. To switch later, create another project.
A rebuild, fork, restore or config update keeps the original choice.

Leave the defaults in place to continue using WEPPpy’s Fortran generator
and PRN. Existing projects without either setting keep their previous
behavior. These settings are independent of the station database and the
WEPP executable. They do not change the weather in an uploaded file.

## Which observed input should I choose?

Choose **CLIGEN Rust 6.0.0** and **Parquet** when you need daily humidity
or precipitation below PRN precision. Choose **PRN** to use the existing
forcing format with either generator. PRN rounds precipitation to hundredths
of an inch and temperatures to whole degrees Fahrenheit.

| Weather source | With Rust and Parquet selected |
| --- | --- |
| GridMET | Uses daily precipitation, temperatures, radiation, wind, dew point and relative humidity bounds. |
| Daymet and Daymet with PRISM | Uses daily dew point, radiation and temperatures with optional GridMET wind. In leap years, the supplied December 31 repeats December 30 and carries an observation flag of false. |
| Historic PRISM 800 m | Uses native daily values and dew point. WEPP’s prepared text retains the existing dew point floor. |
| Future MACA and EDDE | Uses PRN because these sources lack the required humidity inputs. |
| Continuous station generation, including modified stations | Uses station parameters without an observed weather file. |

## Will my seed reproduce a previous climate?

Use the same generator release, station, weather inputs, settings and seed.
WEPPpy’s Fortran release advances the K10 random stream for storm peak
timing with a positive burn. Rust 6.0.0 advances K1 through K9. Even with
the same seed, peak timing and model results can differ. Automatic modified
PRISM, E-OBS and AGDC generation uses a burn of 12345.
See [the paired comparisons](../binary-lifecycle.md#cligen-seeds-and-storm-timing).

## Where are my files?

Follow **Generation files and provenance** in the climate report or open
the project's `climate/` directory in Browse. A Rust build has its own
`cligen-build-…` directory. Each generated series has a `series-…` directory.
Use `build-status.json` to identify the accepted watershed and hillslope
files. In a series directory, `inp.yaml` records what ran, `status.json`
records the burn and hashes, and `process.log` contains generator messages.

Mapped runs keep the original `weather.cli` and `weather.cli.parquet`
version 2 together. The latter preserves typed daily values. For example,
0.02 mm may appear as 0.0 mm in the text. Quality describes the text.
Scaling and hillslope revisions can also change the prepared text. WEPP
uses that prepared text. The report file `climate/wepp_cli.parquet` describes
the active climate and is separate from the generator's Parquet output.

If generation fails, inspect the failed series log. A missing installation
requires operator repair. A rejected station or forcing file needs valid
input. The project never switches generator or retries a rejected mapping
through PRN. Existing results remain available when the generator is offline.
