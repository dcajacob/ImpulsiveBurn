# Windows flight acceptance

`FlightDriver.cpp` is an independent test DLL for the stock Windows Orbiter host. Build it as an MSVC x64 DLL against the installed Orbiter SDK, its import libraries, and the matching Dear ImGui internal header (1.92.5 for this host). Keep the SDK include directory first so the driver uses Orbiter’s ImGui configuration.

Enable OGLClient, ImpulsiveBurn and the test driver in a clean, data-provisioned Orbiter installation. Start unpaused. Copy `../gimballed-deltaglider.scn` to `Scenarios/BurnCheck.scn`. For each case below, put its name in `flight-case.txt` in the installation directory, reset the ImGui window positions, and run:

```
Orbiter.exe --scenariox=BurnCheck --fixedstep=0.125 --maxframes=65
```

The cases are `coast`, `axis`, `main`, `reverse`, `paused-coast`, `paused-hold`, `paused-cancel`, `paused-focus-coast` and `paused-focus`. Save each run’s `flight-measurements.csv` and `flight-ui.log` in its own directory named for the case. Run `python verify.py path/to/results` to compare both spacecraft with matched coast flights. The driver sends Ctrl+F4 through Orbiter, drives the actual ImGui widgets, and samples the SDK on rendered frames so it can observe pause, refocus and resume. Only the ImpulsiveBurn DLL belongs in the public add-on package.
