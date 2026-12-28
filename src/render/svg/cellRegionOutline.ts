// Outlines of connected grid cells as SVG path data in world coordinates.
//
// A vertex is a corner point of the grid: vertex (x, y) is the top left corner of cell (x, y).
// Rings run with the region on their right, so outer rings turn clockwise and rings around
// holes turn the other way. Fill them with the nonzero rule, which also keeps the overlap of
// several moved outlines in one path solid.

export interface VertexCorner {
  // Length of the straight diagonal cut on each side of the vertex. 0 leaves a rounded corner.
  chamfer: number;
  // Length of the curve on each side of a joint.
  radius: number;
}

export type EdgeFacing = "north" | "east" | "south" | "west";

// One side of one cell, between a cell of the region and a cell outside it.
export interface CellEdge {
  insideX: number;
  insideY: number;
  outsideX: number;
  outsideY: number;
  facing: EdgeFacing;
}

export interface CellOutlineOptions {
  // Board size in cells. Cells beyond it are never part of the region.
  width: number;
  height: number;
  tileSize: number;
  // World position of vertex (0, 0).
  originX: number;
  originY: number;
  includesCell(cellX: number, cellY: number): boolean;
  // The corner is a property of the vertex, never of the region being traced. Regions that
  // contain each other then keep containing each other after their corners are cut.
  cornerAtVertex(vertexX: number, vertexY: number): VertexCorner;
  // Distance the edge moves into the region, applied before the corners are cut.
  insetAtEdge?(edge: CellEdge): number;
}

interface WorldPoint {
  x: number;
  y: number;
}

// A quadratic curve when `control` is set, otherwise a straight line.
interface PathStep {
  control: WorldPoint | null;
  end: WorldPoint;
}

export interface OutlineCorner {
  before: CellEdge;
  after: CellEdge;
  convex: boolean;
  shape: VertexCorner;
  // Where the two edges would meet if the corner were not cut.
  point: WorldPoint;
}

// The part of an outline along one cell edge, or around one corner between two edges.
export interface OutlinePiece {
  edge: CellEdge | null;
  corner: OutlineCorner | null;
  start: WorldPoint;
  steps: PathStep[];
}

export interface CellRegion {
  rings: OutlinePiece[][];
}

// Two cells of a region that touch only at a corner stay separate. A larger cut there would
// open a gap between them that looks like a passage.
export const diagonalContactRadius = 2;

const northwardDirection = 3;

// Indexed by travel direction: east, south, west, north. Each direction runs along the side of
// a cell that lies to its right.
const directions = [
  { stepX: 1, stepY: 0, insideX: 0, insideY: 0, outsideX: 0, outsideY: -1, facing: "north" },
  { stepX: 0, stepY: 1, insideX: -1, insideY: 0, outsideX: 0, outsideY: 0, facing: "east" },
  { stepX: -1, stepY: 0, insideX: -1, insideY: -1, outsideX: -1, outsideY: 0, facing: "south" },
  { stepX: 0, stepY: -1, insideX: 0, insideY: -1, outsideX: -1, outsideY: -1, facing: "west" },
] as const;

interface RingEdge {
  vertexX: number;
  vertexY: number;
  direction: number;
  edge: CellEdge;
  inset: number;
}

interface RingCorner {
  // Index of the ring edge that ends at this corner.
  edgeIndex: number;
  point: WorldPoint;
  incoming: (typeof directions)[number];
  outgoing: (typeof directions)[number];
  shape: VertexCorner;
  convex: boolean;
}

function includedCells(options: CellOutlineOptions): Uint8Array {
  const { width, height } = options;
  const included = new Uint8Array(width * height);
  for (let cellY = 0; cellY < height; cellY++) {
    for (let cellX = 0; cellX < width; cellX++) {
      if (options.includesCell(cellX, cellY)) included[cellY * width + cellX] = 1;
    }
  }
  return included;
}

