export type ProgressOptions = { enabled: boolean }

/** Reads the plugin's `userConfig`; only `off` turns the bar off. */
export const optionsOf = (raw: Readonly<Record<string, unknown>>): ProgressOptions => ({ enabled: raw.progressBar !== 'off' })
