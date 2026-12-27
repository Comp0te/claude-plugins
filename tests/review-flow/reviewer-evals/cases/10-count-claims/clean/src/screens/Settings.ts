import { dispatch } from "../store/dispatch";
import { reportError } from "../telemetry/report";
import { showToast } from "../ui/toast";

export interface SettingsView {
  notifications: boolean;
}

export function describeNotifications(view: SettingsView): string {
  return view.notifications ? "On" : "Off";
}

export function defaultSettings(): SettingsView {
  return { notifications: true };
}

/** Save the notifications switch and return the settings to show: unchanged when saving failed. */
export async function onToggleNotifications(
  view: SettingsView,
  enabled: boolean,
): Promise<SettingsView> {
  try {
    await dispatch({ type: "settings/notifications", enabled });
    return { ...view, notifications: enabled };
  } catch (err) {
    reportError("settings/notifications", err);
    showToast("Couldn't save your notification setting. Try again.");
    return view;
  }
}