// Numbers the sets of cells that share an edge, from 1. Cells outside the region stay 0.
function connectedSetNumbers(included: Uint8Array, width: number, height: number): Int32Array {
  const setNumbers = new Int32Array(width * height);
  let setCount = 0;
  for (let startIndex = 0; startIndex < included.length; startIndex++) {
    if (!included[startIndex] || setNumbers[startIndex]) continue;
    setCount++;
    setNumbers[startIndex] = setCount;
    const pending = [startIndex];
    while (pending.length > 0) {
      const cellIndex = pending.pop()!;
      const cellX = cellIndex % width;
      const cellY = (cellIndex - cellX) / width;
      for (const { stepX, stepY } of directions) {
        const neighborX = cellX + stepX;
        const neighborY = cellY + stepY;
        if (neighborX < 0 || neighborY < 0 || neighborX >= width || neighborY >= height) continue;
        const neighborIndex = neighborY * width + neighborX;
        if (!included[neighborIndex] || setNumbers[neighborIndex]) continue;
        setNumbers[neighborIndex] = setCount;
        pending.push(neighborIndex);
      }
    }
  }
  return setNumbers;
}

function traceRings(options: CellOutlineOptions, included: Uint8Array): RingEdge[][] {
  const { width, height } = options;
  const isIncluded = (cellX: number, cellY: number): boolean =>
    cellX >= 0 && cellY >= 0 && cellX < width && cellY < height && included[cellY * width + cellX] === 1;
  const isOutlineEdge = (vertexX: number, vertexY: number, direction: number): boolean => {
    const { insideX, insideY, outsideX, outsideY } = directions[direction]!;
    return isIncluded(vertexX + insideX, vertexY + insideY) && !isIncluded(vertexX + outsideX, vertexY + outsideY);
  };
  const visited = new Uint8Array((width + 1) * (height + 1) * 4);
  const visitIndex = (vertexX: number, vertexY: number, direction: number): number =>
    (vertexY * (width + 1) + vertexX) * 4 + direction;
  const rings: RingEdge[][] = [];
  for (let startY = 0; startY <= height; startY++) {
    for (let startX = 0; startX <= width; startX++) {
      for (let startDirection = 0; startDirection < 4; startDirection++) {
        if (visited[visitIndex(startX, startY, startDirection)]) continue;
        if (!isOutlineEdge(startX, startY, startDirection)) continue;
        const ring: RingEdge[] = [];
        let vertexX = startX;
        let vertexY = startY;
        let direction = startDirection;
        while (!visited[visitIndex(vertexX, vertexY, direction)]) {
          visited[visitIndex(vertexX, vertexY, direction)] = 1;
          const { stepX, stepY, insideX, insideY, outsideX, outsideY, facing } = directions[direction]!;
          const edge: CellEdge = {
            insideX: vertexX + insideX,
            insideY: vertexY + insideY,
            outsideX: vertexX + outsideX,
            outsideY: vertexY + outsideY,
            facing,
          };
          ring.push({ vertexX, vertexY, direction, edge, inset: options.insetAtEdge?.(edge) ?? 0 });
          vertexX += stepX;
          vertexY += stepY;
          // The right turn comes first, so the ring stays with its own cell where another
          // cell of the region touches it only diagonally.
          const turn = [1, 0, northwardDirection].find((quarterTurns) =>
            isOutlineEdge(vertexX, vertexY, (direction + quarterTurns) % 4),
          );
          direction = (direction + turn!) % 4;
        }
        rings.push(ring);
      }
    }
  }
  return rings;
}

// The region lies to the right of the travel direction, a quarter turn clockwise.
function movedInward(point: WorldPoint, direction: (typeof directions)[number], distance: number): WorldPoint {
  return { x: point.x - direction.stepY * distance, y: point.y + direction.stepX * distance };
}

function movedAlong(point: WorldPoint, direction: { stepX: number; stepY: number }, distance: number): WorldPoint {
  return { x: point.x + direction.stepX * distance, y: point.y + direction.stepY * distance };
}

