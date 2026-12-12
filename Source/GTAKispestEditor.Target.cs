using UnrealBuildTool;

public class GTAKispestEditorTarget : TargetRules
{
    public GTAKispestEditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.V5;
        IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_5;
        ExtraModuleNames.Add("Kispest");
    }
}
