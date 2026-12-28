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

// A share from 0 to 1 read from some bits of a hash, so that one hash decides several things
// independently of each other.
export function hashShare(hash: number, firstBit: number, bitCount: number): number {
  const largest = 2 ** bitCount - 1;
  return ((hash >>> firstBit) & largest) / largest;
}

// Picks about one cell in nine, and never two that touch, not even diagonally. Only hashes are
// compared and never what lies on the cells, so a board that grows picks the same cells again.
export function hasLowestHashAround(mapSeed: number, absoluteTileX: number, absoluteTileY: number): boolean {
  const ownHash = cellHash(mapSeed, absoluteTileX, absoluteTileY);
  for (let stepY = -1; stepY <= 1; stepY++) {
    for (let stepX = -1; stepX <= 1; stepX++) {
      if (stepX === 0 && stepY === 0) continue;
      if (cellHash(mapSeed, absoluteTileX + stepX, absoluteTileY + stepY) <= ownHash) return false;
    }
  }
  return true;
}
