export interface PathPoint {
  x: number;
  y: number;
}

const curveSegments = 6;

// Flattens the commands the ground uses (M, z, and relative h, v, l, q) into closed polygons.
export function pathPolygons(pathData: string): PathPoint[][] {
  const polygons: PathPoint[][] = [];
  let polygon: PathPoint[] = [];
  let position = { x: 0, y: 0 };
  const lineBy = (deltaX: number, deltaY: number): void => {
    position = { x: position.x + deltaX, y: position.y + deltaY };
    polygon.push(position);
  };
  for (const [, command, argumentText] of pathData.matchAll(/([Mhvlqz])([^Mhvlqz]*)/g)) {
    const values = (argumentText!.match(/-?[\d.]+(?:e-?\d+)?/g) ?? []).map(Number);
    if (command === "M") {
      position = { x: values[0]!, y: values[1]! };
      polygon = [position];
      polygons.push(polygon);
    } else if (command === "h") lineBy(values[0]!, 0);
    else if (command === "v") lineBy(0, values[0]!);
    else if (command === "l") lineBy(values[0]!, values[1]!);
    else if (command === "q") {
      const start = position;
      const [controlX, controlY, endX, endY] = values as [number, number, number, number];
      for (let step = 1; step <= curveSegments; step++) {
        const progress = step / curveSegments;
        const controlWeight = 2 * progress * (1 - progress);
        polygon.push({
          x: start.x + controlWeight * controlX + progress * progress * endX,
          y: start.y + controlWeight * controlY + progress * progress * endY,
        });
      }
      position = { x: start.x + endX, y: start.y + endY };
    }
  }
  return polygons;
}

// Positive for a clockwise ring, because y points down.
export function signedArea(polygon: readonly PathPoint[]): number {
  let doubledArea = 0;
  for (const [index, point] of polygon.entries()) {
    const next = polygon[(index + 1) % polygon.length]!;
    doubledArea += point.x * next.y - next.x * point.y;
  }
  return doubledArea / 2;
}

// Tells whether a point is inside a path under the nonzero rule. Edges are sorted into rows,
// so thousands of points on a large board stay fast.
export function nonzeroFill(polygons: readonly PathPoint[][], rowHeight = 12): (point: PathPoint) => boolean {
  const rows = new Map<number, [PathPoint, PathPoint][]>();
  for (const polygon of polygons) {
    for (const [index, start] of polygon.entries()) {
      const end = polygon[(index + 1) % polygon.length]!;
      if (start.y === end.y) continue;
      const lastRow = Math.floor(Math.max(start.y, end.y) / rowHeight);
      for (let row = Math.floor(Math.min(start.y, end.y) / rowHeight); row <= lastRow; row++) {
        const edges = rows.get(row);
        if (edges) edges.push([start, end]);
        else rows.set(row, [[start, end]]);
      }
    }
  }
  return ({ x, y }) => {
    let winding = 0;
    for (const [start, end] of rows.get(Math.floor(y / rowHeight)) ?? []) {
      const crossesDown = start.y <= y && end.y > y;
      const crossesUp = end.y <= y && start.y > y;
      if (!crossesDown && !crossesUp) continue;
      const crossingX = start.x + ((y - start.y) / (end.y - start.y)) * (end.x - start.x);
      if (crossingX > x) winding += crossesDown ? 1 : -1;
    }
    return winding !== 0;
  };
}
