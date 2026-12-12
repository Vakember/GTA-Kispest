#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GameFramework/Pawn.h"
#include "Simulation.h"
#include "KispestPawns.generated.h"

class UBoxComponent;
class UCameraComponent;
class USpringArmComponent;
class UStaticMeshComponent;

UCLASS()
class KISPEST_API AKispestCharacter : public ACharacter
{
    GENERATED_BODY()

public:
    AKispestCharacter();

    UFUNCTION(BlueprintCallable, Category = "Kispest|Camera")
    void ToggleCamera();

protected:
    virtual void SetupPlayerInputComponent(UInputComponent* Input) override;

private:
    void MoveForward(float Value);
    void MoveRight(float Value);

    UPROPERTY(VisibleAnywhere)
    TObjectPtr<USpringArmComponent> Arm;
    UPROPERTY(VisibleAnywhere)
    TObjectPtr<UCameraComponent> ThirdPerson;
    UPROPERTY(VisibleAnywhere)
    TObjectPtr<UCameraComponent> FirstPerson;
    UPROPERTY(VisibleAnywhere)
    TObjectPtr<UStaticMeshComponent> Body;
    bool bFirstPerson = false;
};

UCLASS()
class KISPEST_API AKispestCar : public APawn
{
    GENERATED_BODY()

public:
    AKispestCar();
    virtual void Tick(float DeltaSeconds) override;

    UFUNCTION(BlueprintCallable, Category = "Kispest|Camera")
    void ToggleCamera();

    UFUNCTION(BlueprintPure, Category = "Kispest|Vehicle")
    float SpeedKmh() const { return FMath::Abs(State.Speed) * 3.6; }

    UFUNCTION(BlueprintPure, Category = "Kispest|Vehicle")
    float FuelLitres() const { return State.Fuel; }

    void ClearInput();
    void RestoreFuel(double Litres);

protected:
    virtual void SetupPlayerInputComponent(UInputComponent* Input) override;

private:
    UPROPERTY(VisibleAnywhere)
    TObjectPtr<UBoxComponent> Chassis;
    UPROPERTY(VisibleAnywhere)
    TObjectPtr<UStaticMeshComponent> Body;
    UPROPERTY(VisibleAnywhere)
    TObjectPtr<USpringArmComponent> Arm;
    UPROPERTY(VisibleAnywhere)
    TObjectPtr<UCameraComponent> ChaseCamera;
    UPROPERTY(VisibleAnywhere)
    TObjectPtr<UCameraComponent> CabinCamera;
    Kispest::ArcadeCar State;
    float Throttle = 0;
    float Steering = 0;
    bool bBrake = false;
    bool bCabin = false;
    void SetThrottle(float Value) { Throttle = Value; }
    void SetSteering(float Value) { Steering = Value; }
    void BrakePressed() { bBrake = true; }
    void BrakeReleased() { bBrake = false; }
};