function ringCorners(ring: RingEdge[], options: CellOutlineOptions, isDiagonalContact: DiagonalTest): RingCorner[] {
  const corners: RingCorner[] = [];
  for (let edgeIndex = 0; edgeIndex < ring.length; edgeIndex++) {
    const before = ring[edgeIndex]!;
    const after = ring[(edgeIndex + 1) % ring.length]!;
    const incoming = directions[before.direction]!;
    const outgoing = directions[after.direction]!;
    const vertex = {
      x: options.originX + after.vertexX * options.tileSize,
      y: options.originY + after.vertexY * options.tileSize,
    };
    const beforePoint = movedInward(vertex, incoming, before.inset);
    if (before.direction === after.direction) {
      if (before.inset === after.inset) continue;
      // Two insets meet on a straight run: a short edge across the run joins them.
      const jogDirection = directions[(before.direction + (after.inset > before.inset ? 1 : 3)) % 4]!;
      const shape = { chamfer: 0, radius: Math.abs(after.inset - before.inset) / 2 };
      const firstConvex = after.inset > before.inset;
      corners.push(
        { edgeIndex, point: beforePoint, incoming, outgoing: jogDirection, shape, convex: firstConvex },
        {
          edgeIndex,
          point: movedInward(vertex, incoming, after.inset),
          incoming: jogDirection,
          outgoing,
          shape,
          convex: !firstConvex,
        },
      );
      continue;
    }
    const convex = after.direction === (before.direction + 1) % 4;
    const vertexCorner = options.cornerAtVertex(after.vertexX, after.vertexY);
    const shape =
      convex && isDiagonalContact(after.vertexX, after.vertexY)
        ? { chamfer: 0, radius: Math.min(diagonalContactRadius, vertexCorner.radius) }
        : vertexCorner;
    corners.push({
      edgeIndex,
      point: movedInward(beforePoint, outgoing, after.inset),
      incoming,
      outgoing,
      shape,
      convex,
    });
  }
  return corners;
}

type DiagonalTest = (vertexX: number, vertexY: number) => boolean;

function distanceBetween(first: WorldPoint, second: WorldPoint): number {
  return Math.abs(first.x - second.x) + Math.abs(first.y - second.y);
}

function cornerReach(corner: RingCorner): number {
  return corner.shape.chamfer + corner.shape.radius;
}

// Two corners that need more than the edge between them shrink together until they fit.
function fitCornersToEdges(corners: RingCorner[]): RingCorner[] {
  const share = (first: RingCorner, second: RingCorner): number => {
    const needed = cornerReach(first) + cornerReach(second);
    const available = distanceBetween(first.point, second.point);
    return needed > available ? available / needed : 1;
  };
  return corners.map((corner, index) => {
    const previous = corners[(index + corners.length - 1) % corners.length]!;
    const next = corners[(index + 1) % corners.length]!;
    const scale = Math.min(share(previous, corner), share(corner, next));
    if (scale === 1) return corner;
    return { ...corner, shape: { chamfer: corner.shape.chamfer * scale, radius: corner.shape.radius * scale } };
  });
}

function cornerStart(corner: RingCorner): WorldPoint {
  return movedAlong(corner.point, corner.incoming, -cornerReach(corner));
}

function cornerEnd(corner: RingCorner): WorldPoint {
  return movedAlong(corner.point, corner.outgoing, cornerReach(corner));
}

function cornerSteps(corner: RingCorner): PathStep[] {
  const { chamfer, radius } = corner.shape;
  const end = cornerEnd(corner);
  if (chamfer === 0) return [{ control: corner.point, end }];
  const cutStart = movedAlong(corner.point, corner.incoming, -chamfer);
  const cutEnd = movedAlong(corner.point, corner.outgoing, chamfer);
  const diagonal = {
    stepX: (corner.incoming.stepX + corner.outgoing.stepX) * Math.SQRT1_2,
    stepY: (corner.incoming.stepY + corner.outgoing.stepY) * Math.SQRT1_2,
  };
  return [
    { control: cutStart, end: movedAlong(cutStart, diagonal, radius) },
    { control: null, end: movedAlong(cutEnd, diagonal, -radius) },
    { control: cutEnd, end },
  ];
}

