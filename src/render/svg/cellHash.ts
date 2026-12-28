// A number per cell that depends only on the map seed and the cell's absolute position. A
// progressive board that grows west or north changes tile indexes, never absolute positions,
// so everything placed by this number stays where it was. The last lines mix every input bit
// into the low bits: without them a remainder of the result draws visible diagonals.
export function cellHash(mapSeed: number, absoluteTileX: number, absoluteTileY: number): number {
  let mixed =
    Math.imul(mapSeed ^ (absoluteTileX + 0x85eb), 0x2545f491) ^ Math.imul(absoluteTileY + 0x1b873, 0x27d4eb2f);
  mixed = Math.imul(mixed ^ (mixed >>> 16), 0x85ebca6b);
  mixed = Math.imul(mixed ^ (mixed >>> 13), 0xc2b2ae35);
  return (mixed ^ (mixed >>> 16)) >>> 0;
}
