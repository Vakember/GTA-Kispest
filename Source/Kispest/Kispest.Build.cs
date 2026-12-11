using UnrealBuildTool;

public class Kispest : ModuleRules
{
    public Kispest(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "InputCore", "KispestCore" });
    }
}
