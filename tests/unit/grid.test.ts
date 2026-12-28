// @ts-nocheck
/** @vitest-environment node */
import { beforeEach, describe, expect, it } from "vitest";
import { Grid } from "@/sim/grid/Grid.js";
import { makeBastionMap, makeSplitMap } from "../helpers/mock-grid";

describe("Grid", () => {
  describe("constructor", () => {
    it("stores width and height from map data", () => {
      const map = makeBastionMap();
      const grid = new Grid(map);
      expect(grid.width).toBe(map.width);
      expect(grid.height).toBe(map.height);
    });

    it("stores tiles, spawns, and base from map data", () => {
      const map = makeBastionMap();
      const grid = new Grid(map);
      expect(grid.tiles).toBe(map.tiles);
      expect(grid.spawns).toEqual(map.spawns);
      expect(grid.base).toEqual(map.base);
    });
  });

  describe("tile type queries", () => {
    let grid: Grid;
    beforeEach(() => {
      const map = makeBastionMap();
      grid = new Grid(map);
    });

    it("isPath returns false for terrain tiles", () => {
      expect(grid.isPath(0, 0)).toBe(false);
      expect(grid.isPath(0, 2)).toBe(false);
    });

    it("isTerrain returns true for terrain tiles", () => {
      expect(grid.isTerrain(0, 0)).toBe(true);
      expect(grid.isTerrain(0, 2)).toBe(true);
    });

    it("isBase returns true for base tiles", () => {
      const { base } = grid;
      for (let dy = -1; dy <= 1; dy++) {
        for (let dx = -1; dx <= 1; dx++) {
          const bx = base.x + dx;
          const by = base.y + dy;
          if (grid.inBounds(bx, by)) {
            expect(grid.isBase(bx, by)).toBe(true);
          }
        }
      }
    });

    it("isBase returns false for non-base tiles", () => {
      expect(grid.isBase(0, 0)).toBe(false);
    });

    it("isSpawn returns true for spawn tiles", () => {
      const spawn = grid.spawns[0];
      expect(grid.isSpawn(spawn.x, spawn.y)).toBe(true);
    });

    it("isSpawn returns false for non-spawn tiles", () => {
      expect(grid.isSpawn(0, 1)).toBe(false);
    });

    it("inBounds returns correct values for edges", () => {
      expect(grid.inBounds(0, 0)).toBe(true);
      expect(grid.inBounds(grid.width - 1, grid.height - 1)).toBe(true);
      expect(grid.inBounds(-1, 0)).toBe(false);
      expect(grid.inBounds(0, -1)).toBe(false);
      expect(grid.inBounds(grid.width, 0)).toBe(false);
      expect(grid.inBounds(0, grid.height)).toBe(false);
    });
  });

  describe("canBuild", () => {
    let grid: Grid;
    beforeEach(() => {
      const map = makeBastionMap();
      grid = new Grid(map);
    });

    it("returns false for base tiles", () => {
      const { base } = grid;
      expect(grid.canBuild(base.x, base.y)).toBe(false);
      expect(grid.canBuild(base.x + 1, base.y)).toBe(false);
    });

    it("returns false for spawn tiles", () => {
      const spawn = grid.spawns[0];
      expect(grid.canBuild(spawn.x, spawn.y)).toBe(false);
    });

    it("returns true for empty terrain tiles", () => {
      expect(grid.canBuild(0, 0)).toBe(true);
      expect(grid.canBuild(0, 2)).toBe(true);
    });

    it("returns true for path tiles that do not block all routes", () => {
      const map = makeSplitMap();
      const grid2 = new Grid(map);
      expect(grid2.canBuild(0, 0)).toBe(true);
    });

    it("returns false for out-of-bounds tiles", () => {
      expect(grid.canBuild(-1, 0)).toBe(false);
      expect(grid.canBuild(grid.width, 0)).toBe(false);
    });

    it("returns false for terrain tiles already occupied by a tower", () => {
      grid.terrainTowers.add("2,0");
      expect(grid.canBuild(2, 0)).toBe(false);
    });
  });

  describe("registerTower / unregisterTower", () => {
    let grid: Grid;
    beforeEach(() => {
      const map = makeBastionMap();
      grid = new Grid(map);
    });

    it("unregisters a terrain tower", () => {
      grid.registerTower(0, 0);
      expect(grid.terrainTowers.has("0,0")).toBe(true);
      grid.unregisterTower(0, 0);
      expect(grid.terrainTowers.has("0,0")).toBe(false);
    });

    it("bumps pathVersion when registering and unregistering a terrain tower", () => {
      const versionBefore = grid.pathVersion;
      expect(grid.registerTower(0, 0)).toBe(true);
      expect(grid.pathVersion).toBe(versionBefore + 1);
      expect(grid.registerTower(0, 0)).toBe(false);
      expect(grid.pathVersion).toBe(versionBefore + 1);
      expect(grid.terrainTowers.has("0,0")).toBe(true);

      expect(grid.unregisterTower(0, 0)).toBe(true);
      expect(grid.pathVersion).toBe(versionBefore + 2);
      expect(grid.unregisterTower(0, 0)).toBe(false);
      expect(grid.pathVersion).toBe(versionBefore + 2);
    });
  });

  describe("reserved terrain", () => {
    it("clears the reservations when the first call after a layout shift passes none", () => {
      const map = makeBastionMap();
      const grid = new Grid(map);
      grid.setReservedTerrain(["0,0"]);
      expect(grid.canBuild(0, 0)).toBe(false);
      expect(grid.replaceFromMap({ ...map, originTileY: -5 })).toEqual({ shiftX: 0, shiftY: 5 });
      expect(grid.reservedTerrain.has("0,5")).toBe(true);
      grid.setReservedTerrain([]);
      expect(grid.reservedTerrain.size).toBe(0);
    });
  });

  describe("ghost path blocks", () => {
    let grid: Grid;
    beforeEach(() => {
      grid = new Grid(makeBastionMap());
    });

    it("does not put a terrain tower into the path-block set", () => {
      expect(grid.isTerrain(0, 0)).toBe(true);
      grid.registerTower(0, 0);
      const versionBeforeGhost = grid.pathVersion;
      grid.setTowerGhost(0, 0);
      expect(grid.blocked.size).toBe(0);
      expect(grid.ghostTowers.size).toBe(0);
      expect(grid.blocked.size).toBe(0);
      expect(grid.pathVersion).toBe(versionBeforeGhost + 1);

      grid.clearTowerGhost(0, 0);
      expect(grid.blocked.size).toBe(0);
      expect(grid.ghostTowers.size).toBe(0);
      expect(grid.blocked.size).toBe(0);
      expect(grid.pathVersion).toBe(versionBeforeGhost + 2);
    });

    it("moves a path tower from blocked to ghostTowers and back", () => {
      const pathTile = { x: 3, y: 3 };
      expect(grid.isPath(pathTile.x, pathTile.y)).toBe(true);
      grid.registerTower(pathTile.x, pathTile.y);
      expect(grid.blocked.size).toBe(1);
      expect(grid.blocked.has("3,3")).toBe(true);

      grid.setTowerGhost(pathTile.x, pathTile.y);
      expect(grid.blocked.has("3,3")).toBe(false);
      expect(grid.ghostTowers.has("3,3")).toBe(true);
      expect(grid.blocked.size).toBe(0);

      grid.clearTowerGhost(pathTile.x, pathTile.y);
      expect(grid.blocked.has("3,3")).toBe(true);
      expect(grid.ghostTowers.size).toBe(0);
      expect(grid.blocked.size).toBe(1);
    });
  });

  describe("world/tile conversions", () => {
    it("worldToTile converts world coords to grid coords", () => {
      const map = makeBastionMap();
      const grid = new Grid(map);
      const tile = grid.worldToTile(0, 0);
      expect(tile).toEqual({ x: 0, y: 0 });
    });

    it("tileToWorld converts grid coords to world center", () => {
      const map = makeBastionMap();
      const grid = new Grid(map);
      const world = grid.tileToWorld(0, 0);
      expect(world).toEqual({ x: grid.tileSize / 2, y: grid.tileSize / 2 });
    });

    it("round-trips through worldToTile and tileToWorld", () => {
      const map = makeBastionMap();
      const grid = new Grid(map);
      const tileX = 3;
      const tileY = 2;
      const world = grid.tileToWorld(tileX, tileY);
      const back = grid.worldToTile(world.x, world.y);
      expect(back).toEqual({ x: tileX, y: tileY });
    });
  });

  describe("getHeight", () => {
    it("returns the height of a tile", () => {
      const map = makeBastionMap();
      const grid = new Grid(map);
      expect(grid.getHeight(0, 0)).toBe(1);
      expect(grid.getHeight(5, 3)).toBe(1);
    });
  });

  describe("registerTower / unregisterTower bounds guards", () => {
    it("returns false for out-of-bounds coordinates without bumping pathVersion", () => {
      const grid = new Grid(makeBastionMap());
      const versionBefore = grid.pathVersion;
      expect(grid.registerTower(-1, 0)).toBe(false);
      expect(grid.registerTower(0, -1)).toBe(false);
      expect(grid.registerTower(grid.width, 0)).toBe(false);
      expect(grid.registerTower(0, grid.height)).toBe(false);
      expect(grid.unregisterTower(-1, 0)).toBe(false);
      expect(grid.unregisterTower(grid.width, grid.height)).toBe(false);
      expect(grid.pathVersion).toBe(versionBefore);
      expect(grid.blocked.size).toBe(0);
      expect(grid.terrainTowers.size).toBe(0);
    });
  });

  describe("batch ghost restore accounting", () => {
    let grid: Grid;
    beforeEach(() => {
      grid = new Grid(makeBastionMap());
    });

    it("counts each path block exactly once across repeated batch clears", () => {
      grid.registerTower(3, 3);
      grid.registerTower(4, 3);
      grid.setTowerGhost(3, 3);
      expect(grid.blocked.size).toBe(1);
      grid.batchClearGhosts();
      expect(grid.blocked.has("3,3")).toBe(true);
      expect(grid.ghostTowers.size).toBe(0);
      expect(grid.blocked.size).toBe(2);
      const versionAfterBatch = grid.pathVersion;
      grid.batchClearGhosts();
      expect(grid.blocked.size).toBe(2);
      expect(grid.pathVersion).toBe(versionAfterBatch + 1);
    });

    it("re-blocks a path tile idempotently when clearTowerGhost runs after a batch clear", () => {
      grid.registerTower(3, 3);
      grid.setTowerGhost(3, 3);
      grid.batchClearGhosts();
      expect(grid.blocked.size).toBe(1);
      grid.clearTowerGhost(3, 3);
      expect(grid.blocked.has("3,3")).toBe(true);
      expect(grid.blocked.size).toBe(1);
      grid.clearTowerGhost(3, 3);
      expect(grid.blocked.size).toBe(1);
    });
  });

  describe("getBaseGoalTiles", () => {
    it("returns only walkable base and perimeter tiles", () => {
      const grid = new Grid(makeBastionMap());
      // Flip one base-ring tile to terrain to prove the ring is filtered.
      grid.tiles[3][6]!.type = "terrain";
      const goalTiles = grid.getBaseGoalTiles();
      expect(goalTiles).toContainEqual({ x: grid.base.x, y: grid.base.y });
      expect(goalTiles).not.toContainEqual({ x: 6, y: 3 });
      for (const tile of goalTiles) {
        const walkable = grid.isPath(tile.x, tile.y) || grid.isSpawn(tile.x, tile.y) || grid.isBase(tile.x, tile.y);
        expect(walkable, `goal ${tile.x},${tile.y} should be walkable`).toBe(true);
      }
    });

    it("keeps walkable path ring tiles and drops terrain ones", () => {
      const map = makeBastionMap();
      // Override the generated 3x3 base blob ring so it mixes path and terrain.
      for (const [tileX, tileY] of [
        [6, 2],
        [6, 3],
        [6, 4],
      ]) {
        map.tiles[tileY]![tileX]!.type = "path";
        map.tiles[tileY]![tileX]!.height = 1;
      }
      map.tiles[2]![7]!.type = "terrain";
      const grid = new Grid(map);
      const goalTiles = grid.getBaseGoalTiles();
      expect(goalTiles).toContainEqual({ x: 6, y: 2 });
      expect(goalTiles).toContainEqual({ x: 6, y: 3 });
      expect(goalTiles).not.toContainEqual({ x: 7, y: 2 });
    });
  });
});
