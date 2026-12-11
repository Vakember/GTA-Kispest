#include "KispestGame.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InputComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/DirectionalLight.h"
#include "Engine/Engine.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerStart.h"
#include "Kismet/GameplayStatics.h"
#include "KispestPawns.h"
#include "KispestTraffic.h"

namespace
{
constexpr int32 SaveUser = 0;
constexpr double InteractionRadius = 450.0;
const FName ImportedTag(TEXT("KispestMap"));
const FName OsmTag(TEXT("KispestOSM"));
const FName CarStartTag(TEXT("KispestCarStart"));

bool IsValidPosition(const FVector& Position)
{
    return !Position.ContainsNaN() && Position.GetAbsMax() < 2000000;
}

void Message(APlayerController& Player, const TCHAR* Text)
{
    Player.ClientMessage(Text);
    if (GEngine)
        GEngine->AddOnScreenDebugMessage(412, 3.0f, FColor::Cyan, Text);
}

bool VisibleActor(const AActor& From, const AActor& Target)
{
    FHitResult Hit;
    FCollisionQueryParams Params(SCENE_QUERY_STAT(KispestInteraction), false, &From);
    return !From.GetWorld()->LineTraceSingleByChannel(Hit, From.GetActorLocation(),
        Target.GetActorLocation(), ECC_Visibility, Params) || Hit.GetActor() == &Target;
}

FString SaveSlot(const FString& Map, int32 Generation)
{
    return FString::Printf(TEXT("Kispest_%s_%d"), *Map, Generation % 2);
}

UKispestSave* LastSave(UObject& Context, const FString& Map)
{
    UKispestSave* Latest = nullptr;
    for (int32 Index = 0; Index < 2; ++Index)
    {
        if (!UGameplayStatics::DoesSaveGameExist(SaveSlot(Map, Index), SaveUser))
            continue;
        auto* Candidate = Cast<UKispestSave>(UGameplayStatics::LoadGameFromSlot(SaveSlot(Map, Index), SaveUser));
        if (Candidate && Candidate->IsValidFor(Map)
            && (!Latest || Candidate->Generation > Latest->Generation))
        {
            Latest = Candidate;
        }
    }
    return Latest;
}
}

bool UKispestSave::IsValidFor(const FString& MapName) const
{
    const Kispest::Progress State{ Forints, Parcels, static_cast<Kispest::Job>(Delivery) };
    return Version == 1 && Generation > 0 && Generation < MAX_int32 && Map == MapName
        && IsValidPosition(PersonPosition) && IsValidPosition(CarPosition)
        && !PersonRotation.ContainsNaN() && !CarRotation.ContainsNaN() && State.Valid()
        && Wanted >= 0 && Wanted <= 5 && Hour >= 0 && Hour < 24
        && Fuel >= 0 && Fuel <= Kispest::ArcadeCar::FuelCapacity;
}

AKispestGameMode::AKispestGameMode()
{
    DefaultPawnClass = AKispestCharacter::StaticClass();
    PlayerControllerClass = AKispestController::StaticClass();
    HUDClass = AKispestHud::StaticClass();
    PrimaryActorTick.bCanEverTick = true;
}

AActor* AKispestGameMode::ChoosePlayerStart_Implementation(AController* Player)
{
    if (AActor* Start = Super::ChoosePlayerStart_Implementation(Player))
        return Start;

    // Entry has no authored PlayerStart. Spawn above the sandbox slab before the first tick.
    return GetWorld()->SpawnActor<APlayerStart>(FVector(-400, -430, 105), FRotator::ZeroRotator);
}

