#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SaveGame.h"
#include "Simulation.h"
#include "KispestGame.generated.h"

class ADirectionalLight;
class AExponentialHeightFog;
class AKispestCar;
class AKispestCharacter;
class AKispestRoute;

UCLASS()
class KISPEST_API UKispestSave : public USaveGame
{
    GENERATED_BODY()

public:
    bool IsValidFor(const FString& MapName) const;
    UPROPERTY(SaveGame) int32 Version = 1;
    UPROPERTY(SaveGame) int32 Generation = 0;
    UPROPERTY(SaveGame) FString Map;
    UPROPERTY(SaveGame) FVector PersonPosition = FVector::ZeroVector;
    UPROPERTY(SaveGame) FRotator PersonRotation = FRotator::ZeroRotator;
    UPROPERTY(SaveGame) FVector CarPosition = FVector::ZeroVector;
    UPROPERTY(SaveGame) FRotator CarRotation = FRotator::ZeroRotator;
    UPROPERTY(SaveGame) bool bDriving = false;
    UPROPERTY(SaveGame) int32 Forints = 5000;
    UPROPERTY(SaveGame) int32 Parcels = 0;
    UPROPERTY(SaveGame) int32 Delivery = 0;
    UPROPERTY(SaveGame) int32 Wanted = 0;
    UPROPERTY(SaveGame) double Hour = 10.0;
    UPROPERTY(SaveGame) double Fuel = 45.0;
};

UCLASS()
class KISPEST_API AKispestGameMode : public AGameModeBase
{
    GENERATED_BODY()

public:
    AKispestGameMode();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual AActor* ChoosePlayerStart_Implementation(AController* Player) override;

    UFUNCTION(BlueprintCallable, Category = "Kispest|Wanted")
    void ReportIncident();

    UFUNCTION(BlueprintCallable, Category = "Kispest|Wanted")
    void SetPlayerSeen(bool bSeen);

    UFUNCTION(BlueprintPure, Category = "Kispest|Wanted")
    int32 GetWantedLevel() const { return Wanted.Level; }

    UFUNCTION(BlueprintPure, Category = "Kispest|World")
    float GetHour() const { return Clock.Hour; }

    UFUNCTION(BlueprintPure, Category = "Kispest|World")
    bool IsRaining() const { return Clock.Rain; }

    void InteractAt(const FVector& Position, APlayerController& Player);
    Kispest::Progress Progress;
    Kispest::WantedState Wanted;
    Kispest::WorldClock Clock;
    bool bUsesOsm = false;
    FVector JobObjective() const
    {
        return Progress.Delivery == Kispest::Job::CarryingParcel ? Dropoff : Pickup;
    }
    AKispestCar* GetCar() const { return Car; }

private:
    void SpawnSandboxRoads();
    void SpawnRoute(const TArray<FVector>& Points, bool bWalk);
    void SpawnTraffic();
    bool bImported = false;
    FVector Pickup = FVector(1300, 0, 100);
    FVector Dropoff = FVector(-1300, 0, 100);
    FVector FuelPump = FVector(0, -1350, 100);
    UPROPERTY(Transient) TObjectPtr<AKispestCar> Car;
    UPROPERTY(Transient) TObjectPtr<ADirectionalLight> Sun;
    UPROPERTY(Transient) TObjectPtr<AExponentialHeightFog> Fog;
};

UCLASS()
class KISPEST_API AKispestController : public APlayerController
{
    GENERATED_BODY()

protected:
    virtual void OnPossess(APawn* InPawn) override;
    virtual void SetupInputComponent() override;

private:
    UPROPERTY(Transient) TObjectPtr<AKispestCharacter> Person;
    FVector ParkedPersonPosition = FVector::ZeroVector;
    void ToggleCamera();
    void Interact();
    void SaveProgress();
    void LoadProgress();
    bool EnterCar(AKispestCar& Car);
    bool ExitCar(AKispestCar& Car);
};

UCLASS()
class KISPEST_API AKispestHud : public AHUD
{
    GENERATED_BODY()

public:
    virtual void DrawHUD() override;
};
