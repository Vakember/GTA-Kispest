#pragma once

#include "CoreMinimal.h"
#include "Engine/StaticMeshActor.h"
#include "KispestTile.generated.h"

UCLASS()
class KISPEST_API AKispestTile : public AStaticMeshActor
{
    GENERATED_BODY()

public:
    UFUNCTION(BlueprintCallable, Category = "Kispest|Import")
    bool ConfigureMesh(UStaticMesh* Mesh);
};