function ringPieces(ring: RingEdge[], options: CellOutlineOptions, isDiagonalContact: DiagonalTest): OutlinePiece[] {
  const corners = fitCornersToEdges(ringCorners(ring, options, isDiagonalContact));
  const cornersByEdge = new Map<number, RingCorner[]>();
  for (const corner of corners) {
    const sameEdge = cornersByEdge.get(corner.edgeIndex);
    if (sameEdge) sameEdge.push(corner);
    else cornersByEdge.set(corner.edgeIndex, [corner]);
  }
  const pieces: OutlinePiece[] = [];
  let position = cornerEnd(corners[corners.length - 1]!);
  for (let edgeIndex = 0; edgeIndex < ring.length; edgeIndex++) {
    const ringEdge = ring[edgeIndex]!;
    const direction = directions[ringEdge.direction]!;
    const endCorners = cornersByEdge.get(edgeIndex);
    const vertex = {
      x: options.originX + (ringEdge.vertexX + direction.stepX) * options.tileSize,
      y: options.originY + (ringEdge.vertexY + direction.stepY) * options.tileSize,
    };
    const edgeEnd = endCorners ? cornerStart(endCorners[0]!) : movedInward(vertex, direction, ringEdge.inset);
    pieces.push({ edge: ringEdge.edge, corner: null, start: position, steps: [{ control: null, end: edgeEnd }] });
    position = edgeEnd;
    // A square corner has no length of its own, so the two edges meet without a piece between.
    if (!endCorners || (endCorners.length === 1 && cornerReach(endCorners[0]!) === 0)) continue;
    const after = ring[(edgeIndex + 1) % ring.length]!;
    const steps = endCorners.flatMap((corner, index) => [
      ...(index > 0 ? [{ control: null, end: cornerStart(corner) }] : []),
      ...cornerSteps(corner),
    ]);
    const { convex, shape, point } = endCorners[0]!;
    pieces.push({
      edge: null,
      corner: { before: ringEdge.edge, after: after.edge, convex, shape, point },
      start: position,
      steps,
    });
    position = cornerEnd(endCorners[endCorners.length - 1]!);
  }
  return pieces;
}

// The connected cell sets of a region, each with its outer ring and the rings around its holes.
export function traceCellRegions(options: CellOutlineOptions): CellRegion[] {
  const { width, height } = options;
  const included = includedCells(options);
  const setNumbers = connectedSetNumbers(included, width, height);
  const isDiagonalContact: DiagonalTest = (vertexX, vertexY) => {
    if (vertexX === 0 || vertexY === 0 || vertexX === width || vertexY === height) return false;
    const below = vertexY * width + vertexX;
    const northwest = included[below - width - 1];
    const northeast = included[below - width];
    const southwest = included[below - 1];
    const southeast = included[below];
    return northwest === southeast && northeast === southwest && northwest !== northeast;
  };
  const regions = new Map<number, CellRegion>();
  for (const ring of traceRings(options, included)) {
    const { insideX, insideY } = ring[0]!.edge;
    const setNumber = setNumbers[insideY * width + insideX]!;
    const region = regions.get(setNumber) ?? { rings: [] };
    regions.set(setNumber, region);
    region.rings.push(ringPieces(ring, options, isDiagonalContact));
  }
  return [...regions.values()];
}

// Writes relative path commands. Positions are rounded to hundredths before they are
// subtracted, so rounding never adds up along a long outline.
class PathDataWriter {
  private commands: string[] = [];
  private positionX = 0;
  private positionY = 0;
  private pendingX = 0;
  private pendingY = 0;

  moveTo(point: WorldPoint): void {
    this.flushLine();
    this.positionX = Math.round(point.x * 100);
    this.positionY = Math.round(point.y * 100);
    this.commands.push(`M${this.positionX / 100} ${this.positionY / 100}`);
  }

  step(step: PathStep): void {
    const deltaX = Math.round(step.end.x * 100) - this.positionX;
    const deltaY = Math.round(step.end.y * 100) - this.positionY;
    if (deltaX === 0 && deltaY === 0) return;
    if (step.control) {
      this.flushLine();
      const controlX = Math.round(step.control.x * 100) - this.positionX;
      const controlY = Math.round(step.control.y * 100) - this.positionY;
      this.commands.push(`q${controlX / 100} ${controlY / 100} ${deltaX / 100} ${deltaY / 100}`);
    } else {
      const continuesHorizontally = deltaY === 0 && this.pendingY === 0 && deltaX * this.pendingX > 0;
      const continuesVertically = deltaX === 0 && this.pendingX === 0 && deltaY * this.pendingY > 0;
      if (!continuesHorizontally && !continuesVertically) this.flushLine();
      this.pendingX += deltaX;
      this.pendingY += deltaY;
    }
    this.positionX += deltaX;
    this.positionY += deltaY;
  }

