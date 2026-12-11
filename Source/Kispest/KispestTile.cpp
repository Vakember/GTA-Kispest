#include "KispestTile.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "PhysicsEngine/BodySetup.h"

bool AKispestTile::ConfigureMesh(UStaticMesh* Mesh)
{
    if (!Mesh || !Mesh->GetBodySetup())
        return false;
    auto* Setup = Mesh->GetBodySetup();
    Setup->Modify();
    Setup->CollisionTraceFlag = CTF_UseComplexAsSimple;
#if WITH_EDITOR
    Setup->InvalidatePhysicsData();
#endif
    Mesh->MarkPackageDirty();
    auto* Component = GetStaticMeshComponent();
    Component->SetStaticMesh(Mesh);
    Component->SetCollisionProfileName(TEXT("BlockAll"));
    Component->RecreatePhysicsState();
    return true;
}
