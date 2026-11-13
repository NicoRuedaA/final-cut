using UnrealBuildTool;

public class FinalCut : ModuleRules
{
	public FinalCut(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[]
		{
			"Core",
			"CoreUObject",
			"Engine",
			"InputCore",
		});

		// AutomationTest.h lives behind this dependency; it is only pulled into
		// test builds, never the shipped game.
		PrivateDependencyModuleNames.AddRange(new string[]
		{
			"FunctionalTesting",
		});

		if (Target.bBuildDeveloperTools || (Target.Configuration != UnrealTargetConfiguration.Shipping))
		{
			PrivateDependencyModuleNames.Add("AutomationController");
		}
	}
}
