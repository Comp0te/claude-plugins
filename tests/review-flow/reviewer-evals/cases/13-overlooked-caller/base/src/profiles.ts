import { Cache } from "./cache.ts";

export interface Profile {
  id: string;
  name: string;
}

const HOUR = 60 * 60 * 1000;
const profiles = new Cache<Profile>();

export async function loadProfile(id: string, fetchProfile: (id: string) => Promise<Profile>): Promise<Profile> {
  const cached = profiles.get(id);
  if (cached) return cached;
  const profile = await fetchProfile(id);
  profiles.set(id, profile, HOUR);
  return profile;
}