void AKispestGameMode::BeginPlay()
{
    Super::BeginPlay();
    FVector CarLocation(-800, -350, 52);
    FRotator CarRotation = FRotator::ZeroRotator;
    for (TActorIterator<AActor> It(GetWorld()); It; ++It)
    {
        bImported |= It->ActorHasTag(ImportedTag);
        bUsesOsm |= It->ActorHasTag(OsmTag);
        if (It->ActorHasTag(CarStartTag))
        {
            CarLocation = It->GetActorLocation();
            CarRotation = It->GetActorRotation();
        }
        if (It->ActorHasTag(TEXT("KispestPickup")))
            Pickup = It->GetActorLocation();
        if (It->ActorHasTag(TEXT("KispestDropoff")))
            Dropoff = It->GetActorLocation();
        if (It->ActorHasTag(TEXT("KispestFuel")))
            FuelPump = It->GetActorLocation();
    }
    if (!bImported)
        SpawnSandboxRoads();

    FActorSpawnParameters Spawn;
    Spawn.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
    Car = GetWorld()->SpawnActor<AKispestCar>(CarLocation, CarRotation, Spawn);
    SpawnTraffic();

    for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It)
    {
        Sun = *It;
        break;
    }
    if (!Sun)
        Sun = GetWorld()->SpawnActor<ADirectionalLight>();
    if (Sun)
        Sun->GetLightComponent()->SetMobility(EComponentMobility::Movable);

    Fog = GetWorld()->SpawnActor<AExponentialHeightFog>();
    if (Fog)
    {
        Fog->GetComponent()->SetStartDistance(300.0f);
        Fog->GetComponent()->SetFogInscatteringColor(FLinearColor(0.38, 0.46, 0.55));
    }
}

void AKispestGameMode::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    Clock.Tick(DeltaSeconds);
    Wanted.Tick(DeltaSeconds);
    const double SunAltitude = FMath::Sin((Clock.Hour - 6.0) * UE_PI / 12.0);
    if (Sun)
    {
        Sun->SetActorRotation(FRotator(-SunAltitude * 68.0, Clock.Hour * 15.0, 0));
        Sun->GetLightComponent()->SetIntensity(FMath::Max(0.07, SunAltitude * (Clock.Rain ? 1.4 : 3.2)));
    }
    if (Fog)
        Fog->GetComponent()->SetFogDensity(Clock.Rain ? 0.045f : 0.006f);
}

void AKispestGameMode::SpawnSandboxRoads()
{
    UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
    auto Block = [this, Cube](const FVector& Position, const FVector& Scale)
    {
        if (auto* Actor = GetWorld()->SpawnActor<AStaticMeshActor>(Position, FRotator::ZeroRotator))
        {
            auto* Component = Actor->GetStaticMeshComponent();
            Component->SetMobility(EComponentMobility::Movable);
            Component->SetStaticMesh(Cube);
            Component->SetWorldScale3D(Scale);
            Component->SetCollisionProfileName(TEXT("BlockAll"));
        }
    };
    Block(FVector(0, 0, -30), FVector(70, 65, 0.6));
    for (const double X : {-2200.0, 2200.0})
    {
        Block(FVector(X, -1800, 360), FVector(9, 9, 7.2));
        Block(FVector(X, 1800, 260), FVector(9, 9, 5.2));
    }
    Block(FVector(1300, 0, 35), FVector(0.7, 0.7, 0.7));
    Block(FVector(-1300, 0, 35), FVector(0.7, 0.7, 0.7));
    Block(FVector(0, -1350, 55), FVector(0.7, 0.7, 1.1));
    SpawnRoute({FVector(-1750, -950, 0), FVector(1750, -950, 0), FVector(1750, 950, 0),
                FVector(-1750, 950, 0)}, false);
    SpawnRoute({FVector(-1900, -1120, 0), FVector(1900, -1120, 0), FVector(1900, 1120, 0),
                FVector(-1900, 1120, 0)}, true);
}

void AKispestGameMode::SpawnRoute(const TArray<FVector>& Points, bool bWalk)
{
    if (auto* Route = GetWorld()->SpawnActor<AKispestRoute>())
    {
        Route->Waypoints = Points;
        Route->bPedestrian = bWalk;
    }
}

void AKispestGameMode::SpawnTraffic()
{
    for (TActorIterator<AKispestRoute> It(GetWorld()); It; ++It)
    {
        if (It->Waypoints.Num() < 2)
            continue;
        const int32 Count = bImported ? 1 : 2;
        for (int32 Index = 0; Index < Count; ++Index)
        {
            const int32 Start = Index * It->Waypoints.Num() / Count;
            const FVector Location = It->Waypoints[Start] + FVector(0, 0, It->bPedestrian ? 91 : 60);
            if (auto* Agent = GetWorld()->SpawnActor<AKispestRouteAgent>(Location, FRotator::ZeroRotator))
                Agent->Follow(**It, Start);
        }
    }
}

