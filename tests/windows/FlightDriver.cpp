// Test-only SDK module. Inject input into this Orbiter instance's ImGui frame
// and record both vessels independently of the add-on under test.
#define ORBITER_MODULE
#include "Orbitersdk.h"
#include "imgui_internal.h"
#include <fstream>
#include <iomanip>
#include <string>

namespace {
std::string mode;
std::ofstream trace;
std::ofstream events;
int frame = 0;
ImGuiID hookId = 0;
ImGuiContext *context = nullptr;

ImGuiWindow *visibleWindow(ImGuiContext *ctx, const char *part)
{
    for (auto *window : ctx->Windows)
        if (window->WasActive && !window->Hidden && std::string(window->Name).find(part) != std::string::npos)
            return window;
    return nullptr;
}

void click(ImGuiContext *ctx, const char *name, int start, float x, float y)
{
    if (frame < start || frame > start + 2) return;
    auto *window = visibleWindow(ctx, name);
    if (!window) { events << frame << " missing " << name << std::endl; return; }
    auto &io = ImGui::GetIO();
    io.AddMousePosEvent(window->Pos.x + x, window->Pos.y + y);
    if (frame != start) io.AddMouseButtonEvent(0, frame == start + 1);
    events << frame << " input " << window->Name << ' ' << x << ' ' << y << std::endl;
}

void input(ImGuiContext *ctx, ImGuiContextHook *)
{
    ++frame;
    const bool pausedCase = mode.rfind("paused-", 0) == 0;
    if (frame == 4) {
        DWORD ctrl = OAPI_KEY_LCONTROL;
        oapiSimulateBufferedKey(OAPI_KEY_F4, &ctrl, 1);
    }
    click(ctx, "Custom functions", 9, 65, 39);
    click(ctx, "ImpulsiveBurn", 16, 65, 39);
    if (frame == 21) ImGui::GetIO().AddInputCharactersUTF8(mode == "reverse" ? "-100m/s" : "100m/s");
    if (mode == "main" || mode == "reverse") click(ctx, "ImpulsiveBurn", 24, 142, 62);
    if (pausedCase && frame == 28) oapiSetPause(true);
    if (mode != "coast" && mode != "paused-coast" && mode != "paused-focus-coast")
        click(ctx, "ImpulsiveBurn", 32, 49, 86);
    if (mode == "paused-cancel") click(ctx, "ImpulsiveBurn", 38, 131, 86);
    if (mode == "paused-focus" || mode == "paused-focus-coast") {
        if (frame == 39) oapiSetFocusObject(oapiGetVesselByName("ISS"));
        if (frame == 42) oapiSetFocusObject(oapiGetVesselByName("DG"));
    }
    if (pausedCase && frame == 47) oapiSetPause(false);
    for (const char *name : {"DG", "ISS"}) {
        auto *vessel = oapiGetVesselInterface(oapiGetVesselByName(const_cast<char *>(name)));
        VECTOR3 v, w; MATRIX3 m;
        vessel->GetGlobalVel(v); vessel->GetAngularVel(w); vessel->GetRotationMatrix(m);
        trace << frame << ',' << name << ',' << oapiGetSimTime() << ',' << oapiGetPause() << ','
              << v.x << ',' << v.y << ',' << v.z << ',' << w.x << ',' << w.y << ',' << w.z;
        for (double element : m.data) trace << ',' << element;
        trace << ',' << vessel->GetFuelMass() << ',' << oapiGetFocusInterface()->GetName() << '\n';
    }
    trace.flush();
}

class Driver final : public oapi::Module {
public:
    explicit Driver(HINSTANCE h) : oapi::Module(h) {}
    void clbkSimulationStart(RenderMode) override {
        std::ifstream("flight-case.txt") >> mode;
        events.open("flight-ui.log");
        trace.open("flight-measurements.csv");
        trace << std::setprecision(17) << "frame,vessel,t,paused,vx,vy,vz,wx,wy,wz,m11,m12,m13,m21,m22,m23,m31,m32,m33,fuel,focus\n";
    }
    void clbkPreStep(double, double, double) override {
        if (hookId) return;
        context = ImGui::GetCurrentContext();
        if (!context) return;
        ImGuiContextHook hook{};
        hook.Type = ImGuiContextHookType_NewFramePre;
        hook.Callback = input;
        hookId = ImGui::AddContextHook(context, &hook);
    }
    void clbkSimulationEnd() override {
        if (hookId && ImGui::GetCurrentContext() == context) ImGui::RemoveContextHook(context, hookId);
        hookId = 0;
        events.close(); trace.close();
    }
};
}
DLLCLBK void InitModule(HINSTANCE h) { oapiRegisterModule(new Driver(h)); }