  close(): void {
    this.flushLine();
    this.commands.push("z");
  }

  pathData(): string {
    this.flushLine();
    return this.commands.join("");
  }

  private flushLine(): void {
    if (this.pendingX === 0 && this.pendingY === 0) return;
    if (this.pendingY === 0) this.commands.push(`h${this.pendingX / 100}`);
    else if (this.pendingX === 0) this.commands.push(`v${this.pendingY / 100}`);
    else this.commands.push(`l${this.pendingX / 100} ${this.pendingY / 100}`);
    this.pendingX = 0;
    this.pendingY = 0;
  }
}

function travelDirection(edge: CellEdge): (typeof directions)[number] {
  return directions.find((direction) => direction.facing === edge.facing)!;
}

// Takes a square out of every corner that `notchSizeAt` gives a size, and squares that corner.
function withNotches(ring: OutlinePiece[], notchSizeAt: (corner: OutlineCorner) => number): OutlinePiece[] {
  const pieces = [...ring];
  for (const [index, { corner }] of ring.entries()) {
    const size = corner ? notchSizeAt(corner) : 0;
    if (!corner || size === 0) continue;
    const start = movedAlong(corner.point, travelDirection(corner.before), -size);
    const middle = movedAlong(start, travelDirection(corner.after), size);
    const end = movedAlong(corner.point, travelDirection(corner.after), size);
    const beforeIndex = (index + ring.length - 1) % ring.length;
    const afterIndex = (index + 1) % ring.length;
    pieces[beforeIndex] = { ...pieces[beforeIndex]!, steps: [{ control: null, end: start }] };
    pieces[index] = {
      edge: null,
      corner,
      start,
      steps: [
        { control: null, end: middle },
        { control: null, end },
      ],
    };
    pieces[afterIndex] = { ...pieces[afterIndex]!, start: end };
  }
  return pieces;
}

// Path data of one connected set.
export function regionPathData(region: CellRegion): string {
  const writer = new PathDataWriter();
  for (const ring of region.rings) {
    writer.moveTo(ring[0]!.start);
    for (const piece of ring) for (const step of piece.steps) writer.step(step);
    writer.close();
  }
  return writer.pathData();
}

// Light comes from the north-west, so walls that face it are lit and the others cast the shadow.
export function isLitEdge(edge: CellEdge): boolean {
  return edge.facing === "north" || edge.facing === "west";
}

function middleOf(first: WorldPoint, second: WorldPoint): WorldPoint {
  return { x: (first.x + second.x) / 2, y: (first.y + second.y) / 2 };
}

// Cuts a corner between a lit and an unlit edge where its outline runs along the light.
function cornerHalves({ corner, start, steps }: OutlinePiece): [PathStep[], WorldPoint, PathStep[]] {
  const { point, shape } = corner!;
  const middleIndex = (steps.length - 1) / 2;
  const { control, end } = steps[middleIndex]!;
  // Between the roundings of two blocks that touch at a point a thin ray would get through.
  if (shape.chamfer === 0 && shape.radius <= diagonalContactRadius) {
    return [[{ control: null, end: point }], point, [{ control: null, end }]];
  }
  const middleStart = middleIndex === 0 ? start : steps[middleIndex - 1]!.end;
  const firstControl = control && middleOf(middleStart, control);
  const secondControl = control && middleOf(control, end);
  const middle = middleOf(firstControl ?? middleStart, secondControl ?? end);
  return [
    [...steps.slice(0, middleIndex), { control: firstControl, end: middle }],
    middle,
    [{ control: secondControl, end }, ...steps.slice(middleIndex + 1)],
  ];
}

