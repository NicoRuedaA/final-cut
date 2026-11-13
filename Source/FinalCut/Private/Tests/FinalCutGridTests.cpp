#include "CoreMinimal.h"
#include "Misc/AutomationTest.h"
#include "FinalCutGrid.h"

#if WITH_DEV_AUTOMATION_TESTS

// The shared-input mechanic is the whole game, so it is tested as pure logic
// before any actor exists. These tests are the contract: if a change breaks
// them, the puzzle rules changed and that has to be a deliberate decision.

namespace
{
	/** Builds the worker list used by most tests: three workers, one per section. */
	TArray<FWorkerState> MakeWorkers(const TArray<FIntPoint>& Cells)
	{
		TArray<FWorkerState> Workers;
		for (int32 Index = 0; Index < Cells.Num(); ++Index)
		{
			FWorkerState Worker;
			Worker.Cell = Cells[Index];
			Worker.Section = Index;
			Worker.bAlive = true;
			Workers.Add(Worker);
		}
		return Workers;
	}

	TArray<FGrid> MakeSections(const TArray<FString>& SectionA, const TArray<FString>& SectionB, const TArray<FString>& SectionC)
	{
		return {FGrid::FromRows(SectionA), FGrid::FromRows(SectionB), FGrid::FromRows(SectionC)};
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FFinalCutGridParsesAscii,
	"FinalCut.Grid.ParsesAsciiLayout",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FFinalCutGridParsesAscii::RunTest(const FString&)
{
	const FGrid Grid = FGrid::FromRows({TEXT("..#"), TEXT(".XB"), TEXT("C..")});

	TestEqual(TEXT("width"), Grid.Width, 3);
	TestEqual(TEXT("height"), Grid.Height, 3);
	TestTrue(TEXT("valid"), Grid.IsValid());

	TestEqual(TEXT("floor"), static_cast<int32>(Grid.At(FIntPoint(0, 0))), static_cast<int32>(ECellKind::Floor));
	TestEqual(TEXT("wall"), static_cast<int32>(Grid.At(FIntPoint(2, 0))), static_cast<int32>(ECellKind::Wall));
	TestEqual(TEXT("trap"), static_cast<int32>(Grid.At(FIntPoint(1, 1))), static_cast<int32>(ECellKind::Trap));
	TestEqual(TEXT("breaker"), static_cast<int32>(Grid.At(FIntPoint(2, 1))), static_cast<int32>(ECellKind::Breaker));
	TestEqual(TEXT("cover"), static_cast<int32>(Grid.At(FIntPoint(0, 2))), static_cast<int32>(ECellKind::Cover));

	// Ragged input pads with void instead of failing.
	const FGrid Ragged = FGrid::FromRows({TEXT(".."), TEXT("....")});
	TestEqual(TEXT("ragged width"), Ragged.Width, 4);
	TestEqual(TEXT("ragged padding"), static_cast<int32>(Ragged.At(FIntPoint(3, 0))), static_cast<int32>(ECellKind::Void));

	// Round trip keeps the layout readable in a failure message.
	TestEqual(TEXT("roundtrip"), Grid.ToAscii(), FString(TEXT("..#\n.XB\nC..\n")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FFinalCutSharedInputMovesEveryone,
	"FinalCut.Mechanic.SharedInputMovesEveryWorker",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FFinalCutSharedInputMovesEveryone::RunTest(const FString&)
{
	const TArray<FGrid> Sections = MakeSections(
		{TEXT("....")}, {TEXT("....")}, {TEXT("....")});
	TArray<FWorkerState> Workers = MakeWorkers({FIntPoint(1, 0), FIntPoint(1, 0), FIntPoint(1, 0)});

	TArray<FWorkerState> Out;
	const FStepResult Result = FinalCut::Solver::Step(Workers, Sections, EStepDirection::Right, Out);

	TestEqual(TEXT("all moved"), Result.Moved, 3);
	TestEqual(TEXT("none blocked"), Result.Blocked, 0);
	TestEqual(TEXT("all alive"), Result.Survivors, 3);
	for (const FWorkerState& Worker : Out)
	{
		TestEqual(TEXT("advanced one cell"), Worker.Cell.X, 2);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FFinalCutWallDesynchronises,
	"FinalCut.Mechanic.WallDesynchronisesTheGroup",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FFinalCutWallDesynchronises::RunTest(const FString&)
{
	// Section B has a wall one cell to the right, so pushing right moves two
	// workers and pins the third. This is the desync the GDD describes.
	const TArray<FGrid> Sections = MakeSections(
		{TEXT("....")},
		{TEXT(".#..")},
		{TEXT("....")});

	TArray<FWorkerState> Workers = MakeWorkers({FIntPoint(0, 0), FIntPoint(0, 0), FIntPoint(0, 0)});

	TArray<FWorkerState> Out;
	const FStepResult Result = FinalCut::Solver::Step(Workers, Sections, EStepDirection::Right, Out);

	TestEqual(TEXT("two moved"), Result.Moved, 2);
	TestEqual(TEXT("one blocked"), Result.Blocked, 1);
	TestEqual(TEXT("worker 0 advanced"), Out[0].Cell.X, 1);
	TestEqual(TEXT("worker 1 pinned by wall"), Out[1].Cell.X, 0);
	TestEqual(TEXT("worker 2 advanced"), Out[2].Cell.X, 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FFinalCutTrapKills,
	"FinalCut.Mechanic.TrapKillsOnlyTheWorkerOnIt",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FFinalCutTrapKills::RunTest(const FString&)
{
	// Only section B has a trap on the cell one step right of the start.
	const TArray<FGrid> Sections = MakeSections(
		{TEXT("....")},
		{TEXT(".X..")},
		{TEXT("....")});

	TArray<FWorkerState> Workers = MakeWorkers({FIntPoint(0, 0), FIntPoint(0, 0), FIntPoint(0, 0)});

	TArray<FWorkerState> Out;
	const FStepResult Result = FinalCut::Solver::Step(Workers, Sections, EStepDirection::Right, Out);

	TestEqual(TEXT("one died"), Result.Died, 1);
	TestEqual(TEXT("two survive"), Result.Survivors, 2);
	TestFalse(TEXT("worker 1 dead"), Out[1].bAlive);
	TestTrue(TEXT("worker 0 alive"), Out[0].bAlive);
	TestTrue(TEXT("worker 2 alive"), Out[2].bAlive);

	// A dead worker is never counted as a survivor and never blocks the cut check.
	const FStepResult Second = FinalCut::Solver::Step(Out, Sections, EStepDirection::Right, Out);
	TestEqual(TEXT("dead stay dead"), Second.Survivors, 2);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FFinalCutCutNeedsEverySurvivor,
	"FinalCut.Mechanic.CutRequiresEverySurvivorOnABreaker",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FFinalCutCutNeedsEverySurvivor::RunTest(const FString&)
{
	const TArray<FGrid> Sections = MakeSections(
		{TEXT("B...")}, {TEXT("B...")}, {TEXT("B...")});

	// Start on breakers: the cut is already available.
	TArray<FWorkerState> OnBreakers = MakeWorkers({FIntPoint(0, 0), FIntPoint(0, 0), FIntPoint(0, 0)});
	TArray<FWorkerState> Out;
	FStepResult Result = FinalCut::Solver::Step(OnBreakers, Sections, EStepDirection::Up, Out);
	TestTrue(TEXT("cut available when everyone is on a breaker"), Result.bCutAvailable);
	TestEqual(TEXT("three on breakers"), Result.OnBreakers, 3);

	// One worker off their breaker: no cut.
	TArray<FWorkerState> Mixed = MakeWorkers({FIntPoint(0, 0), FIntPoint(1, 0), FIntPoint(0, 0)});
	Result = FinalCut::Solver::Step(Mixed, Sections, EStepDirection::Up, Out);
	TestFalse(TEXT("no cut while one is off"), Result.bCutAvailable);
	TestEqual(TEXT("two on breakers"), Result.OnBreakers, 2);

	// Nobody left alive cannot unlock the cut either.
	TArray<FWorkerState> None = MakeWorkers({FIntPoint(1, 0)});
	None[0].bAlive = false;
	Result = FinalCut::Solver::Step(None, Sections, EStepDirection::Up, Out);
	TestFalse(TEXT("no cut with no survivors"), Result.bCutAvailable);
	TestEqual(TEXT("no survivors"), Result.Survivors, 0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FFinalCutEdgesBlock,
	"FinalCut.Mechanic.EdgesAndVoidBlockMovement",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FFinalCutEdgesBlock::RunTest(const FString&)
{
	const TArray<FGrid> Sections = MakeSections(
		{TEXT("..")}, {TEXT("..")}, {TEXT("..")});

	TArray<FWorkerState> Workers = MakeWorkers({FIntPoint(0, 0), FIntPoint(1, 0), FIntPoint(0, 0)});

	TArray<FWorkerState> Out;
	FStepResult Result = FinalCut::Solver::Step(Workers, Sections, EStepDirection::Left, Out);
	TestEqual(TEXT("left edge blocks"), Result.Blocked, 2);
	TestEqual(TEXT("one moved"), Result.Moved, 1);
	TestEqual(TEXT("blocked workers stay put"), Out[0].Cell.X, 0);

	// A worker whose section is missing is blocked, not silently dropped.
	TArray<FWorkerState> Orphan = MakeWorkers({FIntPoint(0, 0)});
	Orphan[0].Section = 7;
	const TArray<FGrid> OneSection = {FGrid::FromRows({TEXT("..")})};
	Result = FinalCut::Solver::Step(Orphan, OneSection, EStepDirection::Right, Out);
	TestEqual(TEXT("orphan blocked"), Result.Blocked, 1);
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
