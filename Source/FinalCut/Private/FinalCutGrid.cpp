#include "FinalCutGrid.h"

bool FGrid::FindFirst(ECellKind Kind, FIntPoint& OutCell) const
{
	for (int32 Y = 0; Y < Height; ++Y)
	{
		for (int32 X = 0; X < Width; ++X)
		{
			if (Cells[Y * Width + X] == Kind)
			{
				OutCell = FIntPoint(X, Y);
				return true;
			}
		}
	}
	return false;
}

FGrid FGrid::FromRows(const TArray<FString>& Rows)
{
	FGrid Grid;

	Grid.Height = Rows.Num();
	for (const FString& Row : Rows)
	{
		Grid.Width = FMath::Max(Grid.Width, Row.Len());
	}

	if (Grid.Width <= 0 || Grid.Height <= 0)
	{
		return Grid;
	}

	Grid.Cells.Init(ECellKind::Void, Grid.Width * Grid.Height);

	for (int32 Y = 0; Y < Grid.Height; ++Y)
	{
		const FString& Row = Rows[Y];
		for (int32 X = 0; X < Grid.Width; ++X)
		{
			const TCHAR Ch = X < Row.Len() ? Row[X] : TEXT(' ');
			ECellKind Kind = ECellKind::Void;

			switch (Ch)
			{
			case TEXT('.'): Kind = ECellKind::Floor;   break;
			case TEXT('#'): Kind = ECellKind::Wall;    break;
			case TEXT('X'): Kind = ECellKind::Trap;    break;
			case TEXT('B'): Kind = ECellKind::Breaker; break;
			case TEXT('C'): Kind = ECellKind::Cover;   break;
			default:        Kind = ECellKind::Void;    break;
			}

			Grid.Cells[Y * Grid.Width + X] = Kind;
		}
	}

	return Grid;
}

FString FGrid::ToAscii() const
{
	FString Out;
	Out.Reserve((Width + 1) * Height);

	for (int32 Y = 0; Y < Height; ++Y)
	{
		for (int32 X = 0; X < Width; ++X)
		{
			switch (Cells[Y * Width + X])
			{
			case ECellKind::Floor:   Out.AppendChar(TEXT('.')); break;
			case ECellKind::Wall:    Out.AppendChar(TEXT('#')); break;
			case ECellKind::Trap:    Out.AppendChar(TEXT('X')); break;
			case ECellKind::Breaker: Out.AppendChar(TEXT('B')); break;
			case ECellKind::Cover:   Out.AppendChar(TEXT('C')); break;
			default:                 Out.AppendChar(TEXT(' ')); break;
			}
		}
		Out.AppendChar(TEXT('\n'));
	}

	return Out;
}

namespace FinalCut
{
	namespace Solver
	{
		FIntPoint Delta(EStepDirection Direction)
		{
			switch (Direction)
			{
			case EStepDirection::Up:    return FIntPoint(0, -1);
			case EStepDirection::Down:  return FIntPoint(0, 1);
			case EStepDirection::Left:  return FIntPoint(-1, 0);
			case EStepDirection::Right: return FIntPoint(1, 0);
			default:                    return FIntPoint::ZeroValue;
			}
		}

		bool IsBlocking(ECellKind Kind)
		{
			return Kind == ECellKind::Void || Kind == ECellKind::Wall;
		}

		bool IsLethal(ECellKind Kind)
		{
			return Kind == ECellKind::Trap;
		}

		FStepResult Step(
			const TArray<FWorkerState>& Workers,
			const TArray<FGrid>& Sections,
			EStepDirection Direction,
			TArray<FWorkerState>& OutWorkers)
		{
			FStepResult Result;

			OutWorkers = Workers;
			if (Sections.Num() == 0)
			{
				return Result;
			}

			const FIntPoint Step = Delta(Direction);

			// Section for a worker. An out-of-range index is a setup bug, not a
			// layout change, so the worker is blocked instead of silently using
			// someone else's grid.
			auto SectionOf = [&Sections](const FWorkerState& Worker) -> const FGrid*
			{
				if (Worker.Section < 0 || Worker.Section >= Sections.Num())
				{
					return nullptr;
				}
				return &Sections[Worker.Section];
			};

			// Phase 1: movement. Every target is resolved against the layout as it
			// was before the step, so the outcome cannot depend on array order and
			// no worker can be pushed by another. A worker whose section has no
			// valid grid is treated as blocked rather than silently skipped.
			for (FWorkerState& Worker : OutWorkers)
			{
				if (!Worker.bAlive)
				{
					continue;
				}

				const FGrid* Grid = SectionOf(Worker);
				if (Grid == nullptr || !Grid->IsValid())
				{
					++Result.Blocked;
					continue;
				}

				const FIntPoint Target = Worker.Cell + Step;
				if (IsBlocking(Grid->At(Target)))
				{
					++Result.Blocked;
					continue;
				}

				Worker.Cell = Target;
				++Result.Moved;
			}

			// Phase 2: deaths, after every worker has finished moving.
			for (FWorkerState& Worker : OutWorkers)
			{
				const FGrid* Grid = SectionOf(Worker);
				if (Worker.bAlive && Grid != nullptr && IsLethal(Grid->At(Worker.Cell)))
				{
					Worker.bAlive = false;
					++Result.Died;
				}
			}

			// Phase 3: count survivors and breakers for the cut condition.
			for (const FWorkerState& Worker : OutWorkers)
			{
				if (!Worker.bAlive)
				{
					continue;
				}

				++Result.Survivors;

				const FGrid* Grid = SectionOf(Worker);
				if (Grid != nullptr && Grid->At(Worker.Cell) == ECellKind::Breaker)
				{
					++Result.OnBreakers;
				}
			}

			Result.bCutAvailable = Result.Survivors > 0 && Result.OnBreakers == Result.Survivors;
			return Result;
		}
	}
}
