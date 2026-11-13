using UnrealBuildTool;
using System.Collections.Generic;

public class FinalCutEditorTarget : TargetRules
{
	public FinalCutEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("FinalCut");
	}
}