void AKispestGameMode::ReportIncident()
{
    Wanted.Report();
}

void AKispestGameMode::SetPlayerSeen(bool bSeen)
{
    Wanted.Seen = bSeen;
}

void AKispestGameMode::InteractAt(const FVector& Position, APlayerController& Player)
{
    const bool bAtPickup = FVector::DistSquared(Position, Pickup) <= FMath::Square(InteractionRadius);
    const bool bAtDropoff = FVector::DistSquared(Position, Dropoff) <= FMath::Square(InteractionRadius);
    const bool bAtPump = FVector::DistSquared(Position, FuelPump) <= FMath::Square(InteractionRadius);
    if (bAtPickup && Progress.StartDelivery())
        Message(Player, TEXT("Felvetted a csomagot. Vidd az átvevőpontra."));
    else if (bAtDropoff && Progress.CompleteDelivery())
        Message(Player, TEXT("Csomag átadva. Jutalom +1200 Ft."));
    else if (bAtPump && Car && FVector::DistSquared(Car->GetActorLocation(), FuelPump) < FMath::Square(650.0))
    {
        const int32 Cost = FMath::CeilToInt((Kispest::ArcadeCar::FuelCapacity - Car->FuelLitres()) * 600);
        if (Cost == 0)
            Message(Player, TEXT("A tank tele van."));
        else if (Progress.Spend(Cost))
        {
            Car->RestoreFuel(Kispest::ArcadeCar::FuelCapacity);
            Message(Player, TEXT("Tankolás kész."));
        }
        else
            Message(Player, TEXT("Kevés az egyenleg a tankoláshoz."));
    }
    else
        Message(Player, TEXT("Nincs elérhető művelet a közelben."));
}

void AKispestController::OnPossess(APawn* InPawn)
{
    Super::OnPossess(InPawn);
    if (auto* Walking = Cast<AKispestCharacter>(InPawn))
        Person = Walking;
}

void AKispestController::SetupInputComponent()
{
    Super::SetupInputComponent();
    InputComponent->BindAction(TEXT("Camera"), IE_Pressed, this, &AKispestController::ToggleCamera);
    InputComponent->BindAction(TEXT("Interact"), IE_Pressed, this, &AKispestController::Interact);
    InputComponent->BindAction(TEXT("Save"), IE_Pressed, this, &AKispestController::SaveProgress);
    InputComponent->BindAction(TEXT("Load"), IE_Pressed, this, &AKispestController::LoadProgress);
}

void AKispestController::ToggleCamera()
{
    if (auto* Walking = Cast<AKispestCharacter>(GetPawn()))
        Walking->ToggleCamera();
    else if (auto* Car = Cast<AKispestCar>(GetPawn()))
        Car->ToggleCamera();
}

bool AKispestController::EnterCar(AKispestCar& Car)
{
    if (!Person || GetPawn() != Person || Car.GetController() || !Person->GetCharacterMovement()->IsMovingOnGround())
        return false;
    ParkedPersonPosition = Person->GetActorLocation();
    Person->GetCharacterMovement()->StopMovementImmediately();
    Person->GetCharacterMovement()->DisableMovement();
    Person->SetActorEnableCollision(false);
    Person->SetActorHiddenInGame(true);
    Possess(&Car);
    return true;
}

