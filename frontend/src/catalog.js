export const LEVEL_COUNT = 10;

export function getLevelNumber(script) {
  if (script?.availability?.status === "awaiting_materials") return null;
  const number = script?.levelNumber ?? script?.catalog?.levelNumber;
  return Number.isInteger(number) && number >= 1 && number <= LEVEL_COUNT ? number : null;
}

export function isVerified(script) {
  return script?.verification === "verified" || script?.verification?.status === "verified";
}

export function isChallengeAvailable(script) {
  if (script?.availability?.status !== "ready") return false;
  return script.challengeAvailable === true;
}

export function challengeLabel(script) {
  if (isChallengeAvailable(script)) return "凶手挑战改编";
  return getLevelNumber(script) === null ? "凶手练习" : "忠实原作 · 凶手挑战";
}