function shadowSteps(ring: OutlinePiece[], length: number): PathStep[] {
  const moved = (point: WorldPoint, eastward: number, southward: number): WorldPoint => ({
    x: point.x + eastward,
    y: point.y + southward,
  });
  const shadow: PathStep[] = [];
  const addSteps = (isLit: boolean, start: WorldPoint, steps: PathStep[]): void => {
    const distance = isLit ? 0 : length;
    shadow.push({ control: null, end: moved(start, distance, distance) });
    for (const { control, end } of steps) {
      shadow.push({ control: control && moved(control, distance, distance), end: moved(end, distance, distance) });
    }
  };
  for (const [index, piece] of ring.entries()) {
    const { edge, corner, start, steps } = piece;
    const startsLit = isLitEdge(edge ?? corner!.before);
    const endsLit = isLitEdge(edge ?? corner!.after);
    if (startsLit !== endsLit) {
      const [firstHalf, middle, secondHalf] = cornerHalves(piece);
      addSteps(startsLit, start, firstHalf);
      addSteps(endsLit, middle, secondHalf);
      continue;
    }
    const { edge: edgeBefore } = ring[(index + ring.length - 1) % ring.length]!;
    if (edge && edgeBefore && isLitEdge(edgeBefore) !== startsLit) {
      // A wall runs off the board here without a corner, so its shadow runs off as well.
      const { facing } = startsLit ? edgeBefore : edge;
      shadow.push({ control: null, end: facing === "east" ? moved(start, length, 0) : moved(start, 0, length) });
    }
    addSteps(startsLit, start, steps);
  }
  return shadow;
}

// Path data of the ground a connected set darkens: all it covers while it moves by `length` both to
// the east and to the south. Lit edges stay in place, the others move the whole way, and lines along
// the light join them. Where these lines cross the set itself, its own surface covers them.
export function shadowPathData(
  region: CellRegion,
  length: number,
  notchSizeAt: (corner: OutlineCorner) => number,
): string {
  const writer = new PathDataWriter();
  for (const ring of region.rings) {
    const steps = shadowSteps(withNotches(ring, notchSizeAt), length);
    writer.moveTo(steps[steps.length - 1]!.end);
    for (const step of steps) writer.step(step);
    writer.close();
  }
  return writer.pathData();
}

// One path per connected set of cells.
export function cellRegionPath(options: CellOutlineOptions): string[] {
  return traceCellRegions(options).map((region) => regionPathData(region));
}

// The point `distance` beyond `end` on the straight line that comes from `from`.
function movedBeyond(from: WorldPoint, end: WorldPoint, distance: number): WorldPoint {
  const length = Math.hypot(end.x - from.x, end.y - from.y);
  if (length === 0) return end;
  return { x: end.x + ((end.x - from.x) / length) * distance, y: end.y + ((end.y - from.y) / length) * distance };
}

// Open outline runs for strokes: consecutive pieces that `runNameOf` gives the same name form
// one run, and pieces it gives null are left out. Returns path data by name. An overrun lets
// both ends of each run go straight on by that length, under the run drawn after it.
export function outlineRuns(
  regions: readonly CellRegion[],
  runNameOf: (piece: OutlinePiece) => string | null,
  overrunOf: (runName: string) => number = () => 0,
): Map<string, string> {
  const writers = new Map<string, PathDataWriter>();
  for (const region of regions) {
    for (const ring of region.rings) {
      const names = ring.map(runNameOf);
      const isWholeRing = names.every((name) => name === names[0]);
      // Starting where the name changes keeps a run that crosses the first piece in one part.
      const firstIndex = Math.max(
        0,
        names.findIndex((name, index) => name !== names[(index + ring.length - 1) % ring.length]),
      );
      for (let count = 0; count < ring.length; count++) {
        const index = (firstIndex + count) % ring.length;
        const name = names[index]!;
        if (name === null) continue;
        const { start, steps } = ring[index]!;
        const writer = writers.get(name) ?? new PathDataWriter();
        writers.set(name, writer);
        const overrun = isWholeRing ? 0 : overrunOf(name);
        if (count === 0 || name !== names[(index + ring.length - 1) % ring.length]) {
          const [firstStep] = steps;
          writer.moveTo(movedBeyond(firstStep!.control ?? firstStep!.end, start, overrun));
          if (overrun > 0) writer.step({ control: null, end: start });
        }
        for (const step of steps) writer.step(step);
        if (overrun > 0 && name !== names[(index + 1) % ring.length]) {
          const { control, end } = steps[steps.length - 1]!;
          const lastPoint = control ?? steps[steps.length - 2]?.end ?? start;
          writer.step({ control: null, end: movedBeyond(lastPoint, end, overrun) });
        }
      }
      if (isWholeRing && names[0] !== null) writers.get(names[0]!)!.close();
    }
  }
  return new Map([...writers].map(([name, writer]) => [name, writer.pathData()]));
}
