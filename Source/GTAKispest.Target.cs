using UnrealBuildTool;

public class GTAKispestTarget : TargetRules
{
    public GTAKispestTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.V5;
        IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_5;
        ExtraModuleNames.Add("Kispest");
    }
}
