# ImpulsiveBurn for Orbiter

Apply a signed change in velocity to the focused spacecraft in one simulation step. Aim the vessel and use its forward axis, or follow the actual direction of its main engines. The dialog stays open so you can watch the Orbit MFD and make a second burn at the next apsis.

This is a source reconstruction of Dan CaJacob’s May 2006 Orbiter add-on. The original distribution contained a Windows DLL and README. The burn calculation was reconstructed from the DLL, and the SDK DialogTemplate sample supplied the custom-command registration pattern. The original documentation and redistribution terms are included in [the 2006 README](ImpulsiveBurn%20ReadMe.txt).

## Install the release

Download the archive for your platform and verify it against `SHA256SUMS-macos` for Mac or `SHA256SUMS` for Windows and Linux. Both checksum files accompany the [release](https://github.com/dcajacob/ImpulsiveBurn/releases).

- **Windows x64** — Extract the ZIP into the modern Orbiter installation containing `Orbiter.exe`. The release target is the [Orbiter x64 OpenGL package from run 44952030665](https://github.com/dcajacob/orbiter-cross-platform/actions/runs/44952030665).
- **Ubuntu 26.04 x86-64** — Extract the tarball into a new directory. It contains the matching native cockpit executable, modules, OpenGL renderer, and a sample scenario and config. Supply the stock Orbiter assets, celestial data and planet archives from your native Orbiter setup. The host's [resource preparation script](https://github.com/dcajacob/orbiter-cross-platform/blob/30574b6f30f9edc54575d2a20c01a4bf31f82254/Tests/Production/NativeScene/prepare.py) accepts `--data`, `--planets`, `--destination` and `--delta-glider`. Copy `Fonts/architext.regular.ttf` from your stock Orbiter installation into the prepared assets’ `Fonts` directory. Run from the extracted directory on an X11 display with hardware or Mesa OpenGL:

```sh
mkdir -p flight
./orbiter-production --assets /path/to/assets --data /path/to/celestial-data \
  --planets /path/to/planet-data --modules "$PWD/NativeModules" \
  --config Orbiter.cfg --scenario gimballed-deltaglider.scn \
  --save "$PWD/flight/saved.scn" --evidence "$PWD/flight" --run
```

### macOS 15 on Apple Silicon and Intel

Choose the archive for your processor (`arm64` for Apple Silicon, `x86_64` for Intel). Each includes the matching Orbiter cockpit, Qt Launchpad, the add-on, and a stock-data installer. Open Terminal in the extracted package directory and use a native Python 3.11 or later:

```sh
python3 install.py "$HOME/ImpulsiveBurn Orbiter"
bash "$HOME/ImpulsiveBurn Orbiter/runtime/Fly ImpulsiveBurn.command"
```

The installer downloads about 4.1 GB of checksum-verified Orbiter data on first use. Supply a new installation directory. To reuse your data cache, pass `--cache /path/to/cache`. The sample starts with ImpulsiveBurn enabled and the Delta-glider’s main engines gimballed. On a Mac keyboard configured for media keys, use **Control+Fn+F4** to open custom functions. These packages use ad-hoc signing and have no Apple Developer ID notarization.

## Fly a burn

1. Enable **ImpulsiveBurn** in the Windows Launchpad’s **Modules** tab. In the native cockpit, add `ImpulsiveBurn` on its own line inside the `ACTIVE_MODULES` block in `Orbiter.cfg`.
2. During flight, press **Ctrl+F4** and select **ImpulsiveBurn**.
3. Enter the delta-v. A bare `0.1` means **100 m/s**. Explicit units work too, including `100 m/s` and `-0.1 km/s`.
4. Choose **Vessel +Z** (the original default) or **Main engines**, then select **Execute Burn**. A negative value reverses the chosen direction. The dialog shows the vessel and signed delta-v after applying the burn.

While paused, **Execute Burn** queues the request for the next physics step. **Cancel**, closing the dialog, or switching vessel focus discards it, even if you switch back before resuming. A later valid entry replaces the queued request.

Both modes apply a force at the centre of mass for one physics step, preserving the teaching add-on’s fuel-free, torque-free impulse. The force magnitude is vessel mass times requested velocity change in m/s divided by simulation step duration. In engine mode the module reads the current local direction of each thruster in Orbiter’s main group, weights it by its maximum vacuum thrust, and normalizes the sum. This follows engine gimbals at idle. If the group is absent or its vectors cancel, the dialog reports the problem and the vessel continues coasting.

## Windows build

Use a Visual Studio developer shell matching the architecture of Orbiter. The SDK and Dear ImGui headers must match the host build. The commands below build from this repository and stage the two installation files under `build/install`.

```powershell
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DORBITER_SDK="C:/Orbiter/Orbitersdk" -DIMGUI_INCLUDE_DIR="C:/OrbiterBuild/Extern/imgui/include"
cmake --build build
cmake --install build --prefix build/install
```

If the import libraries are in a separate build tree, pass `-DORBITER_SDK_LIBRARY_DIR=C:/OrbiterBuild/Orbitersdk/lib` at configure time. Copy the staged `Modules` and `Doc` directories into your Orbiter installation.

## Native Linux cockpit build

The native host explicitly loads enabled application modules and checks their SDK build identity. Build the add-on with the same host you will fly. The included [host integration patch](integration/orbiter-cross-platform.patch) registers the build target, module lifecycle and physics callback. Its base is [Orbiter revision 30574b6](https://github.com/dcajacob/orbiter-cross-platform/commit/30574b6f30f9edc54575d2a20c01a4bf31f82254).

From an Orbiter source checkout at that revision, run the following once. A checkout that already integrates ImpulsiveBurn can go directly to the build.

```sh
git clone https://github.com/dcajacob/ImpulsiveBurn.git Src/Plugin/ImpulsiveBurn
git apply --check Src/Plugin/ImpulsiveBurn/integration/orbiter-cross-platform.patch
git apply Src/Plugin/ImpulsiveBurn/integration/orbiter-cross-platform.patch
```

In a configured native cockpit build, build the `orbiter-production` target. It also builds `NativeModules/Plugin/ImpulsiveBurn.so` and places the original README under `NativeModules/Doc`. Use that `NativeModules` directory with the matching renderer. The host’s [cockpit build instructions](https://github.com/dcajacob/orbiter-cross-platform/blob/30574b6f30f9edc54575d2a20c01a4bf31f82254/Docs/Production/Cockpit.md) cover renderer dependencies and assets.

## Flight regression

The included [Delta-glider scenario](tests/gimballed-deltaglider.scn) starts in Earth orbit with two differently gimballed main engines. The regression opens the real Ctrl+F4 dialog, enters commands and compares velocity, angular rate and propellant against matching coast flights. It checks forward and reverse burns at two step sizes, invalid input, zero and Cancel. A second pair of flights focuses the ISS and checks that selecting main engines on a station without them leaves its trajectory unchanged.

On an X11 display, substitute paths from a prepared native Orbiter cockpit build and choose a fresh output directory.

```sh
python3 tests/flight.py --executable /path/to/orbiter-production \
  --assets /path/to/assets --data /path/to/celestial-data \
  --modules /path/to/NativeModules --planets /path/to/planet-data \
  --output "$PWD/impulsive-burn-flights"
```