bool AKispestController::ExitCar(AKispestCar& Car)
{
    if (!Person || Car.SpeedKmh() > 5.0)
        return false;

    FCollisionQueryParams Query(SCENE_QUERY_STAT(KispestExit), false, Person);
    for (const double Side : {-1.0, 1.0})
    {
        const FVector Centre = Car.GetActorLocation() + Car.GetActorRightVector() * Side * 172;
        FHitResult Ground;
        if (!GetWorld()->LineTraceSingleByObjectType(Ground, Centre + FVector(0, 0, 80),
            Centre - FVector(0, 0, 150), FCollisionObjectQueryParams(ECC_WorldStatic), Query))
            continue;
        const FVector Location = Ground.ImpactPoint + FVector(0, 0, Person->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 4);
        const FCollisionShape Capsule = FCollisionShape::MakeCapsule(
            Person->GetCapsuleComponent()->GetScaledCapsuleRadius(),
            Person->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
        if (GetWorld()->OverlapBlockingTestByProfile(Location, FQuat::Identity, TEXT("Pawn"), Capsule, Query))
            continue;
        Car.ClearInput();
        Person->SetActorLocation(Location);
        Person->SetActorEnableCollision(true);
        Person->SetActorHiddenInGame(false);
        Person->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
        Possess(Person);
        SetControlRotation(FRotator(0, Car.GetActorRotation().Yaw, 0));
        return true;
    }
    return false;
}

void AKispestController::Interact()
{
    auto* Mode = GetWorld()->GetAuthGameMode<AKispestGameMode>();
    if (!Mode || !GetPawn())
        return;

    if (auto* Driving = Cast<AKispestCar>(GetPawn()))
    {
        if (!ExitCar(*Driving))
            Message(*this, TEXT("A kiszálláshoz állj meg szabad helyen."));
        return;
    }
    AKispestCar* Car = Mode->GetCar();
    if (Car && FVector::DistSquared(GetPawn()->GetActorLocation(), Car->GetActorLocation())
        < FMath::Square(275.0) && VisibleActor(*GetPawn(), *Car) && EnterCar(*Car))
        return;
    Mode->InteractAt(GetPawn()->GetActorLocation(), *this);
}

void AKispestController::SaveProgress()
{
    auto* Mode = GetWorld()->GetAuthGameMode<AKispestGameMode>();
    if (!Mode || !Person || !Mode->GetCar())
        return;
    const auto* Car = Mode->GetCar();
    const FString Map = UGameplayStatics::GetCurrentLevelName(this);
    auto* State = NewObject<UKispestSave>(this);
    State->Map = Map;
    const UKispestSave* Previous = LastSave(*this, Map);
    State->Generation = Previous ? Previous->Generation + 1 : 1;
    State->bDriving = GetPawn() == Car;
    State->PersonPosition = State->bDriving ? ParkedPersonPosition : Person->GetActorLocation();
    State->PersonRotation = Person->GetActorRotation();
    State->CarPosition = Car->GetActorLocation();
    State->CarRotation = Car->GetActorRotation();
    State->Forints = Mode->Progress.Forints;
    State->Parcels = Mode->Progress.Parcels;
    State->Delivery = static_cast<int32>(Mode->Progress.Delivery);
    State->Hour = Mode->Clock.Hour;
    State->Wanted = Mode->Wanted.Level;
    State->Fuel = Car->FuelLitres();
    const bool bSaved = State->IsValidFor(Map)
        && UGameplayStatics::SaveGameToSlot(State, SaveSlot(Map, State->Generation), SaveUser);
    Message(*this, bSaved ? TEXT("Játék mentve.") : TEXT("A mentés sikertelen."));
}

void AKispestController::LoadProgress()
{
    auto* Mode = GetWorld()->GetAuthGameMode<AKispestGameMode>();
    if (!Mode || !Person || !Mode->GetCar())
        return;
    const FString Map = UGameplayStatics::GetCurrentLevelName(this);
    const UKispestSave* State = LastSave(*this, Map);
    if (!State)
    {
        Message(*this, TEXT("Nincs érvényes mentés ehhez a pályához."));
        return;
    }
    auto* Car = Mode->GetCar();
    const FTransform OldCar = Car->GetActorTransform();
    const FTransform OldPerson = Person->GetActorTransform();
    const bool bWasOnFoot = GetPawn() == Person;
    Person->SetActorEnableCollision(false);
    const bool bCarMoved = Car->TeleportTo(State->CarPosition, State->CarRotation);
    Person->SetActorEnableCollision(!State->bDriving);
    const bool bPersonMoved = State->bDriving || Person->TeleportTo(State->PersonPosition, State->PersonRotation);
    if (!bCarMoved || !bPersonMoved)
    {
        Car->SetActorTransform(OldCar, false, nullptr, ETeleportType::TeleportPhysics);
        Person->SetActorTransform(OldPerson, false, nullptr, ETeleportType::TeleportPhysics);
        Person->SetActorEnableCollision(bWasOnFoot);
        Message(*this, TEXT("A mentett hely jelenleg foglalt."));
        return;
    }
    Person->SetActorHiddenInGame(State->bDriving);
    Person->GetCharacterMovement()->StopMovementImmediately();
    Person->GetCharacterMovement()->SetMovementMode(State->bDriving ? MOVE_None : MOVE_Walking);
    Possess(State->bDriving ? static_cast<APawn*>(Car) : static_cast<APawn*>(Person));
    ParkedPersonPosition = State->PersonPosition;
    SetControlRotation(State->bDriving ? State->CarRotation : State->PersonRotation);
    Car->RestoreFuel(State->Fuel);
    Mode->Progress = { State->Forints, State->Parcels, static_cast<Kispest::Job>(State->Delivery) };
    Mode->Wanted = { State->Wanted, false, 0 };
    Mode->Clock.Hour = State->Hour;
    Message(*this, TEXT("Játék betöltve."));
}

void AKispestHud::DrawHUD()
{
    Super::DrawHUD();
    const auto* Mode = GetWorld()->GetAuthGameMode<AKispestGameMode>();
    if (!Mode || !Canvas)
        return;

    const TCHAR* JobText = TEXT("Csomagfelvétel");
    if (Mode->Progress.Delivery == Kispest::Job::CarryingParcel)
        JobText = TEXT("Csomagleadás");
    else if (Mode->Progress.Delivery == Kispest::Job::Completed)
        JobText = TEXT("Fuvar teljesítve");
    const auto* Car = Cast<AKispestCar>(GetOwningPawn());
    const FString State = FString::Printf(TEXT("%d Ft    |    Csomag: %d    |    %02d:%02d    |    %s    |    Körözés: %d"),
        Mode->Progress.Forints, Mode->Progress.Parcels, FMath::FloorToInt(Mode->Clock.Hour),
        FMath::FloorToInt(FMath::Frac(Mode->Clock.Hour) * 60),
        Mode->Clock.Rain ? TEXT("Eső") : TEXT("Derült"), Mode->Wanted.Level);
    DrawText(State, FLinearColor::White, 25, 22, GEngine->GetMediumFont());
    FString Objective = JobText;
    const APawn* Pawn = GetOwningPawn();
    if (Pawn && Mode->Progress.Delivery != Kispest::Job::Completed)
    {
        const FVector Target = Mode->JobObjective();
        const double DistanceMetres = FVector::Dist2D(Target, Pawn->GetActorLocation()) / 100;
        Objective += FString::Printf(TEXT("    %.0f m"), DistanceMetres);
        const FVector Projected = Project(Target + FVector(0, 0, 100), false);
        if (Projected.Z > 0 && Projected.X >= 45 && Projected.X < Canvas->ClipX - 45
            && Projected.Y >= 85 && Projected.Y < Canvas->ClipY - 70)
        {
            DrawText(TEXT("◆"), FLinearColor::Yellow, Projected.X, Projected.Y, GEngine->GetMediumFont());
        }
    }
    DrawText(Objective, FLinearColor::White, 25, 50, GEngine->GetSmallFont());
    if (Car)
    {
        const FString Vehicle = FString::Printf(TEXT("%.0f km/h    |    %.1f l"), Car->SpeedKmh(), Car->FuelLitres());
        DrawText(Vehicle, FLinearColor::White, 25, 76, GEngine->GetSmallFont());
    }
    DrawText(TEXT("WASD mozgás    E művelet    V nézet    Szóköz ugrás/fék    F5 mentés    F9 betöltés"),
        FLinearColor::White, 25, Canvas->ClipY - 65, GEngine->GetSmallFont());
    const TCHAR* Label = Mode->bUsesOsm ? TEXT("© OpenStreetMap contributors | openstreetmap.org/copyright")
        : TEXT("Kispest fejlesztői tesztpálya");
    DrawText(Label, FLinearColor::White, 25, Canvas->ClipY - 40, GEngine->GetSmallFont());
}
