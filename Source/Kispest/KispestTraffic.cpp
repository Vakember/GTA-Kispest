#include "KispestTraffic.h"

#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "UObject/ConstructorHelpers.h"

AKispestRouteAgent::AKispestRouteAgent()
{
    PrimaryActorTick.bCanEverTick = true;
    Collision = CreateDefaultSubobject<UBoxComponent>(TEXT("Collision"));
    Collision->InitBoxExtent(FVector(175, 73, 52));
    Collision->SetCollisionProfileName(TEXT("Pawn"));
    SetRootComponent(Collision);
    Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
    Body->SetupAttachment(Collision);
    Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
    Body->SetStaticMesh(Cube.Object);
}

void AKispestRouteAgent::Follow(const AKispestRoute& Route, int32 FirstPoint)
{
    Points = Route.Waypoints;
    if (Points.Num() < 2)
        return;

    const FVector Box = Route.bPedestrian ? FVector(23, 23, 83) : FVector(175, 73, 52);
    Collision->SetBoxExtent(Box);
    Body->SetRelativeScale3D(Box / 50);
    SpeedCm = Route.bPedestrian ? 115 : 520;
    for (FVector& Point : Points)
        Point.Z += Box.Z + 8;
    NextPoint = (FirstPoint + 1) % Points.Num();
    const FVector Start = Points[FirstPoint];
    const FRotator Heading(0, (Points[NextPoint] - Start).Rotation().Yaw, 0);
    SetActorLocationAndRotation(Start, Heading, false, nullptr, ETeleportType::TeleportPhysics);
}

void AKispestRouteAgent::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (Points.Num() < 2)
        return;

    const FVector Offset = Points[NextPoint] - GetActorLocation();
    if (Offset.SizeSquared() < 25)
    {
        NextPoint = (NextPoint + 1) % Points.Num();
        return;
    }
    const FVector Step = Offset.GetClampedToMaxSize(SpeedCm * FMath::Min(DeltaSeconds, 0.1f));
    SetActorLocationAndRotation(GetActorLocation() + Step, FRotator(0, Offset.Rotation().Yaw, 0),
        true);
}
