#include "Simulation.h"

#include <algorithm>
#include <cmath>

namespace Kispest
{
namespace
{
constexpr int DeliveryFee = 1200;
constexpr int BalanceLimit = 1000000000;
constexpr double LoseStarSeconds = 20.0;
constexpr double MinCarSpeed = -9.0;
constexpr double MaxCarSpeed = 30.0;
}

bool Progress::Valid() const
{
    if (Forints < 0 || Forints > BalanceLimit)
        return false;
    switch (Delivery)
    {
    case Job::Available:
    case Job::Completed:
        return Parcels == 0;
    case Job::CarryingParcel:
        return Parcels == 1;
    }
    return false;
}

bool Progress::StartDelivery()
{
    if (!Valid() || Delivery != Job::Available)
        return false;
    Delivery = Job::CarryingParcel;
    Parcels = 1;
    return true;
}

bool Progress::CompleteDelivery()
{
    if (!Valid() || Delivery != Job::CarryingParcel || Forints > BalanceLimit - DeliveryFee)
        return false;
    Delivery = Job::Completed;
    Parcels = 0;
    Forints += DeliveryFee;
    return true;
}

bool Progress::Spend(std::int32_t Cost)
{
    if (!Valid() || Cost <= 0 || Cost > Forints)
        return false;
    Forints -= Cost;
    return true;
}

void WantedState::Report()
{
    Level = std::min(Level + 1, 5);
    QuietSeconds = 0.0;
}

void WantedState::Tick(double Seconds)
{
    if (Seen || Level == 0)
    {
        QuietSeconds = 0.0;
        return;
    }
    if (!std::isfinite(Seconds) || Seconds <= 0.0)
        return;

    QuietSeconds += std::min(Seconds, LoseStarSeconds * Level);
    const auto Expired = static_cast<std::int32_t>(QuietSeconds / LoseStarSeconds);
    Level = std::max(0, Level - Expired);
    QuietSeconds = Level ? std::fmod(QuietSeconds, LoseStarSeconds) : 0.0;
}

void WorldClock::Tick(double RealSeconds)
{
    if (!std::isfinite(RealSeconds) || RealSeconds <= 0.0)
        return;
    Hour = std::fmod(Hour + std::fmod(RealSeconds, 720.0) / 30.0, 24.0);
    Rain = Hour >= 16.0 && Hour < 18.0;
}

double ArcadeCar::Step(double Seconds, double Throttle, bool Brake)
{
    if (!std::isfinite(Seconds) || !std::isfinite(Throttle) || Seconds <= 0.0)
        return 0.0;
    const double Dt = std::min(Seconds, 0.1);
    Throttle = std::clamp(Throttle, -1.0, 1.0);
    if (Brake || Fuel <= 0.0 || std::abs(Throttle) < 0.01)
    {
        const double Deceleration = Brake ? 12.0 : 1.5;
        Speed = std::copysign(std::max(0.0, std::abs(Speed) - Deceleration * Dt), Speed);
    }
    else
    {
        Speed = std::clamp(Speed + Throttle * 5.0 * Dt, MinCarSpeed, MaxCarSpeed);
        Fuel = std::max(0.0, Fuel - (0.001 + std::abs(Speed) * 0.0007) * Dt);
    }
    return Speed * Dt;
}

double ArcadeCar::YawDelta(double Seconds, double Steering) const
{
    if (!std::isfinite(Seconds) || !std::isfinite(Steering) || Seconds <= 0.0)
        return 0.0;
    return std::clamp(Steering, -1.0, 1.0) * std::clamp(Speed / 3.0, -1.0, 1.0)
        * 55.0 * std::min(Seconds, 0.1);
}
}
