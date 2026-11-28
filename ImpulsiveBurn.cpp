// Reconstruction of Dan CaJacob's 2006 ImpulsiveBurn BETA for Orbiter.
// The original distribution notes are in "ImpulsiveBurn ReadMe.txt".
#define ORBITER_MODULE
#ifdef ORBITER_NATIVE_MODULE
#include "NativeVesselAPI.h"
#include "Production/ModuleBootstrap.h"
#include "Production/NativeAbi.h"
#define DLLCLBK extern "C" ORBITER_NATIVE_EXPORT
#else
#include "Orbitersdk.h"
#endif
#include "imgui.h"
#include <atomic>
#include <cmath>
#include <cstdio>
#include <locale>
#include <memory>
#include <optional>
#include <sstream>
#include <string>
#include <utility>

namespace {
// A focus change can originate on the native host's script thread.
std::atomic<unsigned long long> focusGeneration{0};

struct PendingBurn {
    double metresPerSecond;
    bool mainEngines;
    const VESSEL *vessel;
    unsigned long long focusGeneration;
};

bool ParseDeltaV(const char *input, double &metresPerSecond)
{
    std::istringstream number(input);
    number.imbue(std::locale::classic());
    double value;
    if (!(number >> value)) return false;
    std::string unit, extra;
    number >> unit;
    if (number >> extra) return false;
    if (unit.empty() || unit == "km/s") value *= 1000.0;
    else if (unit != "m/s") return false;
    if (!std::isfinite(value)) return false;
    metresPerSecond = value;
    return true;
}

bool MainEngineDirection(const VESSEL &vessel, VECTOR3 &direction)
{
    VECTOR3 thrust = _V(0, 0, 0);
    double totalRatedThrust = 0;
    const auto count = vessel.GetGroupThrusterCount(THGROUP_MAIN);
    for (unsigned int i = 0; i < count; ++i) {
        const auto engine = vessel.GetGroupThruster(THGROUP_MAIN, i);
        VECTOR3 axis;
        vessel.GetThrusterDir(engine, axis);
        const double ratedThrust = vessel.GetThrusterMax0(engine);
        thrust += axis * ratedThrust;
        totalRatedThrust += ratedThrust;
    }
    const double magnitude = std::hypot(thrust.x, thrust.y, thrust.z);
    if (!std::isfinite(magnitude) || !(magnitude > 1e-12 * totalRatedThrust)) return false;
    direction = thrust / magnitude;
    return true;
}

class BurnDialog final : public ImGuiDialog {
public:
    BurnDialog() : ImGuiDialog("ImpulsiveBurn", {350, 175})
    {
        static char label[] = "ImpulsiveBurn";
        static char description[] = "Apply a delta-v along the focused vessel's Z axis or main engines.";
        command = oapiRegisterCustomCmd(label, description, [](void *context) {
            oapiOpenDialog(static_cast<BurnDialog *>(context));
        }, this);
    }

    ~BurnDialog() override { oapiUnregisterCustomCmd(command); }

    void Reset()
    {
        pending.reset();
        useMainEngines = false;
        input[0] = '\0';
        lastBurn[0] = '\0';
        error = nullptr;
        active = false;
    }

    void PreStep(double seconds)
    {
        DiscardAfterFocusChange();
        if (!pending || !(seconds > 0) || !std::isfinite(seconds)) return;
        const PendingBurn burn = *pending;
        pending.reset();
        VESSEL *vessel = oapiGetFocusInterface();
        if (!vessel || vessel != burn.vessel) return;
        const double deltaV = burn.metresPerSecond;
        VECTOR3 direction = _V(0, 0, 1);
        if (burn.mainEngines && !MainEngineDirection(*vessel, direction)) {
            error = "This vessel has no net main-engine thrust direction.";
            return;
        }

        // The original opcPreStep requested one step of force at the centre of mass.
        const double force = vessel->GetMass() * deltaV / seconds;
        if (!std::isfinite(force)) {
            error = "Delta-v is too large for this step.";
            return;
        }
        vessel->AddForce(direction * force, _V(0, 0, 0));
        std::snprintf(lastBurn, sizeof(lastBurn), "%s: %+.8g m/s (%s)", vessel->GetName(), deltaV,
                      burn.mainEngines ? "main engines" : "vessel Z");
    }

private:
    void OnClose() override { pending.reset(); }

