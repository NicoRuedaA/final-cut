#pragma once

#include "CoreMinimal.h"
#include "FinalCutGrid.generated.h"

/**
 * What a single cell of a worker section contains.
 *
 * Sections are authored as ASCII art (see FGrid::FromRows) so a level is a few
 * lines of text that diff cleanly in git and can be replayed in a test.
 */
UENUM(BlueprintType)
enum class ECellKind : uint8
{
	/** Outside the room. Blocks movement and cannot be stood on. */
	Void UMETA(DisplayName = "Void"),
	/** Normal walkable floor. */
	Floor UMETA(DisplayName = "Floor"),
	/** Solid wall. Blocks movement. */
	Wall UMETA(DisplayName = "Wall"),
	/** Walkable, but lethal. A worker that ends a step here dies. */
	Trap UMETA(DisplayName = "Trap"),
	/** Walkable, and counts as a mark. The cut needs every survivor on one. */
	Breaker UMETA(DisplayName = "Breaker"),
	/** Walkable shelter. Used by the western genre's turret rule. */
	Cover UMETA(DisplayName = "Cover"),
};

/** The four directions the shared input can push every worker. */
UENUM(BlueprintType)
enum class EStepDirection : uint8
{
	Up UMETA(DisplayName = "Up"),
	Down UMETA(DisplayName = "Down"),
	Left UMETA(DisplayName = "Left"),
	Right UMETA(DisplayName = "Right"),
};

/** One worker's place in the world and whether they are still in the film. */
struct FINALCUT_API FWorkerState
{
	FIntPoint Cell = FIntPoint::ZeroValue;
	int32 Section = 0;
	bool bAlive = true;

	bool operator==(const FWorkerState& Other) const
	{
		return Cell == Other.Cell && Section == Other.Section && bAlive == Other.bAlive;
	}
};

/** Counters describing what one step did, used by the narrator and by tests. */
struct FINALCUT_API FStepResult
{
	/** Workers that successfully changed cell. */
	int32 Moved = 0;
	/** Workers whose target cell blocked them, so they stayed put. */
	int32 Blocked = 0;
	/** Workers that died on this step. */
	int32 Died = 0;
	/** Living workers standing on a breaker after the step. */
	int32 OnBreakers = 0;
	/** Living workers in total after the step. */
	int32 Survivors = 0;
	/** True when every living worker is on a breaker: the scene can be cut. */
	bool bCutAvailable = false;
};

/**
 * A single section's walkable map.
 *
 * Coordinates are (X, Y) with Y growing downward, matching the order rows are
 * written in. The grid is deliberately dumb: it has no actors and no world, so
 * it can be built and stepped inside a unit test.
 */
struct FINALCUT_API FGrid
{
	int32 Width = 0;
	int32 Height = 0;
	TArray<ECellKind> Cells;

	bool IsValid() const { return Width > 0 && Height > 0 && Cells.Num() == Width * Height; }

	bool InBounds(FIntPoint P) const
	{
		return P.X >= 0 && P.Y >= 0 && P.X < Width && P.Y < Height;
	}

	ECellKind At(FIntPoint P) const
	{
		return InBounds(P) ? Cells[P.Y * Width + P.X] : ECellKind::Void;
	}

	void Set(FIntPoint P, ECellKind Kind)
	{
		if (InBounds(P))
		{
			Cells[P.Y * Width + P.X] = Kind;
		}
	}

	/** First cell of the given kind, scanning row by row. Used to find spawn points. */
	bool FindFirst(ECellKind Kind, FIntPoint& OutCell) const;

	/**
	 * Builds a grid from ASCII rows.
	 *
	 *   '.' floor    '#' wall     'X' trap
	 *   'B' breaker  'C' cover    ' ' or '~' void
	 *
	 * Rows may be ragged; short rows are padded with void so a level file stays
	 * readable without trailing whitespace.
	 */
	static FGrid FromRows(const TArray<FString>& Rows);

	/** Renders the grid back to ASCII, for test failure messages and debug dumps. */
	FString ToAscii() const;
};

namespace FinalCut
{
	namespace Solver
	{
		FINALCUT_API FIntPoint Delta(EStepDirection Direction);

		/** True when the cell cannot be entered. */
		FINALCUT_API bool IsBlocking(ECellKind Kind);

		/** True when entering or standing on the cell kills the worker. */
		FINALCUT_API bool IsLethal(ECellKind Kind);

		/**
		 * Applies one shared-input step to every worker at once.
		 *
		 * Movement is simultaneous: every worker's target is computed against the
		 * pre-step layout, so no worker can push another out of the way. Walls are
		 * what desynchronise the group — a blocked worker stays put while the rest
		 * advance, which is the whole puzzle of the game.
		 *
		 * Deaths are resolved after all movement finishes, so the order workers
		 * appear in the array never changes the outcome.
		 *
		 * @param Workers  Current state, one entry per section. Dead entries are ignored and passed through.
		 * @param Sections One grid per worker. Each worker reads its own section by index, so a
		 *                 single direction can be safe in one layout and lethal in the next.
		 * @param Direction Which way the player pushed.
		 * @param OutWorkers Resulting state. Always the same length as Workers.
		 * @return Counters describing the step.
		 */
		FINALCUT_API FStepResult Step(
			const TArray<FWorkerState>& Workers,
			const TArray<FGrid>& Sections,
			EStepDirection Direction,
			TArray<FWorkerState>& OutWorkers);
	}
}
