#include "Simulation.h"

#include <cmath>
#include <cstdlib>
#include <iostream>
#include <limits>

using namespace Kispest;

#define CHECK(condition) do { if (!(condition)) { \
    std::cerr << "Line " << __LINE__ << ": " #condition << '\n'; std::exit(1); } } while (false)

void DeliveryAndWallet()
{
    Progress P;
    CHECK(P.Valid());
    CHECK(!P.CompleteDelivery());
    CHECK(P.StartDelivery());
    CHECK(!P.StartDelivery());
    CHECK(P.Parcels == 1);
    CHECK(!P.Spend(-50));
    CHECK(!P.Spend(5001));
    CHECK(P.Spend(1000));
    CHECK(P.CompleteDelivery());
    CHECK(!P.CompleteDelivery());
    CHECK(P.Forints == 5200 && P.Parcels == 0);
    P.Delivery = static_cast<Job>(77);
    CHECK(!P.Valid() && !P.Spend(1));
}

void WantedVisibility()
{
    WantedState W;
    for (int I = 0; I < 8; ++I)
        W.Report();
    CHECK(W.Level == 5);
    W.Tick(19.0);
    W.Seen = true;
    W.Tick(50.0);
    CHECK(W.Level == 5);
    W.Seen = false;
    W.Tick(41.0);
    CHECK(W.Level == 3 && W.QuietSeconds == 1.0);
    W.Tick(10000.0);
    CHECK(W.Level == 0 && W.QuietSeconds == 0.0);
}

void DayCycle()
{
    WorldClock Clock;
    Clock.Tick(180.0);
    CHECK(Clock.Hour == 16 && Clock.Rain);
    Clock.Tick(60.0);
    CHECK(Clock.Hour == 18 && !Clock.Rain);
    Clock.Tick(180.0);
    CHECK(Clock.Hour == 0);
    Clock.Tick(-20.0);
    Clock.Tick(std::numeric_limits<double>::quiet_NaN());
    CHECK(Clock.Hour == 0);
}

void Vehicle()
{
    ArcadeCar Car;
    CHECK(Car.YawDelta(0.1, 1.0) == 0);
    for (int I = 0; I < 100; ++I)
        CHECK(Car.Step(0.1, 1.0, false) > 0);
    CHECK(Car.Speed == 30.0 && Car.Fuel < 45 && Car.YawDelta(0.1, 1.0) > 0);
    for (int I = 0; I < 30; ++I)
        Car.Step(0.1, 1.0, true);
    CHECK(Car.Speed == 0);
    CHECK(Car.Step(0.1, -1.0, false) < 0 && Car.YawDelta(0.1, 1.0) < 0);
    Car.Speed = 0;
    Car.Fuel = 0;
    CHECK(Car.Step(0.1, 1.0, false) == 0);
}

int main()
{
    DeliveryAndWallet();
    WantedVisibility();
    DayCycle();
    Vehicle();
    std::cout << "4 simulation scenarios passed\n";
}
