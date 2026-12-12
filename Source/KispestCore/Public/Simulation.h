#pragma once

#include <cstdint>

#ifdef KISPESTCORE_API
#define KISPEST_CORE_EXPORT KISPESTCORE_API
#else
#define KISPEST_CORE_EXPORT
#endif

namespace Kispest
{
enum class Job : std::int32_t { Available, CarryingParcel, Completed };

struct KISPEST_CORE_EXPORT Progress
{
    std::int32_t Forints = 5000;
    std::int32_t Parcels = 0;
    Job Delivery = Job::Available;

    bool Valid() const;
    bool StartDelivery();
    bool CompleteDelivery();
    bool Spend(std::int32_t Cost);
};

struct KISPEST_CORE_EXPORT WantedState
{
    std::int32_t Level = 0;
    bool Seen = false;
    double QuietSeconds = 0.0;

    void Report();
    void Tick(double Seconds);
};

struct KISPEST_CORE_EXPORT WorldClock
{
    double Hour = 10.0;
    bool Rain = false;

    void Tick(double RealSeconds);
};

struct KISPEST_CORE_EXPORT ArcadeCar
{
    static constexpr double FuelCapacity = 45.0;
    double Speed = 0.0; // metres per second
    double Fuel = FuelCapacity;

    double Step(double Seconds, double Throttle, bool Brake);
    double YawDelta(double Seconds, double Steering) const;
};
}

#undef KISPEST_CORE_EXPORT
