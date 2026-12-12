#include "KispestPawns.h"

#include "Camera/CameraComponent.h"
#include "Components/BoxComponent.h"
#include "Components/InputComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
void ConfigureBody(UStaticMeshComponent* Body, const FVector& Scale)
{
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
    Body->SetStaticMesh(Cube.Object);
    Body->SetRelativeScale3D(Scale);
    Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}
}

AKispestCharacter::AKispestCharacter()
{
    bUseControllerRotationYaw = false;
    GetCharacterMovement()->bOrientRotationToMovement = true;
    GetCharacterMovement()->MaxWalkSpeed = 460;
    GetCharacterMovement()->JumpZVelocity = 370;

    Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PrototypeBody"));
    Body->SetupAttachment(GetRootComponent());
    ConfigureBody(Body, FVector(0.55, 0.6, 1.65));

    Arm = CreateDefaultSubobject<USpringArmComponent>(TEXT("ThirdPersonArm"));
    Arm->SetupAttachment(GetRootComponent());
    Arm->TargetArmLength = 340;
    Arm->SocketOffset = FVector(0, 55, 55);
    Arm->bUsePawnControlRotation = true;
    ThirdPerson = CreateDefaultSubobject<UCameraComponent>(TEXT("ThirdPerson"));
    ThirdPerson->SetupAttachment(Arm, USpringArmComponent::SocketName);
    FirstPerson = CreateDefaultSubobject<UCameraComponent>(TEXT("FirstPerson"));
    FirstPerson->SetupAttachment(GetRootComponent());
    FirstPerson->SetRelativeLocation(FVector(0, 0, 64));
    FirstPerson->bUsePawnControlRotation = true;
    FirstPerson->SetAutoActivate(false);
}

void AKispestCharacter::ToggleCamera()
{
    bFirstPerson = !bFirstPerson;
    FirstPerson->SetActive(bFirstPerson);
    ThirdPerson->SetActive(!bFirstPerson);
    Body->SetOwnerNoSee(bFirstPerson);
    bUseControllerRotationYaw = bFirstPerson;
    GetCharacterMovement()->bOrientRotationToMovement = !bFirstPerson;
}

void AKispestCharacter::SetupPlayerInputComponent(UInputComponent* Input)
{
    Super::SetupPlayerInputComponent(Input);
    Input->BindAxis(TEXT("Forward"), this, &AKispestCharacter::MoveForward);
    Input->BindAxis(TEXT("Right"), this, &AKispestCharacter::MoveRight);
    Input->BindAxis(TEXT("LookYaw"), this, &APawn::AddControllerYawInput);
    Input->BindAxis(TEXT("LookPitch"), this, &APawn::AddControllerPitchInput);
    Input->BindAction(TEXT("JumpBrake"), IE_Pressed, this, &ACharacter::Jump);
    Input->BindAction(TEXT("JumpBrake"), IE_Released, this, &ACharacter::StopJumping);
}

void AKispestCharacter::MoveForward(float Value)
{
    if (Controller)
        AddMovementInput(FRotator(0, Controller->GetControlRotation().Yaw, 0).Vector(), Value);
}

void AKispestCharacter::MoveRight(float Value)
{
    if (Controller)
        AddMovementInput(FRotationMatrix(FRotator(0, Controller->GetControlRotation().Yaw, 0))
            .GetUnitAxis(EAxis::Y), Value);
}

AKispestCar::AKispestCar()
{
    PrimaryActorTick.bCanEverTick = true;
    Chassis = CreateDefaultSubobject<UBoxComponent>(TEXT("Chassis"));
    Chassis->InitBoxExtent(FVector(205, 87, 47));
    Chassis->SetCollisionProfileName(TEXT("Pawn"));
    SetRootComponent(Chassis);

    Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PrototypeCarBody"));
    Body->SetupAttachment(Chassis);
    ConfigureBody(Body, FVector(4.1, 1.74, 0.94));

    Arm = CreateDefaultSubobject<USpringArmComponent>(TEXT("ChaseArm"));
    Arm->SetupAttachment(Chassis);
    Arm->SetRelativeRotation(FRotator(-14, 0, 0));
    Arm->TargetArmLength = 575;
    Arm->SocketOffset = FVector(0, 0, 120);
    ChaseCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("ChaseCamera"));
    ChaseCamera->SetupAttachment(Arm, USpringArmComponent::SocketName);
    CabinCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("CabinCamera"));
    CabinCamera->SetupAttachment(Chassis);
    CabinCamera->SetRelativeLocation(FVector(38, -28, 63));
    CabinCamera->SetAutoActivate(false);
}

void AKispestCar::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (!IsPlayerControlled())
        return;

    const double Dt = FMath::Min(DeltaSeconds, 0.1f);
    const double Travel = State.Step(Dt, Throttle, bBrake) * 100.0;
    const FRotator Rotation = GetActorRotation() + FRotator(0, State.YawDelta(Dt, Steering), 0);
    const FVector Current = GetActorLocation();
    const FVector Destination = Current + Rotation.Vector() * Travel;

    FHitResult Ground;
    FCollisionQueryParams GroundParams(SCENE_QUERY_STAT(KispestGround), false, this);
    FCollisionObjectQueryParams Objects(ECC_WorldStatic);
    if (!GetWorld()->LineTraceSingleByObjectType(Ground, Destination + FVector(0, 0, 40),
        Destination - FVector(0, 0, 135), Objects, GroundParams) || Ground.ImpactNormal.Z < 0.65)
    {
        State.Speed = 0;
        return;
    }
    const FVector Target(Destination.X, Destination.Y, Ground.ImpactPoint.Z + 50);
    FCollisionQueryParams SweepParams(SCENE_QUERY_STAT(KispestCarSweep), false, this);
    const bool BlockedAtEnd = GetWorld()->OverlapBlockingTestByProfile(Target, Rotation.Quaternion(),
        TEXT("Pawn"), FCollisionShape::MakeBox(Chassis->GetScaledBoxExtent()), SweepParams);
    if (BlockedAtEnd)
    {
        State.Speed = 0;
        return;
    }
    FHitResult Hit;
    SetActorLocationAndRotation(Target, Rotation, true, &Hit);
    if (Hit.bBlockingHit)
        State.Speed = 0;
}

void AKispestCar::ToggleCamera()
{
    bCabin = !bCabin;
    ChaseCamera->SetActive(!bCabin);
    CabinCamera->SetActive(bCabin);
}

void AKispestCar::ClearInput()
{
    State.Speed = 0;
    Throttle = Steering = 0;
    bBrake = false;
}

void AKispestCar::RestoreFuel(double Litres)
{
    ClearInput();
    State.Fuel = FMath::Clamp(Litres, 0.0, Kispest::ArcadeCar::FuelCapacity);
}

void AKispestCar::SetupPlayerInputComponent(UInputComponent* Input)
{
    Super::SetupPlayerInputComponent(Input);
    Input->BindAxis(TEXT("Forward"), this, &AKispestCar::SetThrottle);
    Input->BindAxis(TEXT("Right"), this, &AKispestCar::SetSteering);
    Input->BindAction(TEXT("JumpBrake"), IE_Pressed, this, &AKispestCar::BrakePressed);
    Input->BindAction(TEXT("JumpBrake"), IE_Released, this, &AKispestCar::BrakeReleased);
}
