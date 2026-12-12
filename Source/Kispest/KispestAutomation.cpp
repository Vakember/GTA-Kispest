#include "KispestGame.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FKispestSaveValidation, "Kispest.Save.Validation",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FKispestSaveValidation::RunTest(const FString& Parameters)
{
    UKispestSave* State = NewObject<UKispestSave>();
    State->Map = TEXT("KispestSample");
    State->Generation = 1;
    TestTrue(TEXT("Valid default progress"), State->IsValidFor(TEXT("KispestSample")));
    TestFalse(TEXT("Reject mismatched map"), State->IsValidFor(TEXT("Entry")));
    State->Parcels = 1;
    TestFalse(TEXT("Reject inconsistent inventory"), State->IsValidFor(TEXT("KispestSample")));
    State->Delivery = 1;
    TestTrue(TEXT("Accept carrying parcel"), State->IsValidFor(TEXT("KispestSample")));
    State->Fuel = 46;
    TestFalse(TEXT("Reject excessive fuel"), State->IsValidFor(TEXT("KispestSample")));
    return true;
}

#endif
