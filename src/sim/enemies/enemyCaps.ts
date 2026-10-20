// Gameplay live-enemy cap, owned by the sim. Deliberately NOT the render
// ENEMY_POOL_SIZE from render/svg/types.js: the render pool sizes a DOM pool
// and must never throttle gameplay (coupling them let immortal base-attackers
// pin an unbounded pending queue while the sim thought it was "full").
export const gameplayEnemyCap = 100;
// Per-spawn pending-queue bound. Overflow spills to the least-pending spawn
// first and only then evicts (see EnemyManager.enqueueOrSpawn), so memory stays
// bounded no matter how far the pre-emptive wave timer piles waves up.
export const maxPendingPerSpawn = 200;
