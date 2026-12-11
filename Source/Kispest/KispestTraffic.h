#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "KispestTraffic.generated.h"

class UBoxComponent;
class UStaticMeshComponent;

// Closed, ordered route with world-space control points baked into the level by the importer.
UCLASS()
class KISPEST_API AKispestRoute : public AActor
{
    GENERATED_BODY()

public:
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Kispest|Traffic")
    TArray<FVector> Waypoints;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Kispest|Traffic")
    bool bPedestrian = false;
};

UCLASS()
class KISPEST_API AKispestRouteAgent : public AActor
{
    GENERATED_BODY()

public:
    AKispestRouteAgent();
    void Follow(const AKispestRoute& Route, int32 FirstPoint);
    virtual void Tick(float DeltaSeconds) override;

private:
    UPROPERTY(VisibleAnywhere)
    TObjectPtr<UBoxComponent> Collision;
    UPROPERTY(VisibleAnywhere)
    TObjectPtr<UStaticMeshComponent> Body;
    TArray<FVector> Points;
    int32 NextPoint = 0;
    float SpeedCm = 0;
};