    void DiscardAfterFocusChange()
    {
        if (pending && pending->focusGeneration != focusGeneration.load()) {
            pending.reset();
            error = "Burn cancelled because vessel focus changed.";
        }
    }

    void OnDraw() override
    {
        DiscardAfterFocusChange();
        if (ImGui::InputTextWithHint("Delta-v", "km/s, or e.g. 25 m/s", input, sizeof(input))) error = nullptr;
        if (ImGui::RadioButton("Vessel +Z", !useMainEngines)) useMainEngines = false;
        ImGui::SameLine();
        if (ImGui::RadioButton("Main engines", useMainEngines)) useMainEngines = true;
        if (ImGui::Button("Execute Burn")) {
            pending.reset();
            double deltaV;
            if (ParseDeltaV(input, deltaV)) {
                const auto generation = focusGeneration.load();
                if (deltaV != 0) pending = PendingBurn{deltaV, useMainEngines, oapiGetFocusInterface(), generation};
                error = nullptr;
            } else {
                error = "Enter a number in km/s or m/s.";
            }
        }
        ImGui::SameLine();
        if (ImGui::Button("Cancel")) active = false;
        if (error) ImGui::TextWrapped("%s", error);
        if (pending) ImGui::TextUnformatted("Queued for the next physics step.");
        if (lastBurn[0]) ImGui::TextWrapped("%s", lastBurn);
    }

    int command;
    char input[64]{};
    char lastBurn[160]{};
    std::optional<PendingBurn> pending;
    bool useMainEngines = false;
    const char *error = nullptr;
};

std::unique_ptr<BurnDialog> dialog;
}

#ifdef ORBITER_NATIVE_MODULE
namespace {
int ORBITER_NATIVE_CALL Initialize(const OrbiterNativeHost *host, void **instance,
                                   char *error, uint32_t capacity) noexcept
{
    if (!host || host->struct_size != sizeof(*host) || !instance || dialog) return 1;
    try {
        dialog = std::make_unique<BurnDialog>();
        *instance = dialog.get();
        return 0;
    } catch (...) {
        std::snprintf(error, capacity, "Could not register ImpulsiveBurn");
        return 1;
    }
}

const OrbiterNativeModuleDescriptor descriptor = {
    sizeof(OrbiterNativeModuleDescriptor), ORBITER_NATIVE_BOOTSTRAP_VERSION, sizeof(void *),
    ORBITER_NATIVE_PLUGIN, "ImpulsiveBurn", ORBITER_NATIVE_SDK_BUILD, ORBITER_NATIVE_CPP_ABI,
    Initialize, [](void *) noexcept { dialog.reset(); }
};
}

extern "C" ORBITER_NATIVE_EXPORT const OrbiterNativeModuleDescriptor *ORBITER_NATIVE_CALL
OrbiterNativeQuery(uint32_t version) noexcept
{
    return version == ORBITER_NATIVE_BOOTSTRAP_VERSION ? &descriptor : nullptr;
}

#else
DLLCLBK void InitModule(HINSTANCE) { dialog = std::make_unique<BurnDialog>(); }
DLLCLBK void ExitModule(HINSTANCE) { dialog.reset(); }
DLLCLBK void opcCloseRenderViewport() { dialog->Reset(); }

#endif

DLLCLBK void opcPreStep(double, double simdt, double)
{
    dialog->PreStep(simdt);
}

DLLCLBK void opcFocusChanged(OBJHANDLE current, OBJHANDLE previous)
{
    if (current != previous) ++focusGeneration;
}
